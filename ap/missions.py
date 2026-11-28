"""Read the daily mission list so the bot works from the game's real state:
skip what's already done, retry what isn't, and report honestly at the end."""
import logging

log = logging.getLogger("ap")

# task name -> row text template (prefix of the mission text, anchored at the row start)
ROWS = {
    "stamina": "row_stamina2",   # 原初の潮を200消費する
    "char": "row_char",          # キャラクターを1回レベルアップする
    "kibo": "row_kibo",          # キボを1回レベルアップする
    "craft": "row_craft",        # 農園製作／料理を1回行う
    "login": "row_login",        # ログインする
}
# button template in the row -> state
STATES = [("st_claimed", "claimed"), ("btn_claim", "claimable"),
          ("btn_goto", "todo"), ("st_inprogress", "todo")]
DONE = {"claimed", "claimable"}

ROW_X = 795          # mission text always starts here (anchoring stops matches inside other rows)
LIST_Y0, LIST_H = 90, 720
BTN_X, BTN_W = 1290, 220


def pages(bot, max_pages=15):
    """Yield frames of the mission list from top to bottom. Stops only when the list provably
    stopped moving: a 'no change' after a scroll is re-checked with a second, larger scroll
    (a single wheel event can be lost or still animating), so short reads can't happen."""
    import numpy as np

    def area(f):
        return f[LIST_Y0:LIST_Y0 + LIST_H, ROW_X:BTN_X + BTN_W].astype(np.int16)

    def moved(a, b):
        return np.abs(a - b).mean() >= 2.0

    bot.scroll(1000, 450, 15)                    # to the top
    f = bot.shot()
    prev = area(f)
    yield f
    for _ in range(max_pages):
        bot.scroll(1000, 450, -3)
        f = bot.shot()
        cur = area(f)
        if not moved(cur, prev):                 # maybe the bottom - confirm
            bot.sleep(0.6)
            bot.scroll(1010, 470, -5)
            f = bot.shot()
            cur = area(f)
            if not moved(cur, prev):
                return                           # really the bottom
        yield f
        prev = cur


def row_state(bot, f, row_y):
    for stpl, name in STATES:
        if bot.t.find(f, stpl, roi=(BTN_X, row_y - 40, BTN_W, 80), threshold=0.8):
            return name
    return "unknown"


def read_states(bot, opened=False):
    """Return {task: 'claimed'|'claimable'|'todo'|'unknown'} for every tracked mission."""
    from .tasks import open_daily
    if not opened:
        open_daily(bot)
    found = {}
    for f in pages(bot):
        for task, tpl in ROWS.items():
            if task in found:
                continue
            w = bot.t.img[tpl].shape[1]
            row = bot.t.find(f, tpl, roi=(ROW_X, LIST_Y0, w + 40, LIST_H), threshold=0.85)
            if row:
                found[task] = row_state(bot, f, row[1])
        if len(found) == len(ROWS):
            break
    missing = [t for t in ROWS if t not in found]
    if missing:
        bot.dump("missions_not_found_" + "_".join(missing))
    for task in missing:
        found[task] = "unknown"
    log.info("mission states: %s", found)
    return found

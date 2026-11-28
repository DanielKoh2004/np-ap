"""Daily routines. Every task starts and ends in the open world.
Fixed coordinates are in the 1600x900 reference frame (from the recordings)."""
import logging
import time

from . import config
from .bot import StepFailed
from .combat import fight_until_chest

log = logging.getLogger("ap")

LIST_ROI = (750, 90, 800, 700)          # mission list area on the daily screen
BTN_COL = (1290, 90, 220, 700)          # button column of the mission list
CHEST_ROI = (500, 780, 1000, 100)       # activity chest strip at the bottom of the daily screen
NEUTRAL = (200, 450)                    # empty spot to dismiss reward popups


def open_daily(bot):
    bot.to_world()
    bot.key("f5", settle=1.5)
    bot.wait("daily_tab", timeout=8)


def claim_daily(bot, read_after=True):
    """Claim every 受け取る in the list, then the activity chests (found on screen, any count).
    Returns the mission states read on the same visit (saves reopening the list)."""
    from . import missions
    open_daily(bot)
    claimed = 0
    for _ in range(3):                          # claiming can re-sort the list -> repeat passes
        clicked = False
        for f in missions.pages(bot):
            hit = bot.t.find(f, "btn_claim", roi=BTN_COL)
            if hit:
                bot.click(hit[0], hit[1], settle=1.5)
                dismiss_popups(bot)
                claimed += 1
                clicked = True
                break                           # list may have changed: restart from the top
        if not clicked:
            break
    chests = sorted(bot.t.find_all(bot.shot(), "daily_chest", roi=CHEST_ROI, threshold=0.6))
    if not chests:
        bot.dump("daily_chests_not_found")
    for x, y, _ in chests:
        bot.click(x, y, settle=1.2)
        dismiss_popups(bot)
    log.info("claimed %d missions, clicked %d activity chests", claimed, len(chests))
    states = missions.read_states(bot, opened=True) if read_after else None
    bot.to_world()
    return states


def dismiss_popups(bot, tries=3):
    """After a claim a reward popup may cover the list; click empty space until the list is back."""
    for _ in range(tries):
        if bot.find("daily_tab"):
            return
        bot.click(*NEUTRAL, settle=1.0)


CHAR_SLOTS = [120, 210, 290, 370, 450, 530, 610, 690, 770]   # character list on the left, x=70


def char_levelup(bot):
    """Try characters top-down until one can actually level up (capped ones show no button)."""
    bot.to_world()
    bot.key("c", settle=2.0)
    bot.wait("char_title", timeout=8)
    for i, y in enumerate(CHAR_SLOTS):
        bot.click(70, y, settle=1.5)
        bot.click(1450, 310, settle=1.5)        # level-up arrow next to the EXP bar
        bot.wait("levelup_title", timeout=6)
        if bot.find("char_capped", threshold=0.8):   # 星識レベルをNNにするとレベルアップ可能 (number-free)
            log.info("character slot %d can't level up (capped) - next", i + 1)
            bot.key("esc", settle=1.5)
            bot.wait("char_title", timeout=6)
            continue
        bot.click(1265, 605, settle=1.0)        # first EXP material
        hit = bot.find("btn_levelup")
        if not hit:                             # unexpected layout (new blocker type) - skip, keep a screenshot
            log.info("character slot %d: レベルアップ not available - next", i + 1)
            bot.dump(f"char_slot{i + 1}_no_levelup")
            bot.key("esc", settle=1.5)
            bot.wait("char_title", timeout=6)
            continue
        bot.click(hit[0], hit[1], settle=2.5)
        log.info("levelled up character slot %d", i + 1)
        break
    else:
        raise StepFailed("no character could level up")
    bot.to_world()


def kibo_feed(bot):
    bot.to_world()
    bot.key("p", settle=2.0)
    bot.wait("kibo_title", timeout=8)
    bot.click_tpl("btn_feed", settle=2.0)
    bot.click(552, 197, settle=0.8)             # first food item
    bot.click_tpl("btn_feed_exec", settle=2.5)
    bot.to_world()


def craft(bot):
    bot.to_world()
    bot.key("x", settle=2.0)
    bot.wait("btn_craft_start", timeout=8)
    bot.click(588, 340, settle=1.0)             # recipe used in the recording
    bot.click_tpl("btn_craft_start", settle=2.5)
    bot.to_world()


def _goto_stamina_from_daily(bot):
    """Open the 結晶抽出 flow via the stamina mission's 向かう button."""
    from .missions import ROW_X, LIST_Y0, LIST_H, BTN_X, BTN_W
    open_daily(bot)
    bot.scroll(1000, 450, 10)
    w = bot.t.img["row_stamina2"].shape[1]
    for _ in range(5):
        row = bot.find("row_stamina2", roi=(ROW_X, LIST_Y0, w + 40, LIST_H), threshold=0.85)
        if row:
            go = bot.find("btn_goto", roi=(BTN_X, row[1] - 40, BTN_W, 80), fresh=False)
            if not go:
                log.info("stamina mission has no 向かう (already done)")
                bot.to_world()
                return False
            bot.click(go[0], go[1], settle=2.5)
            return True
        bot.scroll(1000, 450, -3)
    raise StepFailed("stamina mission row not found")


def _open_chest(bot):
    bot.key("f", settle=1.5)
    bot.wait("chest_dialog", timeout=6)
    if config.CHEST_MULTIPLIER > 1:
        dd = bot.find("chest_dropdown")
        if dd:
            bot.click(dd[0], dd[1], settle=1.0)
            opt = f"chest_x{config.CHEST_MULTIPLIER}"
            if opt in bot.t.img and bot.find(opt, roi="full"):
                hit = bot.find(opt, roi="full", fresh=False)
                bot.click(hit[0], hit[1], settle=1.0)
            else:
                bot.dump("chest_dropdown_open")  # first run: frame used to cut the x3 template
                bot.click(dd[0], dd[1], settle=1.0)
    bot.click_tpl("btn_reward", settle=3.0)
    bot.wait("results_title", timeout=15)


def stamina(bot, runs=None):
    runs = runs or config.STAMINA_RUNS
    if not _goto_stamina_from_daily(bot):
        return
    bot.click_tpl("irai_daily_card", timeout=8, settle=2.0)
    bot.click_tpl("crystal_label", timeout=8, settle=1.5)
    bot.click_tpl("btn_single", timeout=8, settle=2.0)
    for n in range(runs):
        log.info("stamina run %d/%d", n + 1, runs)
        if n > 0:
            bot.click_tpl("btn_retry", timeout=8, settle=2.0)
        name, _ = bot.wait("btn_start", "battle_goal", timeout=20)
        if name == "btn_start":
            bot.click_tpl("btn_start", settle=3.0)
        bot.wait("battle_goal", timeout=40)
        if not fight_until_chest(bot):
            raise StepFailed("battle did not finish")
        _open_chest(bot)
    bot.click_tpl("btn_back", timeout=8, settle=3.0)
    bot.to_world()


ALL = {"stamina": stamina, "char": char_levelup, "kibo": kibo_feed, "craft": craft, "claim": claim_daily}
ORDER = ["stamina", "char", "kibo", "craft", "claim"]

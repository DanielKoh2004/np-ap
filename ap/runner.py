"""Run logic shared by the CLI and the GUI: connection test, mission reading, task runs."""
import ctypes
import logging
import threading
import time

from . import config, missions, settings, tasks
from .bot import Bot, StepFailed, Stopped

log = logging.getLogger("ap")


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


# --- connection test -----------------------------------------------------
def test_connection():
    """Read-only checks. Returns (checks, frame) where checks = [(name, ok, detail)]."""
    config.STOP.clear()
    checks, frame = [], None
    checks.append(("Administrator", is_admin(),
                   "running as admin" if is_admin() else "not admin - the game runs elevated, input will be blocked"))
    try:
        bot = Bot()
    except Exception as e:
        checks.append(("Game window", False, str(e)))
        return checks, frame
    checks.append(("Game window", True, f"hwnd 0x{bot.game.hwnd:X}"))
    w, h = bot.game.size
    ok_ratio = abs(w / h - 16 / 9) < 0.01 and w >= 1280
    checks.append(("Resolution", ok_ratio, f"{w}x{h}" + ("" if ok_ratio else " - use windowed 1600x900")))
    try:
        frame = bot.shot()
        bright = float(frame.mean())
        checks.append(("Screen capture", bright > 5, f"mean brightness {bright:.0f}" + ("" if bright > 5 else " (black frame)")))
    except Exception as e:
        checks.append(("Screen capture", False, str(e)))
        return checks, frame
    from .vision import WORLD_MIN, world_anchors
    hits = world_anchors(bot.t, frame)
    n = sum(1 for h in hits.values() if h)
    detail = ", ".join(f"{k}:{h[2]:.2f}" if h else f"{k}:-" for k, h in hits.items())
    checks.append(("Open world HUD", n >= WORLD_MIN,
                   f"{n}/{len(hits)} markers ({detail})" + ("" if n >= WORLD_MIN else " - fine if a menu is open")))
    return checks, frame


# --- helpers ---------------------------------------------------------------
def preflight(bot):
    w, h = bot.game.size
    if abs(w / h - 16 / 9) > 0.01:
        return f"Game client area is {w}x{h}, not 16:9. Set the game to windowed 1600x900."
    if w < 1280:
        return f"Game window too small ({w}x{h}); use windowed 1600x900."
    if not is_admin():
        return "Not running as administrator - the game ignores input from non-admin programs."
    try:
        bot.to_world()
    except StepFailed:
        return "Could not reach the open world. Start from the open world with no menus open."
    return None


def safe_states(bot):
    try:
        st = missions.read_states(bot)
        bot.to_world()
        return st
    except StepFailed as e:
        log.error("could not read mission states: %s", e)
        try:
            bot.to_world()
        except StepFailed:
            pass
        return {}


def run_task(bot, name, attempt):
    log.info("=== %s (attempt %d) ===", name, attempt)
    try:
        tasks.ALL[name](bot)
        return "ran"
    except StepFailed as e:
        log.error("%s failed: %s", name, e)
        try:
            bot.to_world()
        except StepFailed:
            pass
        return f"FAILED: {e}"


class HotkeyWatcher(threading.Thread):
    """Polls a global hotkey (works while the game has focus) and sets config.STOP."""

    def __init__(self, key_name):
        super().__init__(daemon=True)
        self.vk = settings.HOTKEYS.get(key_name, 0x7B)
        self.done = threading.Event()

    def run(self):
        try:
            gaks = ctypes.windll.user32.GetAsyncKeyState
        except Exception:
            return
        while not self.done.is_set():
            if gaks(self.vk) & 0x8000:
                log.warning("stop hotkey pressed")
                config.STOP.set()
                return
            time.sleep(0.05)


# --- main entry ------------------------------------------------------------
def run(todo, s, force=False, on_states=None):
    """Run tasks (subset of tasks.ORDER, 'claim' handled last). Returns (results, final_states).
    on_states(dict) is called whenever mission states are read (GUI updates)."""
    config.STOP.clear()
    watcher = HotkeyWatcher(s.get("stop_hotkey", "F12"))
    watcher.start()
    results, final = {}, {}
    notify = on_states or (lambda st: None)
    try:
        bot = Bot()
        problem = preflight(bot)
        if problem:
            log.error(problem)
            return {"preflight": problem}, {}
        verify = s.get("verify_missions", True)
        attempts = max(1, int(s.get("max_attempts", 2)))
        work = [t for t in todo if t != "claim"]
        do_claim = "claim" in todo
        states = safe_states(bot) if verify else {}
        notify(states)
        pending = [t for t in work if force or not verify or states.get(t) not in missions.DONE]
        results.update({t: f"skipped (already {states[t]})" for t in work if t not in pending})
        for attempt in range(1, attempts + 1):
            if not pending:
                break
            for name in pending:
                results[name] = run_task(bot, name, attempt)
            if not verify:
                break
            states = safe_states(bot)
            notify(states)
            retry = []
            for name in pending:
                st = states.get(name, "unknown")
                if st in missions.DONE:
                    results[name] = "ok (verified)"
                elif st == "unknown":
                    results[name] += " (could not verify)"
                else:
                    retry.append(name)
                    results[name] = f"mission still {st}"
            pending = retry
            force = False
        if do_claim:
            log.info("=== claim ===")
            try:
                final = tasks.claim_daily(bot, read_after=verify) or {}
                results["claim"] = "ok"
            except StepFailed as e:
                results["claim"] = f"FAILED: {e}"
                final = safe_states(bot) if verify else {}
        else:
            final = states
        notify(final)
    except Stopped:
        log.warning("stopped by user")
        results["stopped"] = "by user"
    except RuntimeError as e:          # game not running etc.
        log.error(str(e))
        results["error"] = str(e)
    finally:
        watcher.done.set()
    log.info("summary: %s", results)
    if final:
        log.info("final mission states: %s", final)
    return results, final


def read_missions():
    config.STOP.clear()
    bot = Bot()
    if not is_admin():
        raise RuntimeError("Not running as administrator")
    bot.to_world()
    return safe_states(bot)

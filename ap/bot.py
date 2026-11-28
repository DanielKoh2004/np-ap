"""High-level actions: wait for screens, click templates, get back to the open world."""
import logging
import os
import time

import cv2

from . import config, inputs
from .vision import WORLD_ANCHORS, WORLD_MIN, Templates, is_world, world_anchors  # noqa: F401
from .window import Game

log = logging.getLogger("ap")


class StepFailed(Exception):
    pass


class Stopped(Exception):
    """Raised inside any bot action once the user pressed Stop."""


class Bot:
    def __init__(self):
        self.game = Game()   # raises RuntimeError if the game isn't running
        self.t = Templates()
        self.frame = None

    # --- stop support -------------------------------------------------
    @staticmethod
    def check_stop():
        if config.STOP.is_set():
            raise Stopped("stopped by user")

    def sleep(self, seconds):
        end = time.time() + seconds
        while True:
            self.check_stop()
            left = end - time.time()
            if left <= 0:
                return
            time.sleep(min(left, 0.1))

    # --- perception ---------------------------------------------------
    def shot(self):
        self.check_stop()
        self.frame = self.game.capture()
        return self.frame

    def find(self, name, roi=None, threshold=None, fresh=True):
        if fresh or self.frame is None:
            self.shot()
        return self.t.find(self.frame, name, roi, threshold)

    def wait(self, *names, timeout=10.0, roi=None, interval=0.4):
        """Wait until any of `names` is visible. Returns (name, (x, y, score))."""
        end = time.time() + timeout
        while time.time() < end:
            self.shot()
            for n in names:
                hit = self.t.find(self.frame, n, roi)
                if hit:
                    return n, hit
            self.sleep(interval)
        self.dump("timeout_" + "_".join(names))
        raise StepFailed(f"timed out waiting for {names}")

    def dump(self, tag):
        if not config.SAVE_DEBUG:
            return
        os.makedirs(config.DEBUG_DIR, exist_ok=True)
        path = os.path.join(config.DEBUG_DIR, f"{time.strftime('%H%M%S')}_{tag}.png")
        cv2.imencode(".png", self.frame if self.frame is not None else self.shot())[1].tofile(path)
        log.warning("saved %s", path)

    # --- actions ------------------------------------------------------
    def focus(self):
        for _ in range(5):
            self.check_stop()
            if inputs.focus(self.game.hwnd):
                return
            self.sleep(1.0)
        raise StepFailed("could not bring the game window to the front (did something else take focus?)")

    def click(self, x, y, settle=0.8):
        self.focus()
        inputs.mouse_click(*self.game.to_screen(x, y))
        self.sleep(settle)

    def key(self, k, settle=0.8):
        self.focus()
        inputs.tap(k)
        self.sleep(settle)

    def click_tpl(self, name, timeout=10.0, roi=None, settle=1.0):
        _, (x, y, s) = self.wait(name, timeout=timeout, roi=roi)
        log.info("click %s (%d,%d) score=%.2f", name, x, y, s)
        self.click(x, y, settle)
        return x, y

    def in_world(self, wait=0.0):
        """True if the open-world HUD is visible, polling for up to `wait` seconds
        (menus fade out and the HUD slides back in, so a single check is too early)."""
        end = time.time() + wait
        while True:
            if is_world(self.t, self.shot()):
                return True
            if time.time() >= end:
                return False
            self.sleep(0.3)

    def to_world(self, tries=6):
        """Back out of menus with Esc until the open-world HUD is visible."""
        if self.in_world(wait=2.0):
            return
        for i in range(tries):
            # alternate recovery moves: Esc closes most screens; some popups only close via their X
            x = self.find("close_x", roi="full", threshold=0.85) if i % 2 else None
            if x:
                log.info("not in open world - clicking close X at (%d,%d) (%d)", x[0], x[1], i + 1)
                self.click(x[0], x[1], settle=0.5)
            else:
                log.info("not in open world - pressing Esc (%d)", i + 1)
                self.key("esc", settle=0.5)
            if self.in_world(wait=4.0):
                return
        self.dump("to_world")
        raise StepFailed("could not get back to the open world")


def _scroll(self, x, y, clicks):
    self.focus()
    inputs.scroll(*self.game.to_screen(x, y), clicks)
    self.sleep(1.0)


Bot.scroll = _scroll

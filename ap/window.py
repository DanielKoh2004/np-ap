"""Find the game window, capture it (works while covered), bring it to front."""
import ctypes

import cv2
import numpy as np
import psutil
import win32gui
import win32process
import win32ui

from . import config

ctypes.windll.shcore.SetProcessDpiAwareness(2)


class Game:
    def __init__(self):
        self.hwnd = self._find()
        if not self.hwnd:
            raise RuntimeError(f"{config.GAME_EXE} window not found - start the game first")

    @staticmethod
    def _find():
        pids = {p.pid for p in psutil.process_iter(["name"])
                if (p.info["name"] or "").lower() == config.GAME_EXE.lower()}
        found = []

        def cb(h, _):
            if win32gui.IsWindowVisible(h) and win32process.GetWindowThreadProcessId(h)[1] in pids:
                l, t, r, b = win32gui.GetClientRect(h)
                if r - l > 200:
                    found.append(h)
            return True

        win32gui.EnumWindows(cb, None)
        return found[0] if found else None

    @property
    def size(self):
        l, t, r, b = win32gui.GetClientRect(self.hwnd)
        return r - l, b - t

    def capture(self) -> np.ndarray:
        """BGR frame resized to the reference resolution."""
        w, h = self.size
        hdc = win32gui.GetWindowDC(self.hwnd)
        mfc = win32ui.CreateDCFromHandle(hdc)
        mem = mfc.CreateCompatibleDC()
        bmp = win32ui.CreateBitmap()
        bmp.CreateCompatibleBitmap(mfc, w, h)
        mem.SelectObject(bmp)
        ctypes.windll.user32.PrintWindow(self.hwnd, mem.GetSafeHdc(), 3)
        info = bmp.GetInfo()
        img = np.frombuffer(bmp.GetBitmapBits(True), np.uint8).reshape(info["bmHeight"], info["bmWidth"], 4)
        win32gui.DeleteObject(bmp.GetHandle())
        mem.DeleteDC()
        mfc.DeleteDC()
        win32gui.ReleaseDC(self.hwnd, hdc)
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        if (w, h) != (config.REF_W, config.REF_H):
            img = cv2.resize(img, (config.REF_W, config.REF_H), interpolation=cv2.INTER_AREA)
        return img

    def to_screen(self, x, y):
        """Reference (1600x900) coords -> screen coords."""
        w, h = self.size
        return win32gui.ClientToScreen(self.hwnd, (int(x * w / config.REF_W), int(y * h / config.REF_H)))

    def is_foreground(self):
        return win32gui.GetForegroundWindow() == self.hwnd

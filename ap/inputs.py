"""Foreground input via SendInput. Keys MUST be scan codes - the game ignores virtual-key input."""
import ctypes
import time
from ctypes import wintypes

import win32api
import win32gui

user32 = ctypes.windll.user32
ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


SCAN = {  # set-1 scan codes
    "esc": 0x01, "1": 0x02, "2": 0x03, "3": 0x04, "tab": 0x0F, "q": 0x10, "w": 0x11, "e": 0x12,
    "r": 0x13, "p": 0x19, "enter": 0x1C, "a": 0x1E, "s": 0x1F, "d": 0x20, "f": 0x21, "space": 0x39,
    "c": 0x2E, "x": 0x2D, "alt": 0x38, "shift": 0x2A,
    "f1": 0x3B, "f2": 0x3C, "f3": 0x3D, "f4": 0x3E, "f5": 0x3F, "f6": 0x40,
}
KEYUP, SCANCODE = 0x0002, 0x0008
M_LDOWN, M_LUP = 0x0002, 0x0004


def _send(inp):
    arr = (INPUT * 1)(inp)
    user32.SendInput(1, arr, ctypes.sizeof(INPUT))


def key_down(k):
    _send(INPUT(1, _U(ki=KEYBDINPUT(0, SCAN[k], SCANCODE, 0, 0))))


def key_up(k):
    _send(INPUT(1, _U(ki=KEYBDINPUT(0, SCAN[k], SCANCODE | KEYUP, 0, 0))))


def tap(k, hold=0.06):
    key_down(k)
    time.sleep(hold)
    key_up(k)


def hold(k, seconds):
    key_down(k)
    time.sleep(seconds)
    key_up(k)


def mouse_click(sx=None, sy=None, hold_s=0.06):
    if sx is not None:
        win32api.SetCursorPos((sx, sy))
        time.sleep(0.08)
    _send(INPUT(0, _U(mi=MOUSEINPUT(0, 0, 0, M_LDOWN, 0, 0))))
    time.sleep(hold_s)
    _send(INPUT(0, _U(mi=MOUSEINPUT(0, 0, 0, M_LUP, 0, 0))))


def scroll(sx, sy, clicks):
    win32api.SetCursorPos((sx, sy))
    time.sleep(0.05)
    _send(INPUT(0, _U(mi=MOUSEINPUT(0, 0, ctypes.c_ulong(120 * clicks).value, 0x0800, 0, 0))))


def focus(hwnd):
    """Bring the game to the front (Alt-tap lets SetForegroundWindow succeed)."""
    if win32gui.GetForegroundWindow() == hwnd:
        return True
    tap("alt")
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(0.8)
    return win32gui.GetForegroundWindow() == hwnd

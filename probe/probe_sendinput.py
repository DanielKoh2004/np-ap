"""
Foreground input test: does the game accept SendInput (what MaaFramework's
foreground mode and MaaEnd use)? Tests two flavours of keyboard input + one mouse click.

Run from an ADMIN terminal, game windowed in the open world with no menus open.
The script focuses the game itself. Don't touch mouse/keyboard for ~15 s.
"""
import ctypes
import os
import time
from ctypes import wintypes

import win32api
import win32con
import win32gui

from probe_background import OUT, capture_printwindow, diff, find_game_window, save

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


KEYUP, SCANCODE = 0x0002, 0x0008


def send(*inputs):
    arr = (INPUT * len(inputs))(*inputs)
    return user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))


def key_vk(vk, up=False):
    return INPUT(1, _U(ki=KEYBDINPUT(vk, 0, KEYUP if up else 0, 0, 0)))


def key_scan(scan, up=False):
    return INPUT(1, _U(ki=KEYBDINPUT(0, scan, SCANCODE | (KEYUP if up else 0), 0, 0)))


def tap(make):
    send(make(False))
    time.sleep(0.08)
    send(make(True))


def focus(hwnd):
    # Alt-tap trick lets SetForegroundWindow succeed from a background process
    tap(lambda up: key_vk(0x12, up))
    win32gui.SetForegroundWindow(hwnd)
    time.sleep(1.0)
    return win32gui.GetForegroundWindow() == hwnd


def trial(hwnd, name, action, settle=2.0):
    before = capture_printwindow(hwnd)
    action()
    time.sleep(settle)
    after = capture_printwindow(hwnd)
    save(f"5_{name}_before.png", before)
    save(f"5_{name}_after.png", after)
    d = diff(before, after)
    return f"{name}: frame diff {d:.1f}  (>15 = reacted)"


def main():
    hwnd = find_game_window()
    if not hwnd:
        print("Game window not found")
        return
    lines = [f"focused: {focus(hwnd)}"]

    # 1. ESC as virtual-key SendInput (no scan code)
    lines.append(trial(hwnd, "esc_vk", lambda: tap(lambda up: key_vk(win32con.VK_ESCAPE, up))))
    time.sleep(0.5)
    tap(lambda up: key_scan(0x01, up))  # try to close whatever opened
    time.sleep(2.0)

    # 2. ESC as scan-code SendInput (what real keyboards produce; Unity reads scan codes)
    lines.append(trial(hwnd, "esc_scan", lambda: tap(lambda up: key_scan(0x01, up))))
    time.sleep(0.5)
    tap(lambda up: key_scan(0x01, up))
    time.sleep(2.0)

    # 3. Real mouse click on HUD ESC button, holding Alt to free the cursor (open-world cursor is locked)
    l, t, r, b = win32gui.GetClientRect(hwnd)
    s = r / 1920
    sx, sy = win32gui.ClientToScreen(hwnd, (int(46 * s), int(40 * s)))

    def alt_click():
        send(key_scan(0x38))            # Alt down (scan)
        time.sleep(0.4)
        win32api.SetCursorPos((sx, sy))
        time.sleep(0.2)
        send(INPUT(0, _U(mi=MOUSEINPUT(0, 0, 0, 0x0002, 0, 0))))  # left down
        time.sleep(0.08)
        send(INPUT(0, _U(mi=MOUSEINPUT(0, 0, 0, 0x0004, 0, 0))))  # left up
        time.sleep(0.2)
        send(key_scan(0x38, True))      # Alt up

    lines.append(trial(hwnd, "alt_click_menu", alt_click))
    report = "\n".join(lines)
    print(report)
    with open(os.path.join(OUT, "report_sendinput.txt"), "w", encoding="utf-8") as f:
        f.write(report)
    print("If a menu is still open, close it yourself.")


if __name__ == "__main__":
    input(__doc__ + "\nPress Enter to start...")
    main()

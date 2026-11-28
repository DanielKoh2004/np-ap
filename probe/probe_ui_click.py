"""
Decisive background-mouse test: PostMessage-click the round ESC/menu button
under the minimap (top-left of the HUD) while the game is NOT focused.
If a menu opens, background mouse input works.

Same setup as before: admin terminal, game windowed in the open world with no menus,
click this terminal so the game isn't focused, then press Enter. Close the menu yourself afterwards.
"""
import os
import time

import win32api
import win32con
import win32gui

from probe_background import OUT, capture_printwindow, diff, find_game_window, save

# ESC button position measured on a 1920-wide client (x=46, y=40)
BTN_X, BTN_Y, REF_W = 46, 40, 1920


def main():
    hwnd = find_game_window()
    if not hwnd:
        print("Game window not found")
        return
    l, t, r, b = win32gui.GetClientRect(hwnd)
    s = (r - l) / REF_W
    x, y = int(BTN_X * s), int(BTN_Y * s)
    lp = win32api.MAKELONG(x, y)

    before = capture_printwindow(hwnd)
    win32api.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, lp)
    time.sleep(0.05)
    win32api.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lp)
    time.sleep(0.08)
    win32api.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lp)
    time.sleep(2.0)
    after = capture_printwindow(hwnd)
    save("4_before_ui_click.png", before)
    save("4_after_ui_click.png", after)
    msg = f"PostMessage click on HUD ESC button ({x},{y}) -> frame diff {diff(before, after):.1f}"
    print(msg)
    with open(os.path.join(OUT, "report_ui_click.txt"), "w", encoding="utf-8") as f:
        f.write(msg)


if __name__ == "__main__":
    input(__doc__ + "\nPress Enter when ready (game NOT focused)...")
    main()

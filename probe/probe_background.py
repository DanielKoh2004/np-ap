"""
Azur Promilia (JP PC) - capture & background-input probe.

Answers two questions before we commit to an architecture:
  1. Can we screenshot the game window while it's covered/unfocused? (PrintWindow)
  2. Does the game react to PostMessage keyboard input while unfocused? (ok-nte style)

Usage (run from an ADMIN terminal - the game runs elevated because of ACE,
and Windows blocks messages from a non-admin process to an elevated window):
    pip install -r requirements.txt
    1. Start the game, load into the open world (normal HUD, no menus open).
    2. Put the game in WINDOWED mode, 1920x1080 if possible.
    3. Click on this terminal so the GAME IS NOT FOCUSED, then press Enter.
Results + screenshots go to probe/out/.
"""
import ctypes
import os
import sys
import time

import numpy as np
import psutil
import win32api
import win32con
import win32gui
import win32process
import win32ui
from PIL import Image

GAME_EXE = "AzurPromiliaJP.exe"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor DPI aware: real pixel sizes


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def find_game_window():
    pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == GAME_EXE.lower()}
    found = []

    def cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return True
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if pid in pids:
            l, t, r, b = win32gui.GetClientRect(hwnd)
            if r - l > 200 and b - t > 200:
                found.append(hwnd)
        return True

    win32gui.EnumWindows(cb, None)
    return found[0] if found else None


def capture_printwindow(hwnd) -> np.ndarray:
    l, t, r, b = win32gui.GetClientRect(hwnd)
    w, h = r - l, b - t
    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(mfc_dc, w, h)
    save_dc.SelectObject(bmp)
    # PW_CLIENTONLY(1) | PW_RENDERFULLCONTENT(2) -> needed for DX11/12 games
    ctypes.windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 3)
    info = bmp.GetInfo()
    arr = np.frombuffer(bmp.GetBitmapBits(True), dtype=np.uint8).reshape(info["bmHeight"], info["bmWidth"], 4)
    win32gui.DeleteObject(bmp.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)
    return arr[:, :, 2::-1].copy()  # BGRA -> RGB


def capture_screen(hwnd) -> np.ndarray:
    import mss
    l, t, r, b = win32gui.GetClientRect(hwnd)
    x, y = win32gui.ClientToScreen(hwnd, (0, 0))
    with mss.mss() as sct:
        img = np.array(sct.grab({"left": x, "top": y, "width": r - l, "height": b - t}))
    return img[:, :, 2::-1].copy()


def save(name, arr):
    Image.fromarray(arr).save(os.path.join(OUT, name))


def diff(a, b) -> float:
    if a.shape != b.shape:
        return -1.0
    return float(np.mean(np.abs(a.astype(np.int16) - b.astype(np.int16))))


def post_key(hwnd, vk):
    scan = win32api.MapVirtualKey(vk, 0)
    down = 1 | (scan << 16)
    up = down | (1 << 30) | (1 << 31)
    win32api.PostMessage(hwnd, win32con.WM_KEYDOWN, vk, down)
    time.sleep(0.08)
    win32api.PostMessage(hwnd, win32con.WM_KEYUP, vk, up)


def main():
    report = []
    log = lambda s: (print(s), report.append(s))

    log(f"admin: {is_admin()}")
    if not is_admin():
        log("WARNING: not admin - PostMessage to the (elevated) game will be silently dropped. Rerun as admin.")

    hwnd = find_game_window()
    if not hwnd:
        log(f"Game window not found ({GAME_EXE} not running?)")
        return
    l, t, r, b = win32gui.GetClientRect(hwnd)
    log(f"hwnd=0x{hwnd:X} title={win32gui.GetWindowText(hwnd)!r} client={r - l}x{b - t}")
    log(f"game focused: {win32gui.GetForegroundWindow() == hwnd}  (should be False for this test)")

    # --- 1. capture ---
    pw = capture_printwindow(hwnd)
    save("1_printwindow.png", pw)
    log(f"PrintWindow mean brightness: {pw.mean():.1f}  (~0 = black = PrintWindow blocked)")
    try:
        sc = capture_screen(hwnd)
        save("1_screen.png", sc)
        log(f"Screen-region capture mean brightness: {sc.mean():.1f}  (only valid if game is visible on screen)")
    except Exception as e:
        log(f"screen capture failed: {e}")

    # --- 2. background keyboard via PostMessage: ESC should open the pause/main menu ---
    before = capture_printwindow(hwnd)
    post_key(hwnd, win32con.VK_ESCAPE)
    time.sleep(2.0)
    after = capture_printwindow(hwnd)
    save("2_before_esc.png", before)
    save("2_after_esc.png", after)
    d = diff(before, after)
    log(f"PostMessage ESC -> frame diff {d:.1f}  (>15 likely reacted; <5 likely ignored)")
    if d > 15:
        post_key(hwnd, win32con.VK_ESCAPE)  # close the menu again
        time.sleep(1.0)

    # --- 3. background mouse via PostMessage: click screen centre (harmless on open-world HUD) ---
    cx, cy = (r - l) // 2, (b - t) // 2
    lp = win32api.MAKELONG(cx, cy)
    before = capture_printwindow(hwnd)
    win32api.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, lp)
    win32api.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lp)
    time.sleep(0.08)
    win32api.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lp)
    time.sleep(1.5)
    after = capture_printwindow(hwnd)
    save("3_before_click.png", before)
    save("3_after_click.png", after)
    log(f"PostMessage click -> frame diff {diff(before, after):.1f}  (a centre click usually = normal attack)")

    with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    print(f"\nSaved to {OUT}. Send me report.txt (and the PNGs if anything looks odd).")


if __name__ == "__main__":
    input(__doc__ + "\nPress Enter when ready (game NOT focused)...")
    main()

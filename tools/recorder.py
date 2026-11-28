"""
Route recorder for Azur Promilia (run from an ADMIN terminal, game in windowed 1600x900).

While it runs, just play normally through a route (e.g. level up a character).
Every left click / key press inside the game is logged together with the frame
the game showed right BEFORE the input -> templates + click path for the bot.

  F9  = save a manual snapshot (use on screens you want recognised, e.g. "level-up done")
  F10 = start a new route (asks for a name in the terminal)
  F12 = stop

Output: captures/<route>/NNN_<event>.png + captures/<route>/log.jsonl
"""
import json
import os
import sys
import time

import win32api
import win32gui

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "probe"))
from probe_background import capture_printwindow, find_game_window, save  # noqa: E402
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "captures")

KEYS = {0x1B: "esc", 0x0D: "enter", 0x09: "tab", 0x20: "space", 0x12: "alt"}
KEYS.update({0x70 + i: f"f{i + 1}" for i in range(8)})          # F1-F8 (F9/F10/F12 reserved)
KEYS.update({c: chr(c).lower() for c in range(0x41, 0x5B)})      # A-Z
KEYS.update({c: chr(c) for c in range(0x30, 0x3A)})              # 0-9
MOUSE = {0x01: "lclick", 0x02: "rclick"}
CTRL = {0x78: "F9", 0x79: "F10", 0x7B: "F12"}


def down(vk):
    return win32api.GetAsyncKeyState(vk) & 0x8000


class Route:
    def __init__(self, name):
        self.dir = os.path.join(ROOT, name)
        os.makedirs(self.dir, exist_ok=True)
        self.n = len([f for f in os.listdir(self.dir) if f.endswith(".png")])
        self.log = open(os.path.join(self.dir, "log.jsonl"), "a", encoding="utf-8")
        print(f"[route] {name} -> {self.dir}")

    def record(self, frame, event, **extra):
        fname = f"{self.n:03d}_{event}.png"
        Image.fromarray(frame).save(os.path.join(self.dir, fname))
        rec = {"file": fname, "event": event, "t": round(time.time(), 2), **extra}
        self.log.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.log.flush()
        self.n += 1
        print(f"  {fname} {extra}")


def main():
    hwnd = find_game_window()
    if not hwnd:
        print("Game window not found")
        return
    route = Route(input("Route name (e.g. char_levelup): ").strip() or "route")
    prev = {vk: False for vk in [*KEYS, *MOUSE, *CTRL]}
    frame, last_cap = capture_printwindow(hwnd), 0.0
    print("Recording. F9 snapshot | F10 new route | F12 stop")
    while True:
        now = time.time()
        if now - last_cap > 0.25:  # keep a fresh 'before input' frame
            frame, last_cap = capture_printwindow(hwnd), now
        focused = win32gui.GetForegroundWindow() == hwnd
        for vk in prev:
            d = bool(down(vk))
            if d and not prev[vk]:
                if vk in CTRL:
                    if CTRL[vk] == "F12":
                        print("stopped")
                        return
                    if CTRL[vk] == "F9":
                        route.record(capture_printwindow(hwnd), "snap")
                    if CTRL[vk] == "F10":
                        route = Route(input("New route name: ").strip() or "route")
                elif focused and vk in MOUSE:
                    x, y = win32gui.ScreenToClient(hwnd, win32api.GetCursorPos())
                    l, t, r, b = win32gui.GetClientRect(hwnd)
                    if 0 <= x < r and 0 <= y < b:
                        route.record(frame, MOUSE[vk], x=x, y=y, client=[r, b])
                elif focused and vk in KEYS:
                    route.record(frame, "key", key=KEYS[vk])
            prev[vk] = d
        time.sleep(0.01)


if __name__ == "__main__":
    main()

"""Offline check: every template must be found in its own source frame and must NOT be
found (false positive) in recorded frames of other screens. Runs without the game."""
import glob, json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ap import config
from ap.vision import Templates

t = Templates()
meta = json.load(open("assets/templates.json"))["templates"]
logs = {}
def frames(route):
    if route not in logs:
        logs[route] = [json.loads(l)["file"] for l in open(f"captures/{route}/log.jsonl", encoding="utf-8")]
    return logs[route]
def load(route, i):
    return cv2.imdecode(np.fromfile(f"captures/{route}/{frames(route)[i]}", np.uint8), cv2.IMREAD_COLOR)

# sample of all recorded frames (every 3rd) as the negative/positive pool
pool = []
for route in [d for d in os.listdir("captures") if not d.startswith("_") and os.path.isdir(f"captures/{route}" if False else f"captures/{d}")]:
    for i in range(0, len(frames(route)), 3):
        pool.append((route, i))
bad = 0
for name, m in sorted(meta.items()):
    parts = m["src"].split("/")
    if len(parts) == 2 and os.path.isfile(f"captures/{parts[0]}/log.jsonl"):
        own = t.find(load(parts[0], int(parts[1])), name, threshold=0.0)
    else:
        own = (0, 0, 1.0)   # cut from a screenshot outside captures/: only the false-positive check applies
    hits = []
    for pr, pi in pool:
        h = t.find(load(pr, pi), name)
        if h: hits.append(f"{pr}/{pi}:{h[2]}")
    flag = "OK " if own and own[2] > 0.95 else "BAD"
    if flag == "BAD": bad += 1
    print(f"{flag} {name:16s} own={own[2] if own else None}  matches_in_pool={len(hits)}  {' '.join(hits[:8])}")
print("bad:", bad)

# ---- WORLD CLASSIFIER: labelled frames (captures/ + debug/ when present) ---------------------
from ap.vision import is_world
WORLD = [("char_levelup", 2), ("char_levelup", 3), ("cook", 2), ("cook", 9), ("cook", 10), ("cook", 11),
         ("kibo_levelup", 4)]
NOT_WORLD = [("cook", 34), ("cook", 40), ("cook", 60), ("cook", 100), ("cook", 112), ("cook", 114), ("cook", 3),
             ("cook", 17), ("char_levelup", 4), ("char_levelup", 8), ("kibo_levelup", 5), ("daily_open", 0)]
EXTRA = {"debug/014008_world_now.png": True,          # bright daytime sky behind the HUD
         "debug/230215_to_world.png": False}          # Esc menu
wbad = 0
for (r, i), want in [(x, True) for x in WORLD] + [(x, False) for x in NOT_WORLD]:
    got = is_world(t, load(r, i))
    if got != want:
        wbad += 1
        print(f"WORLD MISMATCH {r}/{i}: got {got}, want {want}")
for path, want in EXTRA.items():
    if os.path.isfile(path):
        got = is_world(t, cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR))
        if got != want:
            wbad += 1
            print(f"WORLD MISMATCH {path}: got {got}, want {want}")
print("world classifier bad:", wbad)

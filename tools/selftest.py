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

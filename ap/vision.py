"""Template matching against the reference-resolution frame."""
import json
import os

import cv2
import numpy as np

from . import config, paths

ROOT = paths.ASSETS


def _white(img, thr=215):
    return ((img.min(axis=2) > thr) * 255).astype(np.uint8)


class Templates:
    def __init__(self):
        meta = json.load(open(os.path.join(ROOT, "templates.json"), encoding="utf-8"))["templates"]
        self.box = {k: v["box"] for k, v in meta.items()}
        self.mode = {k: v.get("mode", "color") for k, v in meta.items()}
        self.thr = {k: v.get("threshold") for k, v in meta.items()}   # per-template default
        self.img = {}
        for k in meta:
            data = np.fromfile(os.path.join(ROOT, "templates", f"{k}.png"), np.uint8)
            self.img[k] = cv2.imdecode(data, cv2.IMREAD_COLOR)

    SCALES = (1.0, 0.95, 1.05, 1.12, 0.92)   # buttons grow 5-12% while hovered (some templates were cut mid-hover)

    def _tpls(self, name):
        base = self.img[name]
        for sc in self.SCALES:
            yield base if sc == 1.0 else cv2.resize(base, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)

    def find(self, frame, name, roi=None, threshold=None):
        if threshold is None:
            threshold = self.thr.get(name)
        best = None
        for tpl in self._tpls(name):
            hit = self._find1(frame, name, tpl, roi, threshold)
            if hit and (best is None or hit[2] > best[2]):
                best = hit
            if best and best[2] > 0.95:
                break
        return best

    def _find1(self, frame, name, tpl, roi, threshold):
        """Return (cx, cy, score) of the best match, or None.
        roi: None = around the recorded position, 'full' = whole frame, or (x, y, w, h)."""
        th, tw = tpl.shape[:2]
        H, W = frame.shape[:2]
        if roi == "full":
            x0, y0, x1, y1 = 0, 0, W, H
        elif roi is None:
            bx, by, bw, bh = self.box[name]
            m = config.SEARCH_MARGIN
            x0, y0, x1, y1 = max(bx - m, 0), max(by - m, 0), min(bx + bw + m, W), min(by + bh + m, H)
        else:
            x, y, w, h = roi
            x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 - x0 < tw or y1 - y0 < th:
            return None
        sub = frame[y0:y1, x0:x1]
        if self.mode[name] == "white":      # header text over changing backgrounds
            sub, tpl = _white(sub), _white(tpl)
        elif self.mode[name] == "gray":     # text whose row background changes (active/claimed)
            sub, tpl = cv2.cvtColor(sub, cv2.COLOR_BGR2GRAY), cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY)
        res = cv2.matchTemplate(sub, tpl, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        if score < (config.MATCH_THRESHOLD if threshold is None else threshold):
            return None
        return x0 + loc[0] + tw // 2, y0 + loc[1] + th // 2, round(float(score), 3)

    def find_all(self, frame, name, roi="full", threshold=None):
        """All non-overlapping matches (any scale), top to bottom."""
        x0, y0 = (0, 0) if roi == "full" else roi[:2]
        sub = frame if roi == "full" else frame[roi[1]:roi[1] + roi[3], roi[0]:roi[0] + roi[2]]
        thr = config.MATCH_THRESHOLD if threshold is None else threshold
        hits = []
        for tpl in self._tpls(name):
            th, tw = tpl.shape[:2]
            if sub.shape[0] < th or sub.shape[1] < tw:
                continue
            res = cv2.matchTemplate(sub, tpl, cv2.TM_CCOEFF_NORMED)
            while True:
                _, score, _, loc = cv2.minMaxLoc(res)
                if score < thr:
                    break
                hits.append((x0 + loc[0] + tw // 2, y0 + loc[1] + th // 2, round(float(score), 3)))
                res[max(loc[1] - th // 2, 0):loc[1] + th // 2 + 1, max(loc[0] - tw // 2, 0):loc[0] + tw // 2 + 1] = -1
        merged = []
        for h in sorted(hits, key=lambda h: -h[2]):          # drop duplicates from other scales
            if all(abs(h[1] - m[1]) > 15 or abs(h[0] - m[0]) > 30 for m in merged):
                merged.append(h)
        return sorted(merged, key=lambda h: h[1])


# Open-world HUD anchors (white-text matching, so the scenery behind them doesn't matter).
# World = at least WORLD_MIN of them visible: one HUD element changing (events, unlocks,
# notification dots, a bright sky) can't break detection, and no menu/battle screen has 2.
WORLD_ANCHORS = ("world_hud", "hud_minimap_esc", "hud_keys_left")
WORLD_MIN = 2


def world_anchors(t, frame):
    return {a: t.find(frame, a) for a in WORLD_ANCHORS}


def is_world(t, frame):
    return sum(1 for hit in world_anchors(t, frame).values() if hit) >= WORLD_MIN

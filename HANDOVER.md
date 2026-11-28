# np-ap — handover (updated 2026-11-29 01:45 SGT)

Auto-daily bot + GUI for **Azur Promilia, JP PC client** (Manjuu/Yostar, launched 2026-11-26).
Repo: **`DanielKoh2004/np-ap`** (public). Local: `C:\Users\user\Desktop\Project\np-ap`.
Released: **v0.1.0–v0.1.2** (GitHub Releases, built by CI). Next: **v0.1.3** (world detection, stop flag, list paging).

**Working rules from the owner**
- Never patch only the case at hand — every fix must remove the whole class of failure.
- (Claude-side lesson) After writing files to the owner's disk, **re-read them on the disk to verify**.
  One write reported success but didn't land → v0.1.1 shipped without its exe icon.
  Cause: `device_commit_files` serves a *cached* older copy when a staged path is re-used. Fix: stage under a
  **new unique filename** each time (or edit in place with `device_bash`), then compare `md5sum` on the device.

---

## 0. NEXT TASK — automate *every* daily mission + configurable one-shot

### Goal
1. **One-shot clears all daily missions** (not just the 100-point subset), every day, unattended.
2. **One-shot is user-configurable**: the owner can **add, remove and reorder** the missions/tasks it runs,
   saved in `settings.json` and editable in the GUI.

### Current coverage
| # | Mission (JP, as shown in 活躍 › デイリー) | English | Bot task | State |
|---|---|---|---|---|
| 1 | ログインする | Log in | — (automatic) | ✅ |
| 2 | 原初の潮を200消費する (40 pts) | Spend 200 Primal Tide | `stamina` | ⚠️ written, not run live |
| 3 | キャラクターを1回レベルアップする | Level up a character | `char` | ✅ live |
| 4 | キボを1回レベルアップする | Level up a Kibo | `kibo` | ⚠️ not run live |
| 5 | 農園製作／料理を1回行う | Craft or cook once | `craft` | ⚠️ not run live |
| 6 | アニマを1回レベルアップする | Level up an Anima once | — | ❌ new |
| 7 | キボ1体とスターリンクする | Star-link one Kibo | — | ❌ new |
| 8 | 危機討伐を1回クリアする | Clear Crisis Subjugation once | — | ❌ new |
| 9 | キボファイトに1回参加する | Join one Kibo Fight | — | ❌ new |
| 10 | 敵を30体倒す | Defeat 30 enemies | — | ❌ new (maybe covered by #2 runs — check) |
| 11 | ボスまたは特異体キボを1体、倒すかスターリンクする | Defeat or star-link 1 boss / singular Kibo | — | ❌ new (maybe covered by #8 — check) |

(List seen on 2026-11-28. **Unknown whether the daily pool rotates** — confirm over several days; see design.)

### Investigation per new mission (do this first, cheapest → hardest)
- **#10 / #11 side effects:** after a stamina run (3× 結晶抽出) read the list — do kills count toward 敵を30体倒す?
  Does a 危機討伐 boss count for #11? If yes, those need no own task, only ordering.
- **#6 アニマ:** find the menu (likely character screen tab or ESC hub). Record with `tools/recorder.py`.
  Expect cap/material blockers like `char` → reuse the "skip if blocked, positive check" pattern.
- **#9 キボファイト:** locate entry (ESC hub / 依頼?). Record a full participation. Check if losing still counts.
- **#8 危機討伐:** probably under 依頼 (the stamina route lands there). Record. Uses stamina? Combat = reuse
  `combat.fight_until_chest` or generalise it to "fight until <end template>".
- **#7 スターリンク:** open-world action (HUD hint `キボとスターリンク G`). Hardest: needs a wild Kibo nearby.
  Options to evaluate: a Kibo summoned/near a teleport point; or whether the action works on own Kibo.
  If it truly needs world navigation, flag to owner before building navigation.
- For every route: record (`tools/recorder.py`, F9 on result screens), cut templates, add to
  `assets/templates.json`, keep `tools/selftest.py` at `bad: 0`.

### Recording checklist (owner does this; Claude can't drive the game)
Existing 5 routes stay. New recordings only. Tool: `tools\recorder.py` (or GUI Tools → Route recorder when
running from source). **F10 + type the name between routes** (last time stamina landed inside `cook/`),
**F9** on every screen whose state matters (before *and* after the action), ~1 s pause per screen.
Best done **right after the daily reset** so both todo and claimable states are visible; if a mission is
already done, still walk the route up to the final confirm and F9 there.

| Route name | What to record | F9 snapshots | Owner also tells Claude |
|---|---|---|---|
| `anima` | Level up one Anima once | level-up screen, result; any capped / no-material screen | — |
| `kibofight` | Join one Kibo Fight, entry → result | entry, start, mid-fight, result | does a loss still count? |
| `crisis` | Clear one 危機討伐 | menu, start screen (cost), mid-battle, result/reward | stamina cost? |
| `starlink` | Star-link one Kibo | when the `G` prompt shows, result | how a Kibo is found (walk / near teleport / own Kibo?) — decides if navigation is needed; confirm with owner before building it |
| `daily_list` | Daily mission list after reset | F9 on each scroll page | — (gives active-state row templates for all 11; repeat on other days to see if the pool rotates) |

**No recording, just observe:** after the next stamina + 危機討伐 runs, open the list — did
`敵を30体倒す` and `ボスまたは特異体キボを1体…` progress? If yes they need no own task (`covers=`).

### Design for "all missions" (generalise, don't special-case)
- **Mission registry** (replace the hard-coded `missions.ROWS` + `tasks.ALL` + `settings.TASK_INFO` trio):
  one table, e.g. `ap/registry.py`:
  `key → {row_template, en, jp, task_fn, default_enabled, covers=[other mission keys]}`.
  `covers` lets one task satisfy several missions (stamina runs → kills).
- **Mission-driven run:** read the list → for every row that is `todo`, find the registered task → run in the
  configured order → verify → retry → claim. **Unregistered rows** (rotation, new events): log the row and dump
  a screenshot of it, and show "unsupported mission" in the GUI — never fail silently.
- **Row matching** stays prefix-anchored, gray mode (see §2). New row templates are cut from 1600×900 frames.
- Keep tasks idempotent and start/end in the open world.

### Configurable one-shot (GUI + settings)
- `settings.json`: replace `tasks` dict + `order` list with one ordered list:
  `"oneshot": [{"key": "stamina", "enabled": true, "options": {...}}, ...]` — migrate old files on load.
- **Tasks page** → one-shot editor:
  - list of steps with enable switch, **drag-to-reorder** (or ↑/↓ buttons), **remove**;
  - **Add** button → picker of registered tasks not in the list (and a "claim" step that can be placed
    anywhere, default last);
  - per-step options (stamina runs/multiplier, etc.), "Run only this";
  - **Reset to default order**.
- Daily page "Will run:" hint and mission panel follow the registry (show all 11 missions + unsupported ones).
- CLI `python -m ap run` uses the same configured list.

### Acceptance
- After daily reset, one click → **all supported daily missions claimed**, list reads N/N, summary lists any
  unsupported mission with a screenshot.
- Owner can reorder/remove/add steps in the GUI; order persists across restarts and updates; CLI matches GUI.
- `tools/selftest.py` `bad: 0`; offscreen GUI smoke test passes; CI build green.
- Weekly missions (ウィークリー tab) — out of scope unless the owner asks; note what's there.

---

## 1. Status / immediate housekeeping

| Area | State |
|---|---|
| Character level-up (`char`) | ✅ verified live |
| World detection / back-to-world | ✅ live |
| Mission-list reader (5 rows) | ✅ live |
| Kibo (`kibo`), craft (`craft`), stamina (`stamina`) | ⚠️ not run live yet |
| Claim + 活躍 chests | ⚠️ claim live; chest template cut from *opened* chests |
| GUI (Fluent, light/dark/auto, icons, EN translations) | ✅ offscreen tests |
| Auto-updater | ✅ simulated; live path exercised from v0.1.1 on |
| Packaging + CI | ✅ v0.1.0–v0.1.2 built & released by CI (v0.1.2 = exe/installer icon) |

- **v0.1.3 pending (on disk, not committed):** multi-anchor world detection (fixes Esc-menu loop on bright/changed HUD),
  stop flag reset per job, mission-list bottom confirmation. Owner: `git add . && git commit -m "..." && git push && git tag v0.1.3 && git push origin v0.1.3`.
- **Revoke** the GitHub PAT the owner pasted in chat (exposed; never used).
- Claude has **no push access** to `DanielKoh2004/np-ap` (session GitHub creds are another account); owner pushes.
- First live stamina run dumps `debug\*chest_dropdown_open.png` → cut `chest_x3` template (code looks for `chest_x{N}`).

---

## 2. Hard-won facts (don't rediscover these)

- **Engine:** Unity 2022.3.62f3, IL2CPP, **new Input System**. **Anti-cheat: ACE** (Tencent, kernel `ACE-*.sys`).
  Game runs **elevated** → anything sending input must run as **admin**.
- **Keyboard must be scan codes** (`KEYEVENTF_SCANCODE`). VK SendInput and PostMessage keys are ignored.
- **Mouse:** SendInput works. Background PostMessage clicks: button registers, position = real cursor
  → **no background mode**, foreground only. Open-world cursor is locked → use hotkeys (C, P, X, F5, Esc, F).
- **Capture:** `PrintWindow(hwnd, 3)` works even when covered.
- **Resolution:** templates at **windowed 1600×900**; UI scales with **height** (factor from 1920×1002 = 0.898).
- **Hover enlarges buttons 5–12 %** → multi-scale matching (1.0, .95, 1.05, 1.12, .92).
- Template modes: `white` (header text over scenes), `gray` (mission rows; bg differs claimed/active), `color`.
- Mission text = **prefix anchored at x≈795** (else `キボを1回` matches in `…特異体キボを1体…`).
- **Daily list re-sorts** (claimed sink) → page by scrolling until the list stops moving; never use positions.
- **Menus fade:** HUD returns ~1–2 s after Esc → poll `in_world(wait=…)`.
- **Open-world detection = 2 of 3 white-text HUD anchors** (`world_hud` icon row, `hud_minimap_esc`, `hud_keys_left`; `vision.is_world`). Colour matching of the icon row failed on a bright daytime sky (0.64) and the icon row's content changes (events/unlocks). Bottom-right Shift/Q/E/R is NOT an anchor (also in battle). `tools/selftest.py` has a labelled world classifier test.
- **Stop flag** is cleared at the start of every GUI job (a stopped run used to abort the next Test connection).
- **Mission list paging:** a 'no movement' after a scroll is confirmed by a second, larger scroll before treating it as the bottom (a lost wheel event made kibo/craft rows 'Not found').
- Char cap text `星識レベルをNNにするとレベルアップ可能` — template excludes the number. レベルアップ button
  looks identical usable or not.
- **F5 = 活躍 (daily missions).** 結晶抽出 chest costs 30 原初の潮 × multiplier (≤3).
- Game log `AZUPRO_JP\PersistentDataPath\Log\MJLog_*.log` logs scene loads (`切换场景流程`) — possible loading signal.
- Claude's computer-use **cannot drive the game** (VK input). Use the recorder; owner plays routes.
- Fluent `SpinBox` renders blank (offscreen, v1.11.3) → GUI uses ComboBoxes for numbers.

---

## 3. Architecture

```
ap/
  paths.py     source vs frozen paths; user data → %LOCALAPPDATA%\np-ap when installed
  config.py    runtime constants + STOP event (overwritten from settings.json)
  settings.py  settings.json load/save/defaults, TASK_INFO, MISSION_EN (EN/JP mission names), theme
  window.py    find game window (by exe), PrintWindow capture → 1600×900 BGR
  inputs.py    SendInput: scan-code keys, clicks, scroll, focus (Alt-tap trick)
  vision.py    template matching: ROI from templates.json, modes color/white/gray, multi-scale
  bot.py       wait/find/click/key, to_world() (Esc / close-X), sleep() honours STOP; Stopped/StepFailed
  missions.py  read daily list → {task: claimed|claimable|todo|unknown}; pages() scroll-until-stable
  tasks.py     stamina, char_levelup, kibo_feed, craft, claim_daily
  combat.py    arena loop: click-attack + E/Q/R, step forward, until chest prompt
  runner.py    test_connection, preflight, run() = read → run pending → verify → retry → claim+final read;
               F-key stop watcher
  updater.py   GitHub latest release → download setup → silent install → quit (installer relaunches)
  gui.py       PySide6 + Fluent: Daily (banner, connection, run, missions EN/JP, log) / Tasks / Tools / Settings
  __main__.py  CLI: python -m ap run|missions|check
assets/templates.json + templates/*.png · assets/icon/np-ap.{ico,png}
tools/selftest.py · tools/recorder.py (F9 snap, F10 new route, F12 stop) · probe/ (early experiments)
packaging/np-ap.spec (onedir, uac_admin, icon) · packaging/installer.iss (per-user Inno Setup)
.github/workflows/release.yml (tag vX.Y.Z → exe + setup + zip → Release) · build.bat · run_gui.bat · app.py
```

**Adding a template:** crop from a 1600×900 frame → `templates.json` `{box, src, mode?}` → selftest `bad: 0`.
**Adding a task (today):** record route → templates → `tasks.<fn>` (open world in/out, `StepFailed` on dead ends)
→ `tasks.ALL/ORDER` → `missions.ROWS` row template → `settings.TASK_INFO/MISSION_EN/DEFAULTS`
(the next task replaces this with the registry, §0).

## 4. Testing
- Offline: `python tools/selftest.py` (needs `captures\`, git-ignored — contains the owner's UID).
- Live read-only: GUI Test connection / Read from game; CLI `python -m ap check|missions`.
- Live single task: `python -m ap run char --force`.
- GUI smoke tests: Linux container, `QT_QPA_PLATFORM=offscreen`, win32 modules stubbed, fake `runner.run`.

## 5. Release
`git tag vX.Y.Z && git push origin vX.Y.Z` → CI (version from tag, import sanity, packaging check,
PyInstaller, Inno Setup, zip, Release). Installed apps offer the update on start.
Install `%LOCALAPPDATA%\Programs\np-ap`; data `%LOCALAPPDATA%\np-ap`. Unsigned → SmartScreen warning.

## 6. Context
Educational project for the owner and friends. Game ToS likely forbids automation; README has the disclaimer.
References: ok-nte (ok-script, background via window messages) and MaaEnd (MaaFramework, foreground).

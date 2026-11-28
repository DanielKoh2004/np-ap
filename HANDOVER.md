# np-ap — handover (2026-11-29)

Auto-daily bot + GUI for **Azur Promilia, JP PC client** (Manjuu/Yostar, launched 2026-11-26).
Repo: `DanielKoh2004/np-ap` (public). Local: `C:\Users\user\Desktop\Project\np-ap`.
Version: **0.1.0** (not yet pushed/tagged at time of writing).

**Working rule from the owner:** never patch only the case at hand — every fix must remove the whole
class of failure (e.g. cap check is number-free, mission rows are found by text not position).

---

## 1. Status

| Area | State |
|---|---|
| Character level-up (`char`) | ✅ verified live (skips capped chars, levels first eligible, confirmed via mission list) |
| World detection / back-to-world | ✅ live (after timing fix) |
| Mission-list reader | ✅ offline on recordings; read live during char test |
| Kibo feed (`kibo`), craft (`craft`) | ⚠️ written from recordings, **not run live yet** |
| Stamina (`stamina`) incl. auto-battle | ⚠️ **not run live**; combat is simplistic; ×3 chest option has no template yet |
| Claim (`claim`) + activity chests | ⚠️ claim ran live; chest template cut from *opened* chests — unclaimed look unverified |
| GUI (Fluent) | ✅ offscreen tests (settings persist, live states, Stop); not yet opened on Windows by owner |
| Auto-updater | ✅ simulated flow; real path untested until first release exists |
| Packaging + CI | ⚠️ written, **never built** — first tag push is the real test |

**Immediate next steps**
1. Owner pushes + tags `v0.1.0` (commands in README / last chat). Watch the Actions run; fix spec/iss if the first build fails.
2. **Revoke the GitHub PAT** the owner pasted into chat (it's exposed). Not used by Claude.
3. After daily reset (JP), run one-shot live; check kibo/craft/stamina/chests. First stamina run dumps
   `debug\*chest_dropdown_open.png` → cut `chest_x3` template from it (code already looks for `chest_x{N}`).
4. Tune combat if 結晶抽出 doesn't clear reliably.

---

## 2. Hard-won facts (don't rediscover these)

- **Engine:** Unity 2022.3.62f3, IL2CPP, **new Input System**. **Anti-cheat: ACE** (Tencent, kernel `ACE-*.sys`).
  Game runs **elevated** → anything sending input must run as **admin** (UIPI drops it otherwise).
- **Keyboard must be scan codes** (`KEYEVENTF_SCANCODE`). Virtual-key SendInput and PostMessage keys are ignored.
- **Mouse:** SendInput works. Background PostMessage clicks register as *button* events but position comes
  from the real cursor → **no background mode**; bot is foreground (MaaEnd-style).
  In the open world the cursor is locked; hotkeys used instead of HUD clicks (C, P, X, F5, Esc, F).
- **Capture:** `PrintWindow(hwnd, PW_CLIENTONLY|PW_RENDERFULLCONTENT=3)` works, even covered.
- **Resolution:** templates cut at **windowed 1600×900**. UI scales with **height**, not width
  (1920×1002 screenshots → factor 0.898). Non-16:9 changes layout → preflight refuses.
- **Buttons grow ~5–12 % on hover** → matcher tries scales (1.0, .95, 1.05, 1.12, .92).
  Some templates were cut mid-hover.
- **Header text over changing scenes** → `mode: white` (match white-text mask). Mission rows → `mode: gray`
  (row background differs claimed vs active). Mission text is matched as a **prefix anchored at x≈795**
  (else `キボを1回` matches inside `ボスまたは特異体キボを1体…`).
- **Daily list re-sorts** (claimed rows sink) → never use positions; page with scroll until list stops moving.
- **Menus fade:** after Esc the HUD needs ~1–2 s; always poll (`in_world(wait=…)`), never single-check.
- **Character cap:** message `星識レベルをNNにするとレベルアップ可能`; template excludes the number.
  The レベルアップ button looks the same whether usable or not.
- **F5 = 活躍 (daily missions).** ESC-menu also shows 依頼 etc.
- Stamina: 結晶抽出 chest costs 30 原初の潮 ×multiplier (dropdown up to ×3). Mission needs 200 → 3 runs ×3.
- Game log `AZUPRO_JP\PersistentDataPath\Log\MJLog_*.log` logs scene loads (`切换场景流程`) — possible
  future signal for loading screens (read-only, safe).
- Computer-use (Claude's desktop control) **cannot drive the game**: it sends virtual-key input. Use the recorder.

---

## 3. Architecture

```
ap/
  paths.py     source vs frozen paths; user data → %LOCALAPPDATA%\np-ap when installed
  config.py    runtime constants + STOP event (overwritten from settings.json)
  settings.py  settings.json load/save/defaults, TASK_INFO
  window.py    find game window (by exe), PrintWindow capture → 1600×900 BGR
  inputs.py    SendInput: scan-code keys, clicks, scroll, focus (Alt-tap trick)
  vision.py    template matching: per-template ROI from templates.json, modes color/white/gray, multi-scale
  bot.py       wait/find/click/key, to_world() recovery (Esc / close-X alternation), Stopped/StepFailed
  missions.py  read daily list → {task: claimed|claimable|todo|unknown}; pages() scroll-until-stable
  tasks.py     stamina, char_levelup, kibo_feed, craft, claim_daily
  combat.py    arena loop: click-attack + E/Q/R, step forward, until chest prompt
  runner.py    test_connection, preflight, run() = read → run pending → verify → retry → claim+final read
  updater.py   GitHub latest release → download setup → silent install → quit (installer relaunches)
  gui.py       PySide6 + PySide6-Fluent-Widgets: Daily / Tasks / Tools / Settings
  __main__.py  CLI: python -m ap run|missions|check
assets/templates.json + templates/*.png   (box = recorded position, mode, src)
tools/selftest.py   every template found in own frame, no false positives in recordings
tools/recorder.py   records clicks/keys + pre-input frames per route (F9 snap, F10 new route, F12 stop)
probe/              the original capture/input experiments
packaging/np-ap.spec (onedir, uac_admin, no UPX) · packaging/installer.iss (per-user, Inno Setup)
.github/workflows/release.yml   tag vX.Y.Z → build exe + setup + portable zip → GitHub Release
build.bat (local build) · run_gui.bat (dev, self-elevating) · app.py (exe entry)
```

**Run flow:** preflight (16:9, admin, reach world) → read missions → run tasks whose mission isn't
done (or `--force`) → re-read → retry still-todo (max_attempts) → claim (+ chests) + final read.
Any failure dumps `debug\HHMMSS_<tag>.png`.

**Adding a template:** crop from a 1600×900 frame, add `{box, src, mode?}` to templates.json,
run `tools/selftest.py` (must stay `bad: 0`).

**Adding a task:** record the route with `tools/recorder.py`, cut templates, write `tasks.<fn>`
(start & end in open world, use `bot.wait/click_tpl`, raise `StepFailed` on dead ends), register in
`ALL`/`ORDER`, add mission row template + `missions.ROWS` entry, add `settings.TASK_INFO`/DEFAULTS.

---

## 4. Daily missions (JP, 20 pts each unless noted; 100 needed)

ログインする · 原初の潮を200消費する (40) · キャラクター/キボ/アニマを1回レベルアップする ·
農園製作／料理を1回行う · キボ1体とスターリンクする · 危機討伐を1回クリア · キボファイトに1回参加 ·
敵を30体倒す · ボスまたは特異体キボを1体倒すかスターリンク.
Bot covers login+stamina+char+kibo+craft = 120. Open-world combat missions are out of scope for now.

## 5. Testing

- Offline: `python tools/selftest.py` (needs `captures\`, git-ignored — contains the owner's UID).
- Live, read-only: GUI → Test connection / Read from game; CLI `python -m ap check|missions`.
- Live single task: `python -m ap run char --force`.
- GUI offscreen smoke tests were done in a Linux container with stubbed win32 modules
  (`QT_QPA_PLATFORM=offscreen`). Note: Fluent `SpinBox` renders blank offscreen (v1.11.3) → GUI uses ComboBoxes.

## 6. Release

`git tag vX.Y.Z && git push origin vX.Y.Z` → CI writes `ap/_version.py`, sanity-imports, PyInstaller,
Inno Setup (`np-ap-setup-X.Y.Z.exe`), portable zip, GitHub Release. Installed apps auto-offer the update.
Install dir `%LOCALAPPDATA%\Programs\np-ap`; data `%LOCALAPPDATA%\np-ap` (survives updates).
Exe is unsigned → SmartScreen warning expected.

## 7. Context

Educational project for the owner and friends. Game ToS likely forbids automation (ok-nte's game
explicitly bans "auto-farming"); README carries the disclaimer. References studied: ok-nte (ok-script,
background via window messages) and MaaEnd (MaaFramework, foreground).

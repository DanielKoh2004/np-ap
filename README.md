# np-ap — Azur Promilia (JP PC) auto-daily

> **Educational project.** Automating a live game may break its terms of service and can get an
> account banned. Use at your own risk. np-ap only looks at the screen and presses keys/clicks —
> it never reads game memory or modifies game files.

Foreground bot in the style of MaaEnd: screenshots via PrintWindow, input via SendInput scan codes.
Fluent GUI like ok-nte. Daily missions it clears (100/100 without open-world combat):

| task | mission | pts |
|---|---|---|
| (login) | ログインする | 20 |
| stamina | 原初の潮を200消費する — 結晶抽出 ×N runs, chest ×1–3 | 40 |
| char | キャラクターを1回レベルアップする | 20 |
| kibo | キボを1回レベルアップする (餌やり) | 20 |
| craft | 農園製作／料理を1回行う | 20 |
| claim | all 受け取る + 活躍 chests | — |

It reads the daily mission list before and after: finished missions are skipped, unfinished ones retried.

## Install (friends)
1. Download **`np-ap-setup-X.Y.Z.exe`** from [Releases](https://github.com/DanielKoh2004/np-ap/releases/latest) and run it
   (Windows SmartScreen may warn because the exe isn't signed: *More info → Run anyway*).
2. Game: Japanese client, **windowed 1600×900**.
3. Start np-ap (accept the admin prompt — the game runs elevated, so the bot must too).
4. **Daily → Test connection** (all green?) → stand in the open world → **Start one-shot**.
   Stop any time with **F12** or the Stop button.

Updates: np-ap checks GitHub on start and offers **Update now** (downloads + installs + restarts).
Settings, log and debug screenshots live in `%LOCALAPPDATA%\np-ap` and survive updates.
Bug report: Tools → Open debug folder, send the newest screenshots + `ap.log`.

## Develop
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\run_gui.bat                                   # GUI from source (asks for admin)
.\.venv\Scripts\python -m ap run|missions|check # CLI
.\.venv\Scripts\python tools\selftest.py        # template self-test (needs captures\ recordings, not in git)
.\.venv\Scripts\python tools\recorder.py        # record a new route
```
Layout: `ap/` bot + GUI · `assets/templates` screen templates (1600×900) · `packaging/` PyInstaller + Inno Setup ·
`.github/workflows/release.yml` CI.

## Release
1. Commit your changes.
2. `git tag v0.2.0 && git push origin v0.2.0`
3. GitHub Actions builds `np-ap-setup-0.2.0.exe` + a portable zip and publishes the release.
   Everyone's app sees it on next start.

Local build without CI: `build.bat` (needs [Inno Setup 6](https://jrsoftware.org/isdl.php) for the installer).

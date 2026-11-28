"""Where things live, in both modes:
  source checkout : everything relative to the project folder
  installed exe   : bundled resources inside the app folder, user data in %LOCALAPPDATA%\\np-ap
                    (so updates/reinstalls never wipe settings, logs or debug screenshots)."""
import os
import sys

FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    RES_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    APP_DIR = os.path.dirname(sys.executable)
    DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", APP_DIR), "np-ap")
else:
    RES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    APP_DIR = RES_DIR
    DATA_DIR = RES_DIR

ASSETS = os.path.join(RES_DIR, "assets")
SETTINGS = os.path.join(DATA_DIR, "settings.json")
LOG = os.path.join(DATA_DIR, "ap.log")
DEBUG = os.path.join(DATA_DIR, "debug")
CAPTURES = os.path.join(APP_DIR, "captures")      # dev only (recordings for the self-test)
TOOLS = os.path.join(APP_DIR, "tools")            # dev only
DEV = not FROZEN and os.path.isdir(CAPTURES)

os.makedirs(DATA_DIR, exist_ok=True)

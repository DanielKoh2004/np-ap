"""Persistent user settings (settings.json in the project root), applied onto ap.config."""
import copy
import json
import os

from . import config, paths

ROOT = paths.DATA_DIR          # working dir for logs/debug (kept for older callers)
PATH = paths.SETTINGS

# what each daily mission means (shown next to the Japanese text read from the game)
MISSION_EN = {
    "login": ("Log in", "ログインする"),
    "stamina": ("Spend 200 Primal Tide", "原初の潮を200消費する"),
    "char": ("Level up a character once", "キャラクターを1回レベルアップする"),
    "kibo": ("Level up a Kibo once", "キボを1回レベルアップする"),
    "craft": ("Craft or cook once", "農園製作／料理を1回行う"),
}

TASK_INFO = {  # key: (title, mission text, description)
    "stamina": ("Stamina (結晶抽出)", "原初の潮を200消費する",
                "Runs デイリー依頼 › 結晶抽出 solo, auto-battles, opens the chest with the chosen multiplier."),
    "char": ("Character level-up", "キャラクターを1回レベルアップする",
             "Levels up the first character that isn't capped, using one EXP material."),
    "kibo": ("Kibo feeding", "キボを1回レベルアップする",
             "Opens キボ小屋 and feeds the selected Kibo once (餌やり)."),
    "craft": ("Crafting", "農園製作／料理を1回行う",
              "Opens the crafting book and starts one production of the selected recipe."),
    "claim": ("Claim rewards", "受け取る / 活躍 chests",
              "Claims every finished mission and opens the daily activity chests."),
}

DEFAULTS = {
    "tasks": {"stamina": True, "char": True, "kibo": True, "craft": True, "claim": True},
    "order": ["stamina", "char", "kibo", "craft", "claim"],
    "stamina_runs": 3,
    "chest_multiplier": 3,
    "battle_timeout": 330,
    "match_threshold": 0.82,
    "start_delay": 3,
    "max_attempts": 2,
    "verify_missions": True,
    "save_debug": True,
    "stop_hotkey": "F12",
    "game_exe": "AzurPromiliaJP.exe",
    "theme": "auto",                 # auto | light | dark
}

HOTKEYS = {f"F{i}": 0x6F + i for i in range(1, 13)}   # VK_F1 = 0x70


def load():
    s = copy.deepcopy(DEFAULTS)
    try:
        with open(PATH, encoding="utf-8") as f:
            user = json.load(f)
        for k, v in user.items():
            if k in s and isinstance(s[k], dict) and isinstance(v, dict):
                s[k].update(v)
            elif k in s:
                s[k] = v
    except FileNotFoundError:
        pass
    except Exception as e:  # corrupt file: keep defaults, don't crash the app
        print("settings.json unreadable, using defaults:", e)
    apply(s)
    return s


def save(s):
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)
    apply(s)


def apply(s):
    config.STAMINA_RUNS = int(s["stamina_runs"])
    config.CHEST_MULTIPLIER = int(s["chest_multiplier"])
    config.BATTLE_TIMEOUT = int(s["battle_timeout"])
    config.MATCH_THRESHOLD = float(s["match_threshold"])
    config.SAVE_DEBUG = bool(s["save_debug"])
    config.GAME_EXE = s["game_exe"]
    config.DEBUG_DIR = paths.DEBUG

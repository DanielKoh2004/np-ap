"""User-tunable settings."""
REF_W, REF_H = 1600, 900          # resolution the templates were cut at (windowed 1600x900)
GAME_EXE = "AzurPromiliaJP.exe"

MATCH_THRESHOLD = 0.82            # template match score needed to count as "found"
SEARCH_MARGIN = 90                # px around a template's recorded position to search

STAMINA_RUNS = 3                  # 結晶抽出 runs
CHEST_MULTIPLIER = 3              # 1-3; x3 = 90 原初の潮 per chest
BATTLE_TIMEOUT = 330              # s, the stage limit is 6:00

DEBUG_DIR = "debug"               # frames saved here when something goes wrong
SAVE_DEBUG = True                 # write debug screenshots on failures

import threading as _threading
STOP = _threading.Event()         # set by the Stop button / hotkey; checked by every bot action

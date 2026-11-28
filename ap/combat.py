"""Very simple arena combat: hold position, spam attack + skills, walk forward now and then.
Ends when the chest interaction prompt shows up (or the timeout hits)."""
import logging
import time

from . import config, inputs

log = logging.getLogger("ap")

ROTATION = ["e", "q", "r"]


def fight_until_chest(bot):
    start = time.time()
    i = 0
    cx, cy = bot.game.to_screen(config.REF_W // 2, config.REF_H // 2)
    while time.time() - start < config.BATTLE_TIMEOUT:
        bot.focus()
        if bot.find("chest_prompt"):
            log.info("chest prompt after %.0fs", time.time() - start)
            return True
        if bot.find("results_title", fresh=False):
            return True
        for _ in range(4):                       # basic attack string
            inputs.mouse_click(cx, cy)
            bot.sleep(0.12)
        inputs.tap(ROTATION[i % len(ROTATION)])  # skills (no-op while on cooldown)
        i += 1
        if i % 6 == 0:                           # drift forward towards enemies / the chest
            inputs.hold("w", 0.6)
        if i % 15 == 0:                          # swap character occasionally
            inputs.tap(str(1 + (i // 15) % 3))
        bot.sleep(0.15)
    bot.dump("battle_timeout")
    return False

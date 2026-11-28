"""
Usage (admin terminal, game running in windowed 1600x900, in the open world):
  python -m ap.gui                 open the GUI
  python -m ap run                 run all enabled tasks (settings.json)
  python -m ap run char kibo       run only some tasks (stamina, char, kibo, craft, claim)
  python -m ap run char --force    run even if the mission is already done (testing)
  python -m ap missions            read the daily mission list and print each mission's state
  python -m ap check               connection test + list which templates are visible (no input)
"""
import logging
import os
import sys
import time

from . import paths, runner, settings, tasks


def main():
    os.chdir(settings.ROOT)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(paths.LOG, encoding="utf-8")])
    s = settings.load()
    args = sys.argv[1:] or ["run"]

    if args[0] == "check":
        checks, frame = runner.test_connection()
        for name, ok, detail in checks:
            print(f"[{'OK ' if ok else 'BAD'}] {name:15s} {detail}")
        if frame is not None:
            from .vision import Templates
            t = Templates()
            print("\nvisible templates:", ", ".join(n for n in sorted(t.img) if t.find(frame, n)) or "none")
        return

    if args[0] == "missions":
        print(runner.read_missions())
        return

    if args[0] == "run":
        names = [a for a in args[1:] if not a.startswith("--")]
        todo = names or [t for t in s["order"] if s["tasks"].get(t)]
        print(f"Running {todo} in {s['start_delay']} s - hands off. Stop: {s['stop_hotkey']} or Ctrl+C.")
        time.sleep(s["start_delay"])
        results, final = runner.run(todo, s, force="--force" in args)
        left = [k for k, v in final.items() if v not in ("claimed", "claimable")]
        print("\nAll tracked missions done." if final and not left else f"\nResults: {results}")
        return

    print(__doc__)


if __name__ == "__main__":
    main()

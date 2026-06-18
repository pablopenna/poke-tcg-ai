"""Dump the engine's authoritative card and attack databases to JSON.

The `cabt` native engine exposes its full card/attack data via the `AllCard` and
`AllAttack` C functions (not bound by the shipped `cg` wrapper). This script binds
them and writes the data to JSON at the repo root. Re-run it to regenerate the data
if the engine version changes.

    uv run python dump_card_data.py

Outputs (repo root):
    card_data.json    list of cards   (cardId, name, hp, retreatCost, types,
                                        attacks=[attackId...], skills, ...)
    attack_data.json  list of attacks (attackId, name, text, damage, energies)
"""

import ctypes
import json
import logging
import os

logging.disable(logging.INFO)

from kaggle_environments.envs.cabt.cg.sim import lib  # loads lib, runs GameInitialize()

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def _fetch(fn_name):
    fn = getattr(lib, fn_name)
    fn.restype = ctypes.c_char_p
    fn.argtypes = []
    return json.loads(fn().decode("utf-8"))


def main():
    cards = _fetch("AllCard")
    attacks = _fetch("AllAttack")

    card_path = os.path.join(_ROOT, "card_data.json")
    attack_path = os.path.join(_ROOT, "attack_data.json")
    with open(card_path, "w", encoding="utf-8") as f:
        json.dump(cards, f, ensure_ascii=False, indent=1)
    with open(attack_path, "w", encoding="utf-8") as f:
        json.dump(attacks, f, ensure_ascii=False, indent=1)

    print(f"Wrote {len(cards)} cards   -> {os.path.relpath(card_path, _ROOT)}")
    print(f"Wrote {len(attacks)} attacks -> {os.path.relpath(attack_path, _ROOT)}")


if __name__ == "__main__":
    main()

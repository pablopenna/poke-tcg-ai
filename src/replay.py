"""Text-based replay viewer for cabt matches.

The official HTML visualizer assets are not bundled in this build of
kaggle-environments, so `env.render(mode="html")` produces a blank page. This
module instead renders the *uncensored* per-frame data the engine attaches to
`env.steps[0][0]["visualize"]` as readable text — useful for understanding games
and debugging agents.

Usage:
    uv run python replay.py            # run a random self-play match and print it
    uv run python replay.py > game.txt # ...or save it

    # Inspection flags:
    uv run python replay.py --raw            # also dump the raw select/option dict
    uv run python replay.py --frames 0-20    # only print frames 0..20 (inclusive)
    uv run python replay.py --turns 1-3      # only print game turns 1..3 (inclusive)
    uv run python replay.py --seed 42        # best-effort reproducibility (see --seed help)

    # Save / load a specific game (bare names live in the games/ folder):
    uv run python replay.py --save game.json # generate and save to games/game.json
    uv run python replay.py --load game.json # replay games/game.json
    uv run python replay.py --load game.json --raw --frames 0-20
"""

import argparse
import json
import logging
import os
import random

# kaggle_environments logs a long env banner at import; silence it.
logging.disable(logging.INFO)

from kaggle_environments import make

from agents.random import agent as random_agent

_CARD_JSON = os.path.join(os.path.dirname(__file__), "..", "card_data.json")

# AreaType enum (see https://matsuoinstitute.github.io/cabt/ api reference).
AREA = {
    1: "deck", 2: "hand", 3: "discard", 4: "active", 5: "bench", 6: "prize",
    7: "stadium", 8: "energy", 9: "tool", 10: "pre-evo", 11: "player", 12: "looking",
}


def load_card_names(path=_CARD_JSON):
    """Map card ID -> card name from card_data.json (dumped from the engine)."""
    with open(path, encoding="utf-8") as f:
        return {c["cardId"]: c["name"] for c in json.load(f)}


CARDS = load_card_names()


def cname(cid):
    return CARDS.get(cid, f"#{cid}")


def _area(code):
    if code is None:
        return None
    return AREA.get(code, f"area{code}")


def _fmt_pokemon(pkmn):
    """One-line summary of a Pokémon in play."""
    if not pkmn:
        return "<empty>"
    name = cname(pkmn.get("id"))
    hp, mx = pkmn.get("hp"), pkmn.get("maxHp")
    energy = len(pkmn.get("energies") or [])
    parts = [name, f"({hp}/{mx})"]
    if energy:
        parts.append(f"E:{energy}")
    if pkmn.get("tools"):
        parts.append(f"tools:{len(pkmn['tools'])}")
    return " ".join(parts)


def _fmt_player(idx, pl):
    active = pl.get("active") or []
    active_str = _fmt_pokemon(active[0]) if active else "<empty>"
    bench = [b for b in (pl.get("bench") or []) if b]
    bench_str = ", ".join(_fmt_pokemon(b) for b in bench) if bench else "<empty>"
    hand_n = pl.get("handCount", len(pl.get("hand") or []))
    lines = [
        f"  P{idx}  Active: {active_str}",
        f"      Bench:  {bench_str}",
        f"      Hand:{hand_n}  Deck:{pl.get('deckCount')}  "
        f"Prize:{len(pl.get('prize') or [])}  Discard:{len(pl.get('discard') or [])}",
    ]
    status = [s for s in ("poisoned", "burned", "asleep", "paralyzed", "confused") if pl.get(s)]
    if status:
        lines.append(f"      Status: {', '.join(status)}")
    return "\n".join(lines)


def _fmt_log(log):
    """Render one event log line, or None to skip noise."""
    t = log.get("type")
    p = log.get("playerIndex")
    name = cname(log["cardId"]) if "cardId" in log else None
    if t == "TurnStart":
        return f"== Turn start: P{p} =="
    if t == "TurnEnd":
        return f"-- Turn end: P{p}"
    if t == "Draw":
        return f"P{p} drew {name}" if name else f"P{p} drew a card"
    if t == "Play":
        return f"P{p} played {name}"
    if t == "Attach":
        dest = _area(log.get("toArea"))
        return f"P{p} attached {name} -> {dest}" if dest else f"P{p} attached {name}"
    if t == "Evolve":
        return f"P{p} evolved into {name}"
    if t == "MoveCard":
        src, dst = _area(log.get("fromArea")), _area(log.get("toArea"))
        if src and dst:
            return f"P{p} moved {name} {src}->{dst}"
        return f"P{p} moved {name}" + (f" -> {dst}" if dst else "") + (f" (from {src})" if src else "")
    if t == "Switch":
        return f"P{p} switched Pokemon"
    if t == "Attack":
        return f"P{p} {name or 'Pokemon'} attacks!"
    if t == "HpChange":
        return f"   HP change: {name or ''} -> {log.get('hp', '?')}"
    if t == "Coin":
        return f"P{p} coin flip: {log.get('result', log.get('coin', '?'))}"
    if t == "Result":
        return f"** RESULT: {log} **"
    # Skip high-frequency / low-signal events.
    if t in ("DrawReverse", "MoveCardReverse", "Shuffle", "HasBasicPokemon"):
        return None
    return f"({t}) {log}"


def _fmt_choice(frame):
    """Describe the decision made at this frame."""
    select = frame.get("select") or {}
    selected = frame.get("selected") or []
    options = select.get("option") or []
    ctx = select.get("type") or select.get("context") or "?"
    chosen = []
    for i in selected:
        if 0 <= i < len(options):
            chosen.append(options[i])
    chosen_str = "; ".join(str(c) for c in chosen) if chosen else str(selected)
    return f"Decision [{ctx}] chose {selected} of {len(options)} -> {chosen_str}"


def _in_range(value, rng):
    """True if value falls within the inclusive (lo, hi) range, or rng is None."""
    if rng is None:
        return True
    if value is None:
        return False
    lo, hi = rng
    return lo <= value <= hi


def format_replay(env, raw=False, frame_range=None, turn_range=None):
    """Return a text replay of a finished cabt match.

    raw:         also dump the raw select/option dict for each printed frame.
    frame_range: (lo, hi) inclusive frame-index filter, or None for all frames.
    turn_range:  (lo, hi) inclusive game-turn filter, or None for all turns.
    """
    try:
        frames = env.steps[0][0]["visualize"]
    except (KeyError, IndexError, TypeError):
        return "No visualize data found (was the match run to completion?)."

    out = []
    for n, frame in enumerate(frames):
        cur = frame.get("current") or {}
        turn = cur.get("turn")
        if not _in_range(n, frame_range) or not _in_range(turn, turn_range):
            continue
        acting = cur.get("yourIndex")
        out.append("=" * 72)
        out.append(f"Frame {n} | Turn {turn} | P{acting} to act")

        events = [_fmt_log(lg) for lg in (frame.get("logs") or [])]
        events = [e for e in events if e]
        if events:
            out.append("Events:")
            out.extend(f"  {e}" for e in events)

        players = cur.get("players") or []
        if players:
            out.append("Board:")
            for i, pl in enumerate(players):
                out.append(_fmt_player(i, pl))

        out.append(_fmt_choice(frame))
        if raw:
            out.append("Raw select:")
            out.append(json.dumps(frame.get("select"), indent=2, default=str))

    # Final outcome.
    final = env.steps[-1]
    out.append("=" * 72)
    out.append(f"FINAL rewards: {[s.reward for s in final]}  "
               f"(1=win, -1=loss, 0=draw)")
    return "\n".join(out)


def _parse_range(text):
    """Parse "A-B" (or a single "A") into an inclusive (lo, hi) int tuple."""
    if text is None:
        return None
    parts = text.split("-", 1)
    lo = int(parts[0])
    hi = int(parts[1]) if len(parts) > 1 and parts[1] != "" else lo
    return (lo, hi)


# Saved game dumps live in a dedicated folder at the repo root (resolved
# relative to this file, like the other data paths).
_GAMES_DIR = os.path.join(os.path.dirname(__file__), "..", "games")


def _game_path(path):
    """Resolve a save/load path into the dedicated games folder.

    A bare name (no directory part) lands in `games/`; a path that already
    includes a directory — relative or absolute — is used as given.
    """
    if os.path.dirname(path):
        return path
    return os.path.normpath(os.path.join(_GAMES_DIR, path))


def save_game(env, path):
    """Dump a finished match to JSON (env.toJSON(): steps + configuration).

    We dump env.toJSON() rather than the env object itself — the latter holds
    non-serializable callables (interpreter, renderer). The dump carries the
    full per-frame `visualize` data, so load_game can faithfully reproduce it.
    """
    path = _game_path(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(env.toJSON(), f)
    return path


def load_game(path):
    """Reconstruct an Environment from a JSON dump written by save_game."""
    with open(_game_path(path), encoding="utf-8") as f:
        data = json.load(f)
    return make("cabt", steps=data["steps"], configuration=data.get("configuration"))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw", "--dump-select", dest="raw", action="store_true",
                        help="also dump the raw select/option dict for each printed frame")
    parser.add_argument("--frames", metavar="A-B",
                        help="only print frames in this inclusive index range")
    parser.add_argument("--turns", metavar="A-B",
                        help="only print frames whose game turn is in this inclusive range")
    parser.add_argument("--seed", type=int,
                        help="seed Python's RNG for best-effort reproducibility. "
                             "Pins the (random) agent's choices, but the engine's "
                             "internal RNG (shuffle, coin flips, draws) lives in the "
                             "native binary and may still vary, so replays are NOT "
                             "guaranteed identical. Ignored with --load.")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--save", metavar="PATH",
                     help="generate a new game and save it to PATH (JSON)")
    src.add_argument("--load", metavar="PATH",
                     help="replay a previously saved game from PATH instead of "
                          "generating a new one")
    args = parser.parse_args()

    if args.load:
        if args.seed is not None:
            print("note: --seed is ignored when loading a saved game.")
        env = load_game(args.load)
    else:
        if args.seed is not None:
            random.seed(args.seed)
        env = make("cabt")
        env.run([random_agent, random_agent])
        if args.save:
            print(f"saved game to {save_game(env, args.save)}")

    print(format_replay(env, raw=args.raw,
                        frame_range=_parse_range(args.frames),
                        turn_range=_parse_range(args.turns)))


if __name__ == "__main__":
    main()

"""Text-based replay viewer for cabt matches.

The official HTML visualizer assets are not bundled in this build of
kaggle-environments, so `env.render(mode="html")` produces a blank page. This
module instead renders the *uncensored* per-frame data the engine attaches to
`env.steps[0][0]["visualize"]` as readable text — useful for understanding games
and debugging agents.

Usage:
    uv run python replay.py            # run a random self-play match and print it
    uv run python replay.py > game.txt # ...or save it
"""

import json
import logging
import os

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


def format_replay(env):
    """Return a full text replay of a finished cabt match."""
    try:
        frames = env.steps[0][0]["visualize"]
    except (KeyError, IndexError, TypeError):
        return "No visualize data found (was the match run to completion?)."

    out = []
    for n, frame in enumerate(frames):
        cur = frame.get("current") or {}
        acting = cur.get("yourIndex")
        turn = cur.get("turn")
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

    # Final outcome.
    final = env.steps[-1]
    out.append("=" * 72)
    out.append(f"FINAL rewards: {[s.reward for s in final]}  "
               f"(1=win, -1=loss, 0=draw)")
    return "\n".join(out)


def main():
    env = make("cabt")
    env.run([random_agent, random_agent])
    print(format_replay(env))


if __name__ == "__main__":
    main()

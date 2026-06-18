# poke-tcg-ai

An AI agent for the [Pokémon TCG AI Battle](https://www.kaggle.com/competitions/pokemon-tcg-ai-battle)
Kaggle competition. The game engine is the `cabt` ("Card Battle") environment that
ships inside [`kaggle-environments`](https://github.com/Kaggle/kaggle-environments);
this repo implements the **agent** that plays it and the tooling to run and inspect
matches.

This is primarily a **learning project** — the goal is to understand AI techniques
(heuristics → tree search → reinforcement learning → deep RL), not just to win. See
[PLAN.md](PLAN.md) for the roadmap and [CLAUDE.md](CLAUDE.md) for architecture notes.

## Setup

Requires [`uv`](https://docs.astral.sh/uv/) (Python 3.12).

```bash
uv sync
```

## Usage

```bash
# Run a self-play match (writes src/result.html — note: the bundled HTML viewer is
# blank; use the options below to actually see a game)
uv run python src/main.py

# Text replay: a readable, turn-by-turn dump of a match
uv run python src/replay.py
uv run python src/replay.py > game.txt      # ...or save it

# Graphical replay: build the visualizer once, then render a match to HTML
cd src/visualizer && pnpm install && pnpm build   # needs Node + pnpm
uv run python src/visualizer/render_html.py        # -> src/visualizer/result.html
```

## Layout

```
src/
  agents/            agents, one module per agent (random.py is the baseline)
  main.py            match harness (agent vs agent -> result.html)
  replay.py          text-based replay viewer
  dump_card_data.py  regenerates card_data.json / attack_data.json from the engine
  visualizer/        standalone Vite build of the official graphical viewer + glue
decks/               decks as lists of 60 card IDs (one per line)
card_data.json       engine card database (1267 cards)
attack_data.json     engine attack database (1556 attacks)
```

### Card data

`card_data.json` and `attack_data.json` are dumped from the engine's authoritative
card/attack tables. Regenerate them with:

```bash
uv run python src/dump_card_data.py
```

## Why the bundled HTML viewer is blank

`env.render(mode="html")` ships no visualizer assets in the PyPI wheel, so it
renders blank. Use `src/replay.py` (text) or the `src/visualizer/` project
(graphical) instead — see [src/visualizer/README.md](src/visualizer/README.md).

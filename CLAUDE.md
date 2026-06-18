# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Check PLAN.md for the current state.

## Overview

An AI agent for the [Pokémon TCG AI Battle](https://www.kaggle.com/competitions/pokemon-tcg-ai-battle)
Kaggle competition — a Pokémon-style trading card game battle simulator. The game
engine is the `cabt` ("Card Battle") environment shipped inside the
`kaggle-environments` package — this repo does not implement game rules, it only
implements the agent that plays the game and the harness that runs matches.

**Primary goal is learning about AI, not winning the competition.** Favor
approaches that are instructive and clear over ones that are merely competitive;
explaining the reasoning behind an AI technique matters as much as its performance.

## Commands

This project uses `uv` (Python 3.12).

```bash
uv sync                            # install dependencies from uv.lock
uv run python src/main.py          # run a self-play match -> writes src/result.html
uv run python src/replay.py        # run a match and print a readable text replay
uv run python src/replay.py > g.txt  # ...or save the replay to a file
```

All scripts resolve their data/output paths relative to their own file location, so
they can be run from the repo root (e.g. `uv run python src/main.py`). They import
the `agents` package, which only resolves with `src/` on the path — running a script
by its path (`python src/main.py`) puts `src/` on `sys.path` automatically, so this
works from anywhere.

There is no test suite, linter, or build step configured yet.

## Architecture

- `src/agents/` — the agents package, one module per agent. `random.py` exposes
  `agent(obs_dict) -> list[int]` (the random baseline); add new agents as sibling
  modules. This is the main place to develop. An agent is a single function that
  returns a list of option indices to select.
- `src/main.py` — match harness. Builds the `cabt` environment via
  `kaggle_environments.make("cabt", ...)`, runs two agents against each other with
  `env.run([agent, agent])`, and writes the replay to `result.html` via
  `env.render(mode="html")`.
- `src/replay.py` — text-based replay viewer. The official HTML visualizer assets
  are NOT bundled in this package build, so `env.render(mode="html")` produces a
  blank page; this renders the uncensored per-frame data from
  `env.steps[0][0]["visualize"]` (board state + decoded event logs) as text
  instead. It's the primary tool for inspecting games and debugging agents.
- `src/visualizer/` — optional graphical (HTML) replay viewer (the official Vite
  visualizer), packaged as a **standalone Vite project** (it pulls
  `@kaggle-environments/core` from npm, so no monorepo checkout is needed). Build
  once with `cd src/visualizer && pnpm install && pnpm build` (-> `dist/index.html`,
  needs Node + pnpm). Then `uv run python src/visualizer/render_html.py` runs a
  match and writes `src/visualizer/result.html`, which embeds the bundle in an
  iframe and feeds it the replay via `postMessage` (the local equivalent of how
  Kaggle hosts it). `dist/` and `result.html` are gitignored. See its README.md.
- `decks/*.csv` — decks as plain lists of 60 card IDs, one integer per line.
- `card_data.json` / `attack_data.json` — the engine's authoritative card and
  attack databases (1267 cards, 1556 attacks), dumped from the native engine's
  `AllCard`/`AllAttack` functions. Cards carry `cardId`, `name`, `hp`,
  `retreatCost`, type/stage fields, `skills`, and `attacks` (a list of attack IDs
  that index into `attack_data.json`). Regenerate with `src/dump_card_data.py`.
  Use these for card-aware agent logic; they are data, not code. (An earlier
  hand-collected `EN_card_data.csv` was removed in favor of this engine-sourced
  data — it matched the engine on IDs/names/HP/retreat but conflated attacks,
  abilities, and effects into single rows.)
- `src/dump_card_data.py` — regenerates the two JSON files above from the engine.

### Agent observation/action protocol

The `cabt` interpreter (in
`.venv/lib/python3.12/site-packages/kaggle_environments/envs/cabt/cabt.py`) drives
the agent in two distinct modes — the agent function must handle both:

1. **Deck submission** (`obs["select"] is None`): return the full 60-card deck as a
   `list[int]` of card IDs. The interpreter rejects any deck whose length != 60.
2. **In-game decision** (`obs["select"]` is a dict): return
   `obs["select"]["maxCount"]` indices chosen from
   `range(len(obs["select"]["option"]))`. The observation also carries `current`
   (game state, including `yourIndex` and `result`), `logs`, and
   `search_begin_input`.

Reward is `1` win / `-1` loss / `0` draw. Returning an invalid action sets the
player's status to `INVALID` and forfeits the match.

`src/agents/random.py` loads its deck from `decks/test01.csv` at import and returns
it on the deck-submission call; `src/main.py` passes no deck configuration (the
engine ignores any `decks` config key — the deck only reaches it via the agent's
action).

The authoritative reference for the protocol and game flow is the `cabt`
environment source under
`.venv/.../kaggle_environments/envs/cabt/` (`cabt.py`, `cabt.json`, and the `cg/`
package containing the simulator). The native engine is a closed binary
(`cg/libcg.so` / `cg.dll`) wrapped by ctypes in `cg/sim.py` and `cg/game.py`. The
binary additionally exports a **search API** (`SearchBegin`, `SearchStep`,
`SearchEnd`, `SearchRelease`) for forking/simulating state — usable for MCTS — but
the shipped wrapper does **not** bind these; they must be wired up manually. API
docs: https://matsuoinstitute.github.io/cabt/

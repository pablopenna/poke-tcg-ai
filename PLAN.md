# Development Plan

A roadmap for building an AI agent for the
[Pokémon TCG AI Battle](https://www.kaggle.com/competitions/pokemon-tcg-ai-battle)
Kaggle competition (the `cabt` "Card Battle" environment in `kaggle-environments`).

## Goal & philosophy

**The primary goal is learning about AI, not winning.** We climb a ladder of
techniques where each phase:

- produces a **working agent** (or tool) that can be played and inspected,
- teaches **one core AI concept**, and
- becomes a **building block** for the next phase.

Neural networks appear only near the top — and only after we've felt the limits of
the simpler approaches, so that when a network shows up we understand exactly what
it replaces. We can stop at any rung; reaching Phase 2 already yields a strong agent
and a solid education. Generative AI / LLMs are intentionally *not* the focus.

## What we know about the game (shapes the plan)

- It is a **two-player, turn-based, imperfect-information, stochastic** card game
  (hidden opponent hand, hidden deck order, face-down prizes; random draws). This
  is the poker/Hearthstone family of problems, not the chess family.
- The rules live in a **closed native binary** (`cg/libcg.so` / `cg.dll`); we
  cannot read or change them, only call the API.
- The engine ships a **search API** (`SearchBegin`/`SearchStep`/`SearchEnd`/
  `SearchRelease`) that forks state from an observation — i.e. it is built for
  MCTS-style rollouts. The shipped Python wrapper does **not** bind these, so we
  must wire them up via ctypes ourselves.
- Because `search_begin` takes the (imperfect-information) observation, the engine
  must fill in hidden state somehow. How it does this decides whether plain **MCTS**
  is sound or whether we need **ISMCTS** (determinization per rollout). This is an
  open question to resolve empirically in Phase 2.

See `CLAUDE.md` for the concrete API/protocol details and file layout.

## Status

- [x] **Phase 0 — Match runs end to end.** Fixed `agent.py` (handle the
      deck-submission call) and `main.py` (deck arrives via the agent's action, not
      config). A full random self-play game completes with a winner.
- [x] **Tooling — Text replay viewer (`src/replay.py`).** The official HTML
      visualizer is not bundled, so we render the engine's uncensored per-frame data
      as readable text. Primary debugging tool for every later phase.
- [x] **Tooling — Engine-sourced card data.** `src/dump_card_data.py` dumps
      `card_data.json` (1267 cards) and `attack_data.json` (1556 attacks) from the
      engine's `AllCard`/`AllAttack` functions. Replaces the hand-collected CSV.

## Phases

### Phase 1 — Heuristic agent *(rules, no learning)*
Replace random choices with hand-written rules using the card data ("attack if
lethal, attach energy to the active, don't bench-sit"). Forces a real reading of
the observation and gives us a **baseline opponent** to measure everything against.
- **Learn:** the decision structure of the game; turning state into features.
- **Deliverable:** an agent that reliably beats random; verified via `replay.py`.

### Phase 2 — Search: MCTS / ISMCTS *(planning, still no neural net)*
The conceptual heart of classical game AI; gets strong with zero training.
- **2a.** Bind the search API via ctypes; probe how hidden information behaves
  across clones → decide **MCTS vs ISMCTS**.
- **2b.** Implement the chosen search (UCB selection, rollouts, backup).
- **Learn:** planning under uncertainty, exploration/exploitation, determinization.
- **Deliverable:** a search agent that beats the heuristic.

### Phase 3 — Reinforcement learning *(the learning loop)*
An agent that **improves from playing** via self-play, optimizing toward the
win/loss reward. Motivated by the limits of search (slow per move, no memory across
games).
- **Learn:** the RL loop (state→action→reward→update), policy vs value, credit
  assignment.
- **Deliverable:** a self-play-trained agent competitive with the search agent.

### Phase 4 — Deep RL → AlphaZero-style *(the neural networks)*
A neural net learns a policy/value function; optionally combined with the Phase-2
MCTS (MCTS guided by a network, trained by self-play = AlphaZero). Every prior phase
is a component here.
- **Learn:** function approximation, the self-play training loop, why deep RL is
  finicky.
- **Deliverable:** the strongest agent, and a grasp of the modern stack.

## Working notes

- **Decision gates:** at the end of each phase, review results and decide whether to
  polish or move up. Do not pre-commit to Phase 4.
- **Trust the installed engine** (`cabt.py`/`cabt.json`, `card_data.json`) over the
  docs website when they conflict — the website's run/agent boilerplate is stale.
- Optional but valuable: a short written note each phase on *why* the technique
  works — that's where the learning compounds.

## Possible side quests (optional, not on the critical path)
- Obtain/drop in the official HTML visualizer assets for a pretty board UI.
- Deck building (the deck is currently fixed; card choice is its own AI problem).

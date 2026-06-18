# cabt visualizer

A standalone build of the official `cabt` (Pokémon TCG) replay visualizer, plus a
small Python bridge to render local matches with it.

The visualizer source ships inside the `kaggle-environments` monorepo but is **not**
included in the PyPI wheel (so `env.render(mode="html")` produces a blank page). The
source files here (`index.html`, `src/main.ts`, `src/cabt_renderer.ts`) are copied
from that repo; its `@kaggle-environments/core` dependency is pulled from npm, so
this builds as an ordinary Vite project — no monorepo checkout needed.

## Build (once)

Requires Node + pnpm (`npm install -g pnpm`).

```bash
cd src/visualizer
pnpm install
pnpm build        # -> dist/index.html  (a single self-contained file)
```

## Render a match

```bash
uv run python src/visualizer/render_html.py   # -> src/visualizer/result.html
```

Open `result.html` in a browser. It embeds the built `dist/index.html` in an iframe
and feeds it the replay via `postMessage` (the local equivalent of how Kaggle hosts
the visualizer).

`dist/`, `node_modules/`, and `result.html` are gitignored; commit the source and
`pnpm-lock.yaml`.

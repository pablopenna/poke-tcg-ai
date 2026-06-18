"""Render a cabt match using the official Vite-based visualizer.

The modern cabt visualizer is a self-contained single-file HTML app that runs in an
iframe and receives replay data via `postMessage` (it posts `{ready:true}` to its
parent, then listens for `{environment, agents}`). This script runs a match and
emits a `result.html` that embeds the visualizer and feeds it the data — the local
equivalent of how Kaggle's platform hosts it.

Prerequisite: the built visualizer at `src/visualizer/dist/index.html`. This folder
is a standalone Vite project — build it once with:

    cd src/visualizer && pnpm install && pnpm build

Then:

    uv run python src/visualizer/render_html.py   # -> writes src/visualizer/result.html
"""

import html
import json
import logging
import os
import sys

logging.disable(logging.INFO)

_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.dirname(_HERE)
sys.path.insert(0, _SRC)  # so `import agent` resolves from src/

from kaggle_environments import make

from agents.random import agent as random_agent

_VIS = os.path.join(_HERE, "dist", "index.html")
_OUT = os.path.join(_HERE, "result.html")


def build_page(visualizer_html, environment, agents):
    """Wrap the self-contained visualizer in a parent page that feeds it data."""
    srcdoc = html.escape(visualizer_html, quote=True)
    payload = json.dumps({"environment": environment, "agents": agents})
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>html,body{{margin:0;height:100%}}#frame{{border:0;width:100vw;height:100vh}}</style>
</head>
<body>
<iframe id="frame" srcdoc="{srcdoc}"></iframe>
<script>
  const DATA = {payload};
  const frame = document.getElementById('frame');
  // The visualizer posts {{ready:true}} once loaded; reply with the replay data.
  window.addEventListener('message', function (e) {{
    if (e.data && e.data.ready) {{
      frame.contentWindow.postMessage(DATA, '*');
    }}
  }});
</script>
</body>
</html>
"""


def main():
    if not os.path.exists(_VIS):
        print(
            "Visualizer not built yet. Expected:\n"
            f"  {_VIS}\n\n"
            "Build it (requires Node + pnpm) with:\n"
            "  cd src/visualizer && pnpm install && pnpm build"
        )
        return

    env = make("cabt")
    env.run([random_agent, random_agent])

    environment = env.toJSON()
    n_players = len(env.steps[0]) if env.steps else 2
    agents = [{"index": i, "name": f"Player {i + 1}"} for i in range(n_players)]

    with open(_VIS, encoding="utf-8") as f:
        visualizer_html = f.read()

    with open(_OUT, "w", encoding="utf-8") as f:
        f.write(build_page(visualizer_html, environment, agents))
    print(f"Wrote {_OUT} — open it in a browser.")


if __name__ == "__main__":
    main()

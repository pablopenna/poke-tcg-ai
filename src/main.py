import os

from kaggle_environments import make

from agents.random import agent as random_agent


def main():
    # Each agent submits its own 60-card deck via its first action (see agent.py),
    # so no deck configuration is passed here.
    env = make("cabt")
    env.run([random_agent, random_agent])

    out_path = os.path.join(os.path.dirname(__file__), "result.html")
    with open(out_path, "w") as f:
        f.write(env.render(mode="html"))

    print("Simulation finished.")


if __name__ == "__main__":
    main()

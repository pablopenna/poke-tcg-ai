import os
import random

# Load this agent's deck once: a list of 60 card IDs.
# Path is resolved relative to this file so it works from any working directory.
_DECK_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "decks", "test01.csv")
with open(_DECK_PATH) as f:
    DECK = [int(line) for line in f if line.strip()]


# Example agent that selects cards at random.
def agent(obs_dict: dict) -> list[int]:
    # First call of a match: the engine asks for the 60-card deck.
    if obs_dict["select"] is None:
        return DECK
    # Otherwise: pick maxCount options from the available choices.
    return random.sample(
        list(range(len(obs_dict["select"]["option"]))), obs_dict["select"]["maxCount"]
    )

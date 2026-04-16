"""JSON save/load."""
import json
import os

SAVE_FILE = os.path.join(os.path.dirname(__file__), "savegame.json")


def save_game(player, floor, px, py, defeated):
    data = {
        "player":   player.to_dict(),
        "floor":    floor,
        "x":        px,
        "y":        py,
        "defeated": defeated,   # list of lists of bools
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_game():
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE) as f:
            return json.load(f)
    except Exception:
        return None


def has_save():
    return os.path.exists(SAVE_FILE)


def delete_save():
    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)

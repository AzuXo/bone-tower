# The Bone Tower

A top-down turn-based RPG inspired by classic fantasy games. Explore a multi-floor dungeon tower, fight enemies, level up, and defeat the Ancient Dragon at the top.

## Features

- Top-down overworld with tile-based movement (arrow keys / WASD)
- Turn-based combat with pixel-art enemy sprites
- 3 floors with unique enemies, bosses, shops, chests, and rest shrines
- Random grass encounters + fixed enemy spawns
- Player leveling, inventory, weapons & armor
- New Game / Continue with auto-save
- Start menu with name entry

## Requirements

- Python 3.10+
- pygame 2.x

```
pip install pygame
```

## Run

```
python main.py
```

## Controls

| Key | Action |
|-----|--------|
| Arrow keys / WASD | Move |
| Walk into enemy | Start combat |
| Walk onto gold tile `▼` | Next floor |
| Walk onto `C` | Open chest |
| Walk onto `$` | Open shop |
| Walk onto `+` | Rest (full heal) |
| `I` | Inventory |
| `A` / `P` / `R` | Attack / Potion / Run (in combat) |
| `Esc` | Save & quit |

## Project Structure

```
main.py          # Game loop + state machine
menu.py          # Start screen
world.py         # Overworld renderer + movement
combat_screen.py # Turn-based combat overlay
hud.py           # Bottom HUD strip
maps.py          # Tile map definitions (3 floors)
sprites.py       # Pixel-art enemy sprites
data.py          # All game content (enemies, items, floors)
player.py        # Player class
entities.py      # Enemy class
save.py          # Save/load (savegame.json)
```

## Adding Content

All game content lives in `data.py` and `maps.py`:

- **New enemy** → add to `ENEMIES` in `data.py`, place in `FLOOR_ENEMIES`
- **New item** → add to `ITEMS` in `data.py`
- **New floor** → add a map string to `maps.py` and a spawn list to `FLOOR_ENEMIES`
- **New sprite** → add a 12×12 grid to `SPRITES` in `sprites.py`

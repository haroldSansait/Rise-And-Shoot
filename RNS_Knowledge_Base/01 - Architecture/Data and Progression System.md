---
tags: [architecture, progression, level-data, lock-rule]
updated: 2026-11-28
---

# Data and Progression System

## 1. Level Lock Rule (Rubric Core — 10% Progress Weight)
Matches the exact lock pattern specified in the course guidelines:
- Level 1 starts unlocked.
- Finishing Level `n` (`1..4`) unlocks Level `n + 1`.
- Finishing Level 5 unlocks the **Jaredian General** Boss Fight (`boss_unlocked = True`).
- Progress persists in memory for the entire session so returning to `Main Menu` or `Level Select` retains all unlocks.

```python
unlocked = [True, False, False, False, False]
boss_unlocked = False

def finish_level(n: int) -> None:
    """Unlock the next level after clearing level n (1 to 5)."""
    global boss_unlocked
    if n < 5:
        unlocked[n] = True       # Index n corresponds to level n + 1
    else:
        boss_unlocked = True     # Boss unlocks only after Level 5

def can_select(n: int) -> bool:
    """Return True if level n (1 to 5) is unlocked."""
    return unlocked[n - 1]
```

*(Note: encapsulate these inside a `ProgressionState` class owned by `main.py` rather than scattered module globals to keep code clean and testable.)*

---

## 2. Data-Driven `LEVEL_CONFIGS` (`settings.py`)
To guarantee **zero copy-pasted level classes**, `level.py` builds every chamber purely from a structured config dictionary in `settings.py`:

```python
LEVEL_CONFIGS = {
    1: {
        "name": "Outpost Entry",
        "subtitle": "Clear the Jaredian Scouts",
        "mechanic_hint": "Move (WASD/Arrows) + Shoot (Space)",
        "tile_theme": "outpost",
        "map_grid": [
            "####################",
            "#..................#",
            "#..P...............#",
            "#..................#",
            "#...........S......#",
            "#......S...........#",
            "#..............S...#",
            "#..................#",
            "#..........E.......#",
            "####################",
        ],
        "waves": [
            [{"type": "scout", "count": 4}],
        ],
        "trap_cycle": None,
    },
    # Levels 2, 3, 4, 5 follow the exact same schema
}
```

### Tile Map Legend (ASCII Grid)
| Char | Meaning | Collision / Behavior |
| :---: | :--- | :--- |
| `#` | Perimeter Wall | Solid — blocks player, enemies, and all bullets |
| `.` | Walkable Floor | Non-solid — tiled with theme floor variant |
| `C` | Crate / Pillar (Cover) | Solid — blocks movement and absorbs bullets (introduced Level 2) |
| `^` | Timed Floor Spike / Laser | Walkable — cycles Safe -> Telegraph -> Active on `dt` timer (introduced Level 4) |
| `P` | Player Spawn | Starting `midbottom` anchor for Hero |
| `E` | Exit Portal | Dormant until all waves == 0 enemies; glows & opens on room clear |
| `S` | Enemy Spawn Point | Valid spawn markers for enemy waves |

### Coordinate Math
- **Window Resolution:** `960 x 640` px (or `960 x 576` with `64px` top HUD bar).
- **Grid Dimensions:** `20 columns x 12 rows` at `48 x 48` display pixels per tile (native `16 x 16` pixel art scaled `3x` via integer `pygame.transform.scale`).
- **HUD Band:** Top `64 px` reserved for Hearts, Level title, Wave counter, or Boss Health Bar so playfield tiles never overlap HUD text.

Related: [[Five-Level Campaign]] · [[Script Architecture]] · [[Sprite Sheet Packing and Slicing Standards]]

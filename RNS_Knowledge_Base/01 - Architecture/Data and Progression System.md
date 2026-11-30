---
tags: [architecture, progression, level-data, lock-rule]
updated: 2026-11-30
---

# Data and Progression System

## 1. Level Lock Rule (Rubric Core — 10% Progress Weight)
Matches the exact lock pattern specified in the course guidelines:
- Level 1 starts unlocked.
- Finishing Level `n` (`1..4`) unlocks Level `n + 1`.
- Finishing Level 5 unlocks the **Jaredian General** Boss Fight (`boss_unlocked = True`).
- Progress persists in memory for the entire session so returning to `Main Menu` or `Level Select` retains all unlocks.
- Defeating the General and claiming the drop sets `has_jareds_mask = True` (displayed on the Lobby Trophy Pedestal and the Victory loot badge).

Implemented in `core/progression.py` as a `ProgressionState` class owned by `main.py` (no module globals):

```python
class ProgressionState:
    def __init__(self) -> None:
        self.unlocked = [True, False, False, False, False]
        self.cleared = [False, False, False, False, False]
        self.boss_unlocked = False
        self.has_jareds_mask = False

    def finish_level(self, n: int) -> None:
        if 1 <= n <= 5:
            self.cleared[n - 1] = True
            if n < 5:
                self.unlocked[n] = True      # Index n corresponds to level n + 1
            else:
                self.boss_unlocked = True    # Boss unlocks strictly after Level 5

    def can_select(self, n: int) -> bool: ...
    def is_cleared(self, n: int) -> bool: ...
    def highest_unlocked_level(self) -> int: ...
    def claim_jareds_mask(self) -> None: ...
```

### Per-Run Player State (not stored in `ProgressionState`)
- **HP** carries over between consecutive levels and into the boss fight (`start_level(n + 1, carry_hp=player.hp)`).
- **Silver Shield** always refills to full when a new level or the boss starts and never regenerates mid-level. See [[Game Loop and State Machine]].

---

## 2. Data-Driven `LEVEL_CONFIGS` (`core/settings.py`)
To guarantee **zero copy-pasted level classes**, `scenes/level.py` builds every chamber purely from a structured config dictionary in `core/settings.py`. Each entry has this schema (map rows abbreviated):

```python
LEVEL_CONFIGS = {
    1: {
        "name": "Outpost Entry",
        "subtitle": "Breach the Outer Sector",
        "mechanic_tag": "SCROLLING",
        "mechanic_hint": "Move: WASD | Fire: SPACE/LMB | Swap: Q/RMB | Ability: E/SHIFT | Shoot Red Barrels!",
        "tile_theme": "outpost",
        "enemy_damage_mult": 1.0,          # scales enemy projectile + contact/charge damage
        "map_grid": ["##########################", "#..P......B....M.........#", ...],   # 26x16
        "waves": [[{"type": "scout", "count": 6}], [{"type": "scout", "count": 7}]],
        "trap_cycle": None,
    },
    # Levels 2-5 follow the exact same schema
}
```

`Level` reads `enemy_damage_mult` once and passes it to every `Enemy(...)` it spawns (including telegraphed wave spawns); an enemy's damage is `round(base_damage * mult, 1)`.

### Level Table (from `LEVEL_CONFIGS`)

| Level | Name | Map (cols x rows) | Theme / Tag | Waves | Enemies | `enemy_damage_mult` | `trap_cycle` (safe / telegraph / active) |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | Outpost Entry | `26x16` | `outpost` / SCROLLING | 2 | **13** | `1.0` | None |
| 2 | Barricade Hall | `28x18` | `barricade` / DESTRUCTIBLES | 3 | **17** | `1.1` | None |
| 3 | Patrol Corridor | `30x18` | `corridor` / PATROLS | 3 | **22** | `1.2` | None |
| 4 | Hazard Vault | `32x20` | `vault` / TRAPS | 4 | **26** | `1.35` | `2.0s / 0.6s / 1.2s` |
| 5 | Command Gate | `34x20` | `command` / GAUNTLET | 4 | **32** | `1.5` | `2.2s / 0.6s / 1.1s` |
| Boss | Command Chamber | `24x16` (`BOSS_ARENA_GRID`) | — | 3 phases | General (+ minions) | — | — |

### Tile Map Legend (ASCII Grid)
| Char | Meaning | Collision / Behavior |
| :---: | :--- | :--- |
| `#` | Perimeter Wall | Solid — blocks player, enemies, and all bullets |
| `.` | Walkable Floor | Non-solid — tiled with theme floor variant |
| `C` | Pillar / Indestructible Cover | Solid — blocks movement and absorbs bullets |
| `M` | Animated Machinery | Solid industrial prop (`MachineryProp`) |
| `B` | Destructible Crate | Solid, `4 HP`; breaks into splinters, `22%` chance to drop a `+2 HP` medkit |
| `X` | Explosive Barrel | Solid, `2 HP`; detonates (`120 px`, `8` dmg) and chain-detonates neighbours |
| `^` | Timed Floor Spike | Walkable — cycles Safe -> Telegraph -> Active on `dt` timer |
| `P` | Player Spawn | Starting position for the vessel |
| `E` | Exit Portal | Dormant until all waves are cleared; activates on room clear |
| `S` | Enemy Spawn Point | Valid spawn markers for enemy waves |

### Coordinate Math
- **Logical Canvas:** `960 x 640` px, scaled to any window with 3:2 letterboxing.
- **Tile Size:** `48 x 48` display px (native `24 x 24` art, `PIXEL_SCALE = 2`, integer `pygame.transform.scale`).
- **Lobby Grid:** `20 columns x 12 rows` (`20 * 48 = 960`, `12 * 48 = 576`, plus the `64 px` HUD band) — the only single-screen layout left.
- **Levels & Boss Chamber:** larger than the screen; `core/camera.py` scrolls a clamped viewport (`960 x 576`) over the map and converts mouse positions with `Camera.screen_to_world()`.
- **HUD Band:** Top `64 px` reserved for the stacked Crimson HP / Silver Shield bars, level title, wave counter, or Boss Health Bar so playfield tiles never overlap HUD text.

Related: [[Five-Level Campaign]] · [[Script Architecture]] · [[Sprite Sheet Packing and Slicing Standards]]

---
tags: [architecture, code-structure, pygame]
updated: 2026-11-29
---

# Script Architecture

Modular, shallow package architecture aligned with [[Clean Code and Architecture Standards]] and [[Testing and Code Analysis Checklist]]. Every layer has one clear responsibility, `core/settings.py` centralizes all constants and data configs, and `scenes/level.py` is written **once** and reused across Levels 1–5.

## Project Directory Tree

```text
rise_and_shoot/
├── main.py                    # Thin entry point: pygame.init, resizable/fullscreen canvas, dt loop, state router
├── README.md                  # Title, controls, playable roster, campaign overview & folder structure
├── core/
│   ├── __init__.py
│   ├── settings.py            # Resolution, FPS, palettes, character/weapon/ability/enemy stats, LEVEL_CONFIGS, LOBBY_GRID
│   ├── assets.py              # AssetManager, SpriteAnimator, root-relative ASSETS_DIR, safe SFX loader
│   └── progression.py         # ProgressionState (canonical Level Lock Rule)
├── entities/
│   ├── __init__.py
│   ├── player.py              # Player movement, collision, 2-slot weapons, auto-aim/mouse-aim, melee deflect
│   ├── enemies.py             # Enemy (Scout, Trooper, Guard, Brute) & JaredianGeneral (3-phase Boss)
│   ├── abilities.py           # AbilityManager (NPA Call, Jett, Mt. Kanlaon summons & meteors)
│   └── world_objects.py       # Bullet, FloorTrap, ExitPortal, OneShotVFX, draw_held_weapon
├── scenes/
│   ├── __init__.py
│   ├── menu.py                # MainMenu (Start/Level Select/Quit) & LevelSelect (greyed locks + Lobby swap)
│   ├── lobby.py               # Interactive Soul Knight Sanctuary Lobby with Ghost possession
│   ├── level.py               # Single reusable Level engine for Levels 1–5
│   └── boss.py                # BossFight arena controller & top pygame.draw.rect Boss Health Bar
├── ui/
│   ├── __init__.py
│   ├── widgets.py             # Shared beveled panels, arcade buttons, HUD plates, corner brackets, crosshair
│   └── screens.py             # PauseScreen, GameOverScreen, VictoryScreen overlays
├── assets/
│   ├── sprites/               # ghost, harold/mj/bai, hero, jaredian_*, general_p1/p2, summons, weapons
│   ├── tiles/                 # dungeon_tileset.png, lobby_tileset.png
│   ├── vfx/                   # projectiles.png, effects.png, ability_vfx.png
│   ├── sfx/                   # 25 trimmed 44.1kHz WAV cues
│   └── CREDITS.txt            # Complete list of every art & audio asset, origin, and license
└── tools/                     # OFFLINE dev scripts (never imported at runtime)
    ├── generate_assets.py     # Neon pixel-art sprite/tile baker using pygame.Surface -> PNG
    └── import_sfx.py          # Offline WAV import & trim utility
```

## Module Responsibilities

| Package / Module | Responsibility | Must NOT Contain |
| :--- | :--- | :--- |
| `main.py` | Initialize Pygame & resizable/fullscreen window, compute 3:2 letterboxed viewport, load `AssetManager` once after `set_mode()`, run `Events -> Update(dt) -> Draw -> Flip` loop, route state transitions and `ProgressionState`. | Level geometry, enemy AI, hardcoded colors/speeds. |
| `core/settings.py` | Logical canvas (`960x640`), tile scale (`48x48`), palette tokens, character/weapon/ability/enemy/boss stats, `LOBBY_GRID`, `LEVEL_CONFIGS` (Levels 1–5), `BOSS_ARENA_GRID`. | Game loop or rendering logic. |
| `core/assets.py` | Resolve `ASSETS_DIR` from `PROJECT_ROOT`, load all PNGs/WAVs/fonts/shadows once, integer-scale & pre-cache flips/hit-flashes, provide `SpriteAnimator`. | Scene state or gameplay collision. |
| `core/progression.py` | Canonical `ProgressionState` (`unlocked[]`, `cleared[]`, `boss_unlocked`, `finish_level()`, `can_select()`). | UI rendering or direct input handling. |
| `ui/widgets.py` | Reusable 16-bit beveled panels, HUD plates, arcade buttons, corner brackets, pixel crosshair. | Gameplay state or entity imports. |
| `ui/screens.py` | `PauseScreen`, `GameOverScreen`, `VictoryScreen` overlays returning action strings to `main.py`. | Direct mutation of progression arrays or level state. |
| `entities/world_objects.py` | `OneShotVFX`, `Bullet`, `FloorTrap`, `ExitPortal`, and `draw_held_weapon`. | Scene controllers or menus. |
| `entities/abilities.py` | `AbilityManager`, `NPASoldier`, `JettSummon`, `KanlaonVolcano`, `MeteorStrike`. | Player input handling or level wave spawning. |
| `entities/player.py` | `Player` 8-way `dt` movement, axis-separated collision, 2-slot weapons, auto-aim/mouse-aim, melee bullet deflection, loadout HUD plate. | Level parsing or progression logic. |
| `entities/enemies.py` | Data-driven `Enemy` (`scout`, `trooper`, `guard`, `brute`) and 3-phase `JaredianGeneral` Boss entity. | Arena HUD drawing or scene routing. |
| `scenes/menu.py` | `MainMenu` and `LevelSelect` (enforces greyed-out lock rule and returns action tuples). | Gameplay collision or physics. |
| `scenes/lobby.py` | Interactive Ghost-possession `Lobby` & `LobbyVessel` pedestals leading into Sector Portal. | Combat wave loops. |
| `scenes/level.py` | Reusable `Level(level_num, assets, char_id)` engine reading `LEVEL_CONFIGS[level_num]`. | Copy-pasted `Level1`..`Level5` classes. |
| `scenes/boss.py` | `BossFight(assets, char_id)` command chamber arena & top `pygame.draw.rect` Boss Health Bar. | Duplicated player physics or ability code. |

## Dependency Direction (Strictly One-Way, No Circular Imports)

```text
core/settings.py ──► core/assets.py
core/progression.py
        ▲
        ├── ui/widgets.py ──► ui/screens.py
        │        ▲
        ├── entities/world_objects.py
        │        ▲
        │        ├── entities/enemies.py    (Enemy, JaredianGeneral)
        │        ├── entities/abilities.py  (AbilityManager & summons)
        │        └── entities/player.py     (also uses ui/widgets & entities/abilities)
        │                 ▲
        └── scenes/ (menu, lobby, level, boss)
                          ▲
                       main.py  (owns game state, ProgressionState, AssetManager)
```

Related: [[Clean Code and Architecture Standards]] · [[Game Loop and State Machine]] · [[Data and Progression System]] · [[Mandatory Rules]]

---
tags: [architecture, code-structure, pygame]
updated: 2026-11-28
---

# Script Architecture

Directly aligned with the instructor's required folder structure and [[Testing and Code Analysis Checklist]]. Every screen gets its own focused file, `settings.py` centralizes all constants and level data, and `level.py` is written **once** and reused across Levels 1–5.

## Project Directory Tree

```text
rise_and_shoot/
├── main.py              # Entry point: pygame.init, window, clock(dt), top-level state router
├── settings.py          # Resolution, FPS, colors, physics speeds, enemy stats, LEVEL_CONFIGS (1–5)
├── menu.py              # MainMenu (Start/Level Select/Quit) & LevelSelect (with greyed locks)
├── level.py             # Single reusable Level engine for Levels 1–5 + shared Player/Enemy/Bullet classes
├── boss.py              # JaredianGeneral 3-phase boss fight & arena controller
├── screens.py           # PauseScreen, GameOverScreen, VictoryScreen overlays
├── assets.py            # (Optional helper) AssetManager + SpriteAnimator (load once, subsurface, flip/scale cache)
├── assets/
│   ├── sprites/         # hero_sheet.png, jaredian_*.png, boss_general_sheet.png
│   ├── tiles/           # dungeon_tileset.png (floor, walls, pillars, spikes, portal)
│   ├── vfx/             # projectiles.png, muzzle_flash.png, hit_spark.png
│   ├── sfx/             # shoot.wav, hit.wav, hurt.wav, portal.wav, boss_phase.wav, ui_move.wav
│   └── CREDITS.txt      # Complete list of every art & audio asset, author, URL/origin, and license
├── tools/               # OFFLINE dev scripts (not imported by main.py at runtime)
│   └── generate_assets.py  # Neon pixel-art sprite/tile baker using pygame.Surface -> PNG
└── README.md            # Title, genre, setup/run steps, controls, and 5-level + boss summary
```

> **Note on `assets.py`:** If the instructor strictly wants only the 6 core `.py` files (`main.py`, `settings.py`, `menu.py`, `level.py`, `boss.py`, `screens.py`), the `SpriteAnimator` and `load_assets()` helper can live cleanly inside `settings.py` or a small helper module—confirm with [[Mandatory Rules]] before adding extra modules.

## Module Responsibilities

| File | Responsibility | Must NOT Contain |
| :--- | :--- | :--- |
| `main.py` | Initialize Pygame & window, load assets once after `set_mode()`, run main `while running:` loop, compute `dt`, route events/update/draw to active state. | Level geometry, enemy AI, hardcoded colors/speeds. |
| `settings.py` | Screen dimensions (`960x640` or `1024x640`), tile size (`32` or `48` px scaled), color constants, player/enemy stats, `LEVEL_CONFIGS` dictionary (tilemaps + wave definitions for Levels 1–5). | Game loop or rendering logic. |
| `menu.py` | `MainMenu` (`Start`, `Level Select`, `Quit`) and `LevelSelect` (Levels 1–5 + Boss button). Renders locked entries grey and blocks `Enter` on locked entries. | Gameplay collision or physics. |
| `level.py` | Reusable `Level(level_num, assets)` class. Reads `LEVEL_CONFIGS[level_num]`, builds wall/cover/trap rects, spawns waves, runs auto-aim shooting, opens exit portal when room is cleared. | Copy-pasted `Level1`, `Level2`, ... classes. |
| `boss.py` | `BossFight(assets)` arena + `JaredianGeneral` entity with 3 HP-threshold phases, phase color shift, hit-flash, attack patterns, and top health bar via `pygame.draw.rect`. | Duplicate player movement math (reuse `Player` from `level.py`). |
| `screens.py` | `PauseScreen`, `GameOverScreen` (`Retry` / `Main Menu`), `VictoryScreen` (return to `Main Menu`). | Direct mutation of progression arrays (return action strings to `main.py`). |

## Dependency Direction (No Circular Imports)
```text
settings.py  (constants, level data, palettes)
     ▲
     ├── screens.py
     ├── menu.py
     ├── level.py  (Player, Bullet, Enemy, Trap, Portal, Level)
     │      ▲
     └── boss.py   (imports Player, Bullet, Enemy from level.py)
            ▲
         main.py   (owns GameState, unlocked[], boss_unlocked, AssetManager)
```

Related: [[Game Loop and State Machine]] · [[Data and Progression System]] · [[Mandatory Rules]]

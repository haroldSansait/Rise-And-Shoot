---
tags: [architecture, code-structure, pygame]
updated: 2026-11-30
---

# Script Architecture

Modular, shallow package architecture aligned with [[Clean Code and Architecture Standards]] and [[Testing and Code Analysis Checklist]]. Every layer has one clear responsibility, `core/settings.py` centralizes all constants and data configs, and `scenes/level.py` is written **once** and reused across Levels 1–5.

The project currently contains **21 `.py` files** (19 runtime modules/package inits + 2 offline tools).

## Project Directory Tree

```text
rise_and_shoot/
├── main.py                    # (444 lines) Thin entry point: pygame.init, resizable/fullscreen canvas, dt loop, state router
├── README.md                  # Title, controls, playable roster, campaign overview & folder structure
├── core/
│   ├── __init__.py
│   ├── settings.py            # (707) Resolution, FPS, palettes, BGM/SFX registry, character/weapon/ability/enemy/boss stats, LEVEL_CONFIGS, LOBBY_GRID, BOSS_ARENA_GRID
│   ├── assets.py              # (673) AssetManager, SpriteAnimator, stealth/hit-flash caches, root-relative ASSETS_DIR, safe SFX loader, non-blocking BGM fades
│   ├── camera.py              # (86)  Camera: clamped smooth-follow scrolling, micro shake, screen_to_world()
│   └── progression.py         # (51)  ProgressionState (Level Lock Rule + Jared's Mask flag)
├── entities/
│   ├── __init__.py
│   ├── player.py              # (533) Player movement, collision, 2-slot weapons, auto-aim/mouse-aim, melee deflect, Silver Shield damage
│   ├── enemies.py             # (902) Enemy (Scout, Trooper, Guard, Brute; per-level damage mult) & JaredianGeneral (3-phase Boss)
│   ├── abilities.py           # AbilityManager (Reinforcements, Mt. Kanlaon summons & meteors)
│   └── world_objects.py       # (530) Bullet, FloorTrap, ExitPortal, OneShotVFX, MachineryProp, HeartPickup, DestructibleCrate, ExplosiveBarrel, AerialMissileStrike, JaredsMaskDrop, draw_held_weapon
├── scenes/
│   ├── __init__.py
│   ├── menu.py                # (616) MainMenu (Start/Level Select/Controls/Settings/Credits/Quit) & LevelSelect (greyed locks + Lobby swap)
│   ├── lobby.py               # (705) Interactive Sanctuary Lobby: Ghost possession, 4 vessels, Trophy Pedestal, character cards
│   ├── level.py               # (617) Single reusable Level engine for Levels 1–5 (scrolling camera, props, waves, damage mult)
│   └── boss.py                # (775) BossFight arena controller: Intro Cutscene, 3-phase fight, loot drop, Boss Health Bar
├── ui/
│   ├── __init__.py
│   ├── widgets.py             # (295) Beveled panels, arcade buttons, HUD plates, corner brackets, crosshair, format_stat, HP/Shield bars, off-screen indicators
│   └── screens.py             # (764) Pause, GameOver, Victory overlays + SettingsScreen, CreditsScreen, ControlsScreen
├── assets/
│   ├── sprites/               # ghost, harold/mj/bai/dale sheets, hero, jaredian_*, jared_human, general_p2/p3, jared_cutscene, jareds_mask, summons, weapons
│   ├── tiles/                 # dungeon_tileset.png, dungeon_props.png, lobby_tileset.png
│   ├── vfx/                   # projectiles.png, effects.png, ability_vfx.png
│   ├── sfx/                   # 35 trimmed 44.1kHz 16-bit WAV cues
│   ├── bgm/                   # 3 looping MP3 tracks (menu, level, boss)
│   └── CREDITS.txt            # Complete list of every art & audio asset, author, and license
└── tools/                     # OFFLINE dev scripts (never imported at runtime)
    ├── generate_assets.py     # (2747) Pixel-art sprite/tile baker using pygame.Surface -> PNG
    └── import_sfx.py          # (148)  Offline WAV import & trim utility
```

*(Line counts are a snapshot of 2026-11-30; the three `__init__.py` files in `entities/`, `scenes/`, `ui/` and `core/` are 7–8 line docstring stubs. `tools/generate_assets.py` is an offline tool and exempt from the runtime module-size guideline. Several runtime modules now exceed the ~350–400 line guideline — see [[Known Issues]].)*

## Module Responsibilities

| Package / Module | Responsibility | Must NOT Contain |
| :--- | :--- | :--- |
| `main.py` | Initialize Pygame & resizable/fullscreen window, compute 3:2 letterboxed viewport, load `AssetManager` once after `set_mode()`, run `Events -> Update(dt) -> Draw -> Flip` loop, route state transitions, own `ProgressionState`, carry HP between levels. | Level geometry, enemy AI, hardcoded colors/speeds. |
| `core/settings.py` | Logical canvas (`960x640`), tile scale (`48x48`), palette tokens, `BGM_FILES` / `SFX_FILES`, character/weapon/ability/enemy/boss stats, `LOBBY_GRID`, `LEVEL_CONFIGS` (Levels 1–5, incl. `enemy_damage_mult`), `BOSS_ARENA_GRID`. | Game loop or rendering logic. |
| `core/assets.py` | Resolve `ASSETS_DIR` from `PROJECT_ROOT`, load all PNGs/WAVs/MP3 paths/fonts/shadows once, integer-scale & pre-cache flips / hit-flashes / stealth copies, provide `SpriteAnimator`, `play_bgm()` / `update_music(dt)`. | Scene state or gameplay collision. |
| `core/camera.py` | `Camera`: dt-lerp follow, map-edge clamp, shake, `get_offset()`, `get_view_rect()`, `screen_to_world()`. | Entity logic or drawing. |
| `core/progression.py` | Canonical `ProgressionState` (`unlocked[]`, `cleared[]`, `boss_unlocked`, `has_jareds_mask`, `finish_level()`, `can_select()`, `claim_jareds_mask()`). | UI rendering or direct input handling. |
| `ui/widgets.py` | Reusable 16-bit beveled panels, HUD plates, arcade buttons, corner brackets, pixel crosshair, `format_stat()`, `draw_hp_shield_bars()`, `draw_offscreen_indicators()`. | Gameplay state or entity imports. |
| `ui/screens.py` | `PauseScreen`, `GameOverScreen`, `VictoryScreen`, `SettingsScreen`, `CreditsScreen`, `ControlsScreen` returning action strings to `main.py`. | Direct mutation of progression arrays or level state. |
| `entities/world_objects.py` | `OneShotVFX`, `Bullet`, `FloorTrap`, `ExitPortal`, `MachineryProp`, `HeartPickup`, `DestructibleCrate`, `ExplosiveBarrel`, `AerialMissileStrike`, `JaredsMaskDrop`, `draw_held_weapon`. | Scene controllers or menus. |
| `entities/abilities.py` | `AbilityManager`, `NPASoldier`, `KanlaonVolcano`, `MeteorStrike`. | Player input handling or level wave spawning. |
| `entities/player.py` | `Player` 8-way `dt` movement, axis-separated collision, 2-slot weapons, auto-aim/mouse-aim, melee bullet deflection, Dale stealth, float-safe Silver Shield / HP damage. | Level parsing or progression logic. |
| `entities/enemies.py` | Data-driven `Enemy` (`scout`, `trooper`, `guard`, `brute`; takes `damage_mult`) and 3-phase `JaredianGeneral` Boss entity. | Arena HUD drawing or scene routing. |
| `scenes/menu.py` | `MainMenu` and `LevelSelect` (enforces greyed-out lock rule and returns action tuples). | Gameplay collision or physics. |
| `scenes/lobby.py` | Interactive Ghost-possession `Lobby` & `LobbyVessel` pedestals, Trophy Pedestal, character cards, Sector Portal. | Combat wave loops. |
| `scenes/level.py` | Reusable `Level(level_num, assets, char_id, starting_hp)` engine reading `LEVEL_CONFIGS[level_num]`, using `Camera`. | Copy-pasted `Level1`..`Level5` classes. |
| `scenes/boss.py` | `BossFight(assets, char_id, starting_hp)` command-chamber arena, cutscene, loot sub-states & Boss Health Bar. | Duplicated player physics or ability code. |

## Dependency Direction (Strictly One-Way, No Circular Imports)

```text
core/  (settings, assets, camera, progression)
  ▲
  ├── ui/        widgets ──► screens
  │     ▲
  ├── entities/  world_objects ──► enemies / abilities ──► player
  │     ▲
  └── scenes/    menu, lobby, level, boss
        ▲
     main.py     (owns game state, ProgressionState, AssetManager)
```

Verified by an AST import check: `core` imports nothing above it, `ui` never imports `entities` / `scenes`, `entities` never imports `scenes`, and nothing imports `main.py`.

Related: [[Clean Code and Architecture Standards]] · [[Game Loop and State Machine]] · [[Data and Progression System]] · [[Mandatory Rules]]

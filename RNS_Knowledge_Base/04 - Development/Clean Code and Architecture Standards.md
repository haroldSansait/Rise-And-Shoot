---
tags: [development, clean-code, architecture, standards]
updated: 2026-11-29
---

# Clean Code & Architecture Standards

Practical engineering guardrails to keep **Rise and Shoot** modular, readable, bug-resistant, and easy for every team member to explain during code analysis.

---

## 1. Folder & Module Boundaries

Every Python file in `rise_and_shoot/` belongs to one clear architectural layer. Place new code strictly where its responsibility lives:

| Package / File | Allowed Responsibilities | Must NOT Contain |
| :--- | :--- | :--- |
| `main.py` | Thin entry point: `pygame.init()`, resizable/fullscreen window & 960x640 logical canvas scaling, top-level state router (`MAIN_MENU`, `LOBBY`, `LEVEL_SELECT`, `PLAYING`, `BOSS_FIGHT`, `PAUSED`, `GAME_OVER`, `VICTORY`). | Enemy AI, collision math, level tilemaps, hardcoded UI colors, or gameplay formulas. |
| `core/` | Engine foundations with zero scene/entity dependencies: `settings.py` (constants, palettes, rosters, `LEVEL_CONFIGS`, `LOBBY_GRID`, `BOSS_ARENA_GRID`), `assets.py` (`AssetManager`, `SpriteAnimator`, root-relative `ASSETS_DIR`, safe SFX loader), `progression.py` (`ProgressionState` Level Lock Rule). | Game loop, Pygame event handling, or scene rendering logic. |
| `ui/` | Pure presentation primitives and modal overlays: `widgets.py` (beveled panels, arcade buttons, HUD plates, corner brackets, crosshair) and `screens.py` (`PauseScreen`, `GameOverScreen`, `VictoryScreen`). | Direct gameplay state mutation, enemy/player physics, or imports from `entities/` or `scenes/`. |
| `entities/` | Reusable simulation actors & world objects: `player.py` (`Player`), `enemies.py` (`Enemy`, `JaredianGeneral`), `abilities.py` (`AbilityManager`, `NPASoldier`, `JettSummon`, `KanlaonVolcano`, `MeteorStrike`), `world_objects.py` (`Bullet`, `FloorTrap`, `ExitPortal`, `OneShotVFX`, `draw_held_weapon`). | Top-level window management, menu navigation, or scene-to-scene routing. |
| `scenes/` | Screen/arena controllers that compose `entities/` and `ui/`: `menu.py` (`MainMenu`, `LevelSelect`), `lobby.py` (`Lobby`, `LobbyVessel`), `level.py` (single reusable `Level` engine for Levels 1–5), `boss.py` (`BossFight` arena controller). | Copy-pasted level classes (`Level1`, `Level2`, ...), duplicated player physics, or asset path hardcoding. |
| `tools/` | Offline development utilities only (`generate_assets.py`, `import_sfx.py`). Never imported by runtime game modules. | Runtime game logic or imports needed to run `main.py`. |

---

## 2. Avoiding Spaghetti Code

### Single Responsibility Principle (SRP)
- **One class / module = one clear job.** If a module starts handling unrelated concerns (e.g., physics + UI button layout + progression rules), split it along package boundaries.
- **No god-files:** Aim to keep modules under **~350–400 lines** (or split cohesive sub-systems cleanly before a file bloats into an unmaintainable monolith). Data-only tables in `core/settings.py` are the sole exception where structured configs may run slightly longer.

### Strict One-Way Dependency Graph (Zero Circular Imports)
Dependencies must ALWAYS flow strictly downward—never sideways across unrelated layers or upward back to callers:

```text
core/  (settings, assets, progression)
  ▲
  ├── ui/        (widgets, screens)
  │     ▲
  ├── entities/  (world_objects -> enemies / abilities -> player)
  │     ▲
  └── scenes/    (menu, lobby, level, boss)
        ▲
     main.py     (entry point & top-level state router)
```

**How to prevent circular imports:**
1. Never import `main.py` from any subpackage.
2. Never import `scenes/*` from `entities/*`, `ui/*`, or `core/*`.
3. Never import `entities/*` from `ui/*` or `core/*`.
4. Inside `entities/`, keep `world_objects.py` at the bottom (`Bullet`, `OneShotVFX`, `FloorTrap`, `ExitPortal`, `draw_held_weapon`) so `enemies.py`, `abilities.py`, and `player.py` can all import from it without cycles.
5. Pass shared instances (`assets`, `progression`, `bullets_out`, `vfx_out`) as explicit arguments rather than reaching into global module variables.

### No Magic Numbers or Duplicate Logic
- **Single source of truth:** All tuning stats, speeds, hitboxes, cooldowns, colors, SFX volumes, and map grids live in `core/settings.py`.
- **Reuse shared helpers instead of copy-pasting:**
  - `scenes/level.py` and `scenes/boss.py` both reuse `Player`, `AbilityManager`, `Bullet`, `OneShotVFX`, and `Enemy` from `entities/`.
  - All menus, HUDs, and overlays reuse `draw_beveled_panel()`, `draw_arcade_button()`, `draw_hud_plate()`, and `draw_corner_brackets()` from `ui/widgets.py`.
  - Both `Player` and `NPASoldier` reuse `draw_held_weapon()` from `entities/world_objects.py`.

### Strict Separation of `update(dt)` and `draw(surface)`
- **`handle_event(event)`**: One-time discrete inputs (`KEYDOWN`, mouse clicks, scroll wheel, window resize). Never advance movement or cooldown timers here.
- **`update(dt, ...)`**: All gameplay simulation, physics, AI, collision checks, timers, wave spawning, and `SpriteAnimator.update(dt)`. Never blit or draw here.
- **`draw(surface, ...)`**: Pure rendering of current state onto the 960x640 logical surface. Never mutate gameplay state, deduct HP, spawn bullets, or advance simulation timers inside `draw()`.

---

## 3. Pygame-Specific Hygiene

1. **Delta Time (`dt`) Everywhere:**
   - Multiply every speed, cooldown, trap timer, shake timer, and animation step by `dt` (seconds).
   - Cap `dt` at `core/settings.py`'s `MAX_DT = 0.05` (50ms) in `main.py` so dragging the window never causes wall tunneling.
2. **Zero Per-Frame Asset, Font, or Surface Allocations:**
   - Load all images, fonts, shadow ellipses, translucent veils, and WAV SFX **once** at startup inside `AssetManager.__init__()` or scene `__init__()` (after `pygame.display.set_mode()`).
   - Never call `pygame.image.load()`, `pygame.font.SysFont()`, `pygame.mixer.Sound()`, or allocate full-screen `pygame.Surface()` objects inside `update()` or `draw()`.
   - Resolve asset paths relative to `PROJECT_ROOT` in `core/assets.py` using `os.path.join` so the game runs cleanly from any working directory (Clean-Copy ZIP safe).
3. **Never Mutate Shared `subsurface()` Frames in Place:**
   - `sheet.subsurface()` shares pixel memory with the parent sprite sheet. Always pre-scale (`pygame.transform.scale` with integer scale), pre-flip, and generate hit-flash masks into separate cached surfaces once at load time (`core/assets.py`).
4. **Return Action Signals Instead of Mutating Global State:**
   - Scenes and modal overlays (`MainMenu`, `LevelSelect`, `Lobby`, `Level`, `BossFight`, `PauseScreen`, `GameOverScreen`, `VictoryScreen`) return simple action strings or tuples (e.g., `"start"`, `"cleared"`, `"game_over"`, `"victory"`, `"resume"`, `("play_level", 2)`).
   - Only `main.py` owns top-level state transitions and mutates `ProgressionState` via `progression.finish_level(n)`.
5. **Runtime Import Discipline:**
   - Keep runtime imports strictly limited to Python standard library (`os`, `math`, `random`, `sys`) + `pygame` (see [[Mandatory Rules]]).

---

## 4. Readability & Team Standards

- **Module Docstrings & Section Headers:** Every `.py` file opens with a concise module docstring stating its responsibility and uses clean `# --- Section ---` dividers to group helpers and classes.
- **Short, Cohesive Functions:** Aim to keep functions under **~40 lines** where practical. Extract focused private helpers (`_parse_map_grid`, `_spawn_wave`, `_draw_hud`, `_fire_radial`) when a method grows complex.
- **Descriptive Names:** Use clear, domain-accurate identifiers (`invuln_timer`, `portal_trigger`, `boss_phase_changed`, `solid_rects`)—avoid cryptic one-letter names outside short loop indices or math vectors (`dx`, `dy`, `dt`).
- **Concise "Why" Comments:** Comment *why* a subtle choice exists (e.g., why `dt` is capped, why `PROJECT_ROOT` climbs two levels, why knockback checks `hasattr`), rather than narrating obvious syntax.
- **Zero Dead or Commented-Out Code:** Remove unused constants, stale legacy wrappers, and commented-out debug blocks before committing.

---

## 5. Pre-Commit Self-Review Checklist

Before committing any change in PowerShell, verify every item:

- [ ] **Layer Check:** Did I put the code in the right package (`core/`, `ui/`, `entities/`, `scenes/`, or `main.py`) with zero circular imports?
- [ ] **No Magic Numbers:** Are new speeds, timings, HP values, colors, and map layouts defined in `core/settings.py`?
- [ ] **Pure Runtime Stack:** Are all runtime imports strictly stdlib (`os`, `math`, `random`, `sys`) + `pygame`?
- [ ] **Pygame Hygiene:** Are all timers/movements scaled by `dt`, with zero asset/font/Surface allocations inside `update()` or `draw()`?
- [ ] **Clean Separation:** Does `draw()` avoid mutating gameplay state, and do scenes/overlays return action strings to `main.py`?
- [ ] **No Dead Code:** Are unused variables, unused imports, and commented-out experiments removed?
- [ ] **Compile & Headless Check:** Do all `.py` files pass `python -m py_compile` and run cleanly from both `rise_and_shoot/` and the parent directory?

---

Related: [[Mandatory Rules]] · [[Script Architecture]] · [[Testing and Code Analysis Checklist]] · [[Animation Standards]]


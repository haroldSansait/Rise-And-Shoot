---
tags: [history, logs]
updated: 2026-11-30
---

# Implementation Logs

Append a short entry after every authorized coding or asset session (Mandatory Rules §2.4 — see [[Mandatory Rules]]).

## 2026-11-27 — Design & Concept Lock
- Finalized **Rise and Shoot** concept: *Soul Knight*-inspired 2D top-down dungeon shooter.
- Locked faction naming: **Jaredians** (`Scout`, `Trooper`, `Guard`, `Brute`) and **Jaredian General** boss.
- Defined 5-level progression, controls, folder architecture, and risk fallbacks; generated Design Document PDF.

## 2026-11-28 — Environment & Knowledge Base Initialization
- Verified Python + Pygame installation inside **Antigravity IDE**.
- Created canonical Obsidian vault (`RNS_Knowledge_Base`) mirroring modular studio documentation standards, including the complete **Neon Asset Pipeline** and Pygame `SpriteAnimator` specification.

## 2026-11-29 — Package Refactor (`main.py` / `core/` / `entities/` / `scenes/` / `ui/`)
- Split the original single-folder scripts into the layered package architecture with strict one-way imports (`core -> ui / entities -> scenes -> main.py`). See [[Script Architecture]] and [[Clean Code and Architecture Standards]].
- `main.py` became a thin entry point: resizable / `F11` fullscreen window, `960x640` logical canvas with 3:2 letterboxing, `dt` capped at `MAX_DT = 0.05`, top-level state router.
- Playable roster (Harold, MJ, Bai) with unique stats, two weapon slots, signature abilities, Ghost-possession Sanctuary Lobby.

> [!NOTE]
> The milestone entries below were written on 2026-11-30 by auditing the current source; the exact calendar date of each earlier session was not recorded, so they are logged in build order.

## Stage 1 — Lobby Overhaul & Dale (4th Vessel)
- **Files Changed:** `core/settings.py`, `core/assets.py`, `scenes/lobby.py`, `entities/player.py`, `entities/world_objects.py`, `tools/generate_assets.py`.
- **Lobby:** auto-tiled royal red carpet, sanctuary props (animated consoles, torches, banners, bookshelves), a **Trophy Pedestal** (empty stand until **Jared's Mask** is earned), and `lobby_tileset.png` upgraded to `240x144` (24x24 auto-carpet cells + 48x48 portal).
- **Dale (Stealth Ops):** `Glock 17` + 3-pierce `Sniper Rifle` + `Dark Mode` true-stealth ability (enemies lose aggro, `+10%` damage). `dale_sheet.png` plus pre-cached stealth alpha copies (player frames and Dale's two weapons) generated once at load.
- **Verified By:** headless Pygame smoke test + `python -m py_compile`.

## Stage 2 — Extended Scrolling Maps & Interactive Props
- **Files Changed:** `core/camera.py` (new), `core/settings.py`, `scenes/level.py`, `scenes/boss.py`, `entities/world_objects.py`, `core/assets.py`, `ui/widgets.py`.
- **`core/camera.py`:** smooth `dt` lerp follow, map-edge clamping, micro screen shake, `get_view_rect()` tile culling, and `screen_to_world()` so mouse aiming works while the map scrolls.
- **Maps:** Levels 1–5 expanded from the old `20x12` single screen to `26x16`, `28x18`, `30x18`, `32x20`, `34x20`; Boss Chamber is `24x16`.
- **Props:** animated `MachineryProp`, `DestructibleCrate` (4 HP, cracks below 50%, `+2 HP` medkit `HeartPickup` at `22%` drop chance), chain-detonating `ExplosiveBarrel` (2 HP, `120 px` radius, `8` damage, `0.12s` chain fuse) via `dungeon_props.png`.

## Stage 3 — Jaredian General Rework
- **Files Changed:** `entities/enemies.py`, `entities/world_objects.py`, `scenes/boss.py`, `core/assets.py`, `core/progression.py`, `core/settings.py`, `tools/generate_assets.py`.
- **Intro Cutscene** (`BossFight.sub_state = "CUTSCENE"`): animated `jared_cutscene_sheet.png` portrait with typewriter lines `"What can you offer?"` -> `"It's time to rise and shine, my love."`.
- **Three forms:** Phase 1 **Human Form** (`jared_human_sheet.png`, heavy aimed pistol) -> Phase 2 **Open-Cockpit Battle Mech** (`jaredian_general_p2.png`) -> Phase 3 **Overdrive Mech** (`jaredian_general_p3.png`).
- **`Groom`:** self-heal (`+25 HP`, max 3 casts) + `15s` damage/speed buff. **Aerial Sky-Drop Missile Barrage** (3 missiles in P2, 5 in P3). Dual homing missiles, multi-pulse orb barrages, minion reinforcements, and a dash.
- **`Jared's Mask`:** `JaredsMaskDrop` loot (`LOOT_DROP` -> `LOOT_CLAIMED` sub-states) -> `ProgressionState.claim_jareds_mask()` -> shown on the Lobby Trophy Pedestal.

## Stage 4 — BGM, Licensing & New Menus
- **Files Changed:** `core/assets.py`, `core/settings.py`, `main.py`, `ui/screens.py`, `scenes/menu.py`, `assets/CREDITS.txt`, `tools/import_sfx.py`.
- **BGM:** non-blocking, `dt`-driven looping music with smooth fade-out -> fade-in (`AssetManager.play_bgm()` / `update_music(dt)`): `8bit Bossa.mp3` (menu / lobby / settings / credits / victory), `Battle in the winter.mp3` (Levels 1–5), `Orbital Colossus_0.mp3` (boss). See [[SFX Library]].
- **Licensing:** complete `CREDITS.txt` — Helton Yan `CC-BY 4.0` (all 35 SFX), Joth `CC0`, jobromedia `CC-BY 3.0`, Matthew Pablo `CC-BY 3.0`, original team pixel art `CC0`. No `[VERIFY PACK AUTHOR & LICENSE]` placeholders remain.
- **New screens:** `SettingsScreen` (music / SFX sliders + fullscreen toggle), `CreditsScreen`, `ControlsScreen`; `VictoryScreen` loot-box layout fixed (badge sized from rendered text so nothing overflows). Main Menu now offers `Start`, `Level Select`, `Controls`, `Settings`, `Credits`, `Quit`.

## Stage 5 — Silver Shield & Full Balance Pass
- **Files Changed:** `core/settings.py`, `entities/player.py`, `entities/enemies.py`, `entities/abilities.py`, `scenes/level.py`, `ui/widgets.py`, `main.py`.
- **Silver Shield:** absorbs damage first, never regenerates mid-level, refills to full on every new level; **HP carries over** across consecutive levels (and into the boss fight). Stacked Crimson HP + Metallic Silver Shield HUD bars with `format_stat()` (`HP 10/10`, `HP 8.5/10`). `draw_offscreen_indicators()` adds off-screen enemy/boss chevrons.
- **Character tuning:**
  - Harold — Pistol `1.0 -> 1.5` dmg; NPA Call `9.0s / 12s CD -> 6.5s / 15s CD`.
  - MJ — Jett `7.5s / 11s CD -> 5.5s / 14s CD`.
  - Bai — speed `215 -> 225`; M16 cooldown `0.42 -> 0.36`; Kanlaon `7.5s / 13s CD / 0.55s meteors -> 6.0s / 15s CD / 0.65s meteors`.
  - Dale — Glock `2.0 -> 1.5` dmg; Dark Mode `6.0s / 13s CD -> 3.0s / 14s CD`.
- **Boss tuning:** minion cap `6 -> 3` (P2 summons `1–2`, P3 `2`); orb pulse spacing `0.22s -> 0.35s` (P2) and `0.18s -> 0.28s` (P3); P3 fires one barrage per cycle; `1.7s` recovery pause after every barrage.
- **Enemy damage scaling:** `enemy_damage_mult` `1.0, 1.1, 1.2, 1.35, 1.5` for Levels 1–5, applied to projectile and contact/charge damage (`round(base * mult, 1)`).
- **Verified By:** `python -m py_compile` on all `.py`, AST one-way import check, headless Pygame smoke test (multipliers, HUD formatting, character stats, boss summon/cap/pulse/recovery timings).

## 2026-11-30 — Knowledge Base Documentation Sync
- Brought every affected vault note in line with the current source (`core/settings.py`, `core/camera.py`, `entities/`, `scenes/`, `ui/`, `main.py`, `assets/CREDITS.txt`): architecture, state machine, game-design, art/audio, roadmap, history, and dashboard notes.
- No source, asset, `README.md`, or `CREDITS.txt` files were modified.

## 2026-11-30 — Dale & MJ Boss-DPS Buffs, MJ Jett Self-Ability Rework & Harold Reinforcements Rename
- **Files Changed:** `core/settings.py`, `core/assets.py`, `entities/player.py`, `entities/abilities.py`, `scenes/level.py`, `scenes/boss.py`, `ui/screens.py`, `rise_and_shoot/README.md`, and `RNS_Knowledge_Base/` docs.
- **Boss-DPS Weapon Buffs:** Dale's Glock 17 (`1.5 -> 1.8` dmg, `0.18s -> 0.16s` CD) and Sniper Rifle (`6.0 -> 8.5` dmg, `0.75s -> 0.68s` CD, keeping `3`-pierce & `920 px/s`); MJ's Vandal (`2.0 -> 2.5` dmg, `0.24s -> 0.22s` CD).
- **MJ Jett Rework:** Removed AI `JettSummon` (`entities/abilities.py`) and unused `summon_jett.png` sheet load (`core/assets.py`). MJ now keeps his own sprite (`mj_sheet.png`) and gains a `6.5s` (`14s` CD) self-empowerment state with a cyan wind aura, 3 orbiting kunai indicators, **3x `Left Shift` Wind Dashes** (`~160px` over `0.14s`, `0.25s` lock, `0.20s` i-frames, wall-clamped, 3 cyan afterimages, `[SHIFT] DASH xN` HUD plate), and `3.0`-dmg piercing cyan Jett daggers (`0.18s` CD, `820 px/s`, `2`-pierce) on primary ranged fire.
- **Harold Ability Rename:** Renamed `"NPA Call"` to **`"Reinforcements"`** across `core/settings.py`, Lobby Character Card, HUD plate, `README.md`, and `RNS_Knowledge_Base/` (preserving 3 red-bandana soldiers and `6.5s` / `15s` CD).
- **Verified By:** `python -m py_compile` across all `.py` files, AST one-way import check, and headless Pygame smoke test.

## 2026-11-30 — Animated Level Intro Badge (`LevelIntroBadge`)
- **Files Changed:** `ui/widgets.py`, `scenes/level.py`, `scenes/boss.py`, `RNS_Knowledge_Base/03 - Art and Audio/UI Design Standards.md`.
- **Summary:** Added `LevelIntroBadge` in `ui/widgets.py` (pre-rendered once in `__init__` onto a single `SRCALPHA` surface with zero per-frame font/Surface allocations; `0.30s` fade-in + `10px` upward slide, hold to `1.65s`, `0.65s` fade-out + upward drift to `2.30s`). Wired into Levels 1–5 (`scenes/level.py`, reading `LEVEL_CONFIGS[n]["name"]` & `"subtitle"`) and `BossFight` (`scenes/boss.py`, triggered post-cutscene as `FINAL SECTOR` / `JAREDIAN GENERAL` / `Phase 1 — The Reckoning`), non-blocking and automatically frozen when paused.
- **Verified By:** `python -m py_compile` across all `.py` files, AST one-way import check, and headless Pygame smoke test across Levels 1–5 & `BossFight`.

## 2026-11-30 — Cooldown Revert & MJ Jett Dagger Tuning
- **Files Changed:** `core/settings.py`, `core/assets.py`, `entities/player.py`, `rise_and_shoot/README.md`, `RNS_Knowledge_Base/` docs.
- **Summary:** Reverted fire cooldowns only (preserving damage buffs): Dale's Glock 17 (`0.18s` CD, `1.8` dmg) and Sniper Rifle (`0.75s` CD, `8.5` dmg); MJ's Vandal (`0.24s` CD, `2.5` dmg). Pre-cached `AssetManager.jett_kunai_mini` (`50%` scale, `24x24`) for MJ's compact orbiting halo above his head, and slowed Jett kunai fire rate to `0.28s`.
- **Verified By:** `python -m py_compile`, AST one-way import check, and headless Pygame smoke test.

## 2026-11-30 — Final Micro-Balance (Dale Sniper/Glock & MJ Jett 12 DPS)
- **Files Changed:** `core/settings.py`, `rise_and_shoot/README.md`, `RNS_Knowledge_Base/02 - Game Design/Combat Mechanics.md`, `RNS_Knowledge_Base/02 - Game Design/Difficulty and Progression Curve.md`, `RNS_Knowledge_Base/07 - History/Implementation Logs.md`.
- **Summary:** Final micro-balance pass: Dale's Sniper Rifle (`8.5 -> 8.0` dmg, `0.75s` CD) and Glock 17 (`1.8 -> 1.62` dmg, `0.18s` CD = `9.0` DPS); MJ's Jett Daggers (`0.28s -> 0.25s` CD, `3.0` dmg = `12.0` DPS).
- **Verified By:** `python -m py_compile` across all `.py` files, AST one-way import check, and headless Pygame config check.

## 2026-11-30 — Lobby HUD Fix, Ability Descriptions, Level 1 Tutorial, Portal Glow VFX & Gemini Credits
- **Files Changed:** `tools/generate_assets.py`, `core/assets.py`, `core/settings.py`, `ui/widgets.py`, `ui/screens.py`, `scenes/lobby.py`, `scenes/level.py`, `assets/CREDITS.txt`, `rise_and_shoot/README.md`, `RNS_Knowledge_Base/`.
- **Summary:** Fixed Sanctuary Lobby top HUD center box overflow (`Approach a Vessel -> [E] Possess -> Enter Top Portal`, `>= 18px` padding); added `ability_desc` to `CHARACTER_CONFIGS` with dynamically sized wrapped Lobby character cards; baked 4-frame `assets/portal_glow.png` (`384x96`) via `tools/generate_assets.py`, loaded once in `AssetManager`, and rendered additively on active Lobby & Level Exit portals plus pulsing cyan-gold off-screen `PORTAL` chevron; added 6-step pre-rendered `TutorialBanner` for Level 1 (including persistent Step 6 Exit Portal Guide on clear); updated `CREDITS.txt`, `CreditsScreen`, and `README.md` to credit Gemini (Neon) for `tools/generate_assets.py` pixel art.
- **Verified By:** `python tools/generate_assets.py`, `python -m py_compile`, AST one-way import check, and headless Pygame smoke test.

---

### Entry Template
```markdown
## YYYY-MM-DD — <Short Milestone Title>
- **Files Changed:** `...`
- **Summary:** ...
- **Verified By:** `python main.py` / contact sheet / checklist item
- **Progress %:** XX%
```

Related: [[Completed Phases]] · [[Lessons Learned]] · [[Current Project State]]

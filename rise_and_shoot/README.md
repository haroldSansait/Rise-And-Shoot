# Rise and Shoot

**Genre:** 2D Top-Down Dungeon Shooter (*Soul Knight*-inspired)  
**Tech Stack:** Python 3 + `pygame` (standard library only at runtime)

Begin as a wandering spirit in the **Sanctuary Lobby**, possess one of three unique defenders (**Harold**, **MJ**, or **Bai**), step through the Sector Portal, and battle waves of humanoid Jaredians across five chambers to unlock and overthrow the **Jaredian General**.

---

## How to Run

1. Make sure Python 3 and `pygame` (or `pygame-ce`) are installed:
   ```bash
   pip install pygame
   ```
2. Run from inside the `rise_and_shoot/` directory:
   ```bash
   cd rise_and_shoot
   python main.py
   ```

*(Offline asset & audio bakers live in `tools/generate_assets.py` and `tools/import_sfx.py` and are never imported at runtime.)*

---

## Controls

| Action | Keys / Input |
| :--- | :--- |
| Move (8-way) | `WASD` or `Arrow Keys` |
| Auto-Aim Fire / Melee Swing | `Space` (hold or tap) |
| Manual Aim Fire / Melee Swing | Left Mouse Click |
| Switch Weapon (Slot 1 / Slot 2) | `Q`, Right Mouse Click, or Mouse Wheel |
| Activate Signature Ability | `E` or `Left Shift` |
| Possess Vessel (in Sanctuary Lobby) | `E`, `Enter`, or Left Click near Vessel |
| Eject Back to Ghost (in Lobby) | `G` |
| Return to Lobby (from Level Select) | `L` or click `[L] CHANGE VESSEL` |
| Toggle Fullscreen (3:2 Letterboxed) | `F11` or `Alt+Enter` (window is also resizable) |
| Menu Navigation & Confirm | `Arrow Keys` / `WASD` + `Enter` (or Mouse) |
| Pause / Resume / Back | `Esc` |
| Toggle Sound Mute | `M` |

---

## Playable Roster (Sanctuary Lobby Vessels)

| Character | Eye Glow | Slot 1 Weapon | Slot 2 Weapon | Signature Ability (`E` / `Shift`) |
| :--- | :--- | :--- | :--- | :--- |
| **Harold** | Amber-Gold | **Pistol** — crisp, zero-spread sidearm (`0.22s`, `1` dmg) | **AK-47** — high-rate automatic rifle (`0.11s`, `1` dmg, `±7°` spread) | **NPA Call** (`12s` CD, `9s`) — summons **3 Red-Bandana Soldiers** carrying randomized weapons (`Pistol`, `AK-47`, or `Scatter Shotgun`) |
| **MJ** | Ice-Cyan | **Vandal** — high-impact precision rifle (`0.24s`, `2` dmg) | **Karambit** — wide cyan melee slash (`0.26s`, `2` dmg) that **destroys incoming enemy bullets** | **Jett** (`11s` CD, `7.5s`) — summons **Jett**, who wind-dashes across the arena firing bursts of piercing cyan **Blade Storm kunai** (`2` dmg each) |
| **Bai** | Fiery-Orange | **Bisaya Gun (M16)** — tight 3-round burst assault rifle (`0.42s` cycle, `3x1` dmg) | **Hands Melee** — rapid knockback fist combo (`0.22s`, `2` dmg) that **deflects incoming enemy bullets** | **Kanlaon** (`13s` CD, `7.5s`) — summons an erupting **Mt. Kanlaon** volcano that rains flaming AoE meteors (`3` dmg, player-safe) |

---

## Campaign Overview (5 Levels + Final Boss)

All five chambers run through a single reusable `Level` engine (`scenes/level.py`) driven by `LEVEL_CONFIGS` in `core/settings.py`. Clearing a level's Exit Portal unlocks the next level in `Level Select`:

1. **Level 1 — Outpost Entry:** Open arena introducing movement, auto-aim / manual aim, weapon switching, abilities, and melee Jaredian Scouts.
2. **Level 2 — Barricade Hall:** Introduces solid cover crates that block projectiles and ranged Jaredian Troopers.
3. **Level 3 — Patrol Corridor:** Adds patrolling Jaredian Guards with proximity aggro inside structured lanes.
4. **Level 4 — Hazard Vault:** Introduces `dt`-timed floor spike traps (`Safe -> Amber Telegraph -> Active`).
5. **Level 5 — Command Gate:** Multi-wave gauntlet combining cover, hazards, ranged enemies, and charging Jaredian Brutes. Clearing Level 5 unlocks the Final Boss.
6. **Final Boss — Jaredian General:** 3-phase boss encounter in a symmetrical command chamber with a top `pygame.draw.rect` health bar, Phase 2 enraged palette shift, and Phase 3 combined attack patterns with white hit-flash feedback.

---

## Project Structure

```text
rise_and_shoot/
├── main.py                    # Thin entry point, window/fullscreen loop, state router
├── README.md                  # Setup, controls, roster, campaign & architecture summary
├── core/
│   ├── __init__.py
│   ├── settings.py            # Constants, palettes, weapon/ability/enemy stats, LEVEL_CONFIGS, LOBBY_GRID
│   ├── assets.py              # AssetManager, SpriteAnimator, root-relative SFX & sprite loader
│   └── progression.py         # ProgressionState (canonical Level Lock Rule)
├── entities/
│   ├── __init__.py
│   ├── player.py              # Player movement, collision, 2-slot weapons, auto-aim/mouse-aim, melee
│   ├── enemies.py             # Enemy (Scout, Trooper, Guard, Brute) & JaredianGeneral
│   ├── abilities.py           # AbilityManager (NPA Call, Jett, Kanlaon summons & meteors)
│   └── world_objects.py       # Bullet, FloorTrap, ExitPortal, OneShotVFX
├── scenes/
│   ├── __init__.py
│   ├── menu.py                # MainMenu & LevelSelect
│   ├── lobby.py               # Interactive Ghost-possession Sanctuary Lobby
│   ├── level.py               # Single reusable Level engine for Levels 1–5
│   └── boss.py                # BossFight arena controller
├── ui/
│   ├── __init__.py
│   ├── widgets.py             # Shared beveled panels, arcade buttons, HUD plates, crosshair
│   └── screens.py             # PauseScreen, GameOverScreen, VictoryScreen
├── assets/                    # Sprites, tiles, VFX, SFX, and CREDITS.txt
└── tools/                     # Offline dev scripts only (never imported at runtime)
```

---

## Asset Credits

All sprite sheets, weapon sprites, summons, dungeon/lobby tilesets, and VFX are original team pixel art baked via `tools/generate_assets.py`. All 25 SFX are imported and trimmed into `assets/sfx/` via `tools/import_sfx.py`. See `assets/CREDITS.txt` for the complete asset register.

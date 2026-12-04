# Rise and Shoot

**Genre:** 2D Top-Down Dungeon Shooter (*Soul Knight*-inspired)  
**Tech Stack:** Python 3 + `pygame` (standard library only at runtime)

Begin as a wandering spirit in the **Sanctuary Lobby**, possess one of four unique defenders (**Harold**, **MJ**, **Bai**, or **Dale**), step through the Sector Portal, and battle waves of humanoid Jaredians across five extended scrolling chambers to unlock and overthrow the **Jaredian General** and claim **Jared's Mask**.

---

## How to Run

### Option 1 — Standalone Executable (Windows)
- Double-click `RiseAndShoot.exe` (no Python installation required; allow ~3 seconds on first launch while audio initializes).

### Option 2 — Run from Python Source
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

## How to Play

- **Choose Your Vessel:** In the Sanctuary Lobby, walk up to Harold, MJ, Bai, or Dale, press `E` to possess them, and enter the glowing top portal.
- **Pre-Combat Tutorial (Level 1):** Practice movement, shooting, weapon swapping, abilities, crates, and barrels safely before Wave 1 spawns (press `Tab` anytime to skip).
- **Combat & Survival:** Your **Silver Shield** absorbs hits first and refills every new level, while **HP** carries over. Break wooden crates for `+2 HP` medkits and shoot red barrels for explosions. Dropping to `<= 40%` HP triggers a low-health pixel vignette, red pulse, and muffled audio.
- **Unlock & Advance:** Defeat all waves in a sector to open the glowing Exit Portal (follow the cyan-gold edge arrow if off-screen). Levels unlock in order (1 → 5), and the Final Boss unlocks only after clearing Level 5.

---

## Controls

| Action | Keys / Input |
| :--- | :--- |
| Move (8-way) | `WASD` or `Arrow Keys` |
| Auto-Aim Fire / Melee Swing | `Space` (hold or tap) |
| Manual Aim Fire / Melee Swing | Left Mouse Click |
| Switch Weapon (Slot 1 / Slot 2) | `Q`, Right Mouse Click, or Mouse Wheel |
| Activate Signature Ability | `E` or `Left Shift` (`Left Shift` also dashes during MJ's Jett) |
| Skip Level 1 Tutorial | `Tab` |
| Possess Vessel (in Sanctuary Lobby) | `E`, `Enter`, or Left Click near Vessel |
| Eject Back to Ghost (in Lobby) | `G` |
| Return to Lobby (from Level Select) | `L` or click `[L] CHANGE VESSEL` |
| Toggle Fullscreen (3:2 Letterboxed) | `F11` or `Alt+Enter` (window is also resizable) |
| Menu Navigation & Confirm | `Arrow Keys` / `WASD` + `Enter` (or Mouse) |
| Pause / Resume / Back | `Esc` |
| Toggle Sound Mute | `M` |

---

## Playable Roster & Unique Stats (Sanctuary Lobby Vessels)

Each defender features unique **HP**, **Silver Shield** (absorbs damage first; does **not** regenerate mid-level, refills to full upon advancing to the next level while remaining **HP carries over** across consecutive levels), and **Move Speed**:

| Character | HP | Shield | Speed | Slot 1 Weapon | Slot 2 Weapon | Signature Ability (`E` / `Shift`) |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **Harold** *(Balanced Tactician)* | `10` | `5` | `230` | **Pistol** (`0.22s`, `1.5` dmg) | **AK-47** (`0.11s`, `1` dmg, `±7°` spread) | **Reinforcements** (`15s` CD, `6.5s`) — summons **3 Red-Bandana Soldiers** (`Pistol`, `AK-47`, or `Scatter Shotgun`) |
| **MJ** *(Agile Duelist)* | `8` | `5` | `265` | **Vandal** (`0.24s`, `2.5` dmg) | **Karambit** (`0.26s`, `2` dmg, **deflects bullets**) | **Jett** (`14s` CD, `6.5s`) — **3x Wind Dash** on `Left Shift` (`0.20s` i-frames) + piercing cyan **Jett kunai** (`0.25s`, `3` dmg, `2`-pierce) |
| **Bai** *(Heavy Brawler)* | `12` | `6` | `225` | **Bisaya Gun (M16)** (`0.36s`, 3-round burst) | **Hands Melee** (`0.22s`, `2` dmg, knockback + **deflects bullets**) | **Kanlaon** (`15s` CD, `6.0s`) — erupts **Mt. Kanlaon**, raining player-safe AoE meteors (`3` dmg) |
| **Dale** *(Stealth Ops)* | `8` | `4` | `255` | **Glock 17** (`0.18s`, `1.62` dmg) | **Sniper Rifle** (`0.75s`, `8.0` dmg, **pierces up to 3 enemies**) | **Dark Mode** (`14s` CD, `3.0s`) — **true stealth invisibility** (enemies lose aggro, **+10% weapon damage**) |

---

## Menus, Audio & HUD Features

- **Controls Screen** (accessible from both **Main Menu** and **Pause**): Grouped arcade keybinding reference for Movement & Combat, Sanctuary Lobby, and Menus & System.
- **Settings Screen** (accessible from both **Main Menu** and **Pause**): Live **Music Volume** & **SFX Volume** sliders (keyboard + mouse drag) and **Fullscreen `[ON/OFF]`** toggle synced with `F11`.
- **In-Game Credits Screen:** Displays the Development Team, Background Music (`CC0` / `CC-BY 3.0`), Sound Effects (`CC-BY 4.0`), and Gemini (Neon) procedural pixel-art credits.
- **Sanctuary Lobby Ability Cards:** Approaching any dormant vessel displays its HP/SHD/SPD bars, weapon loadout, and wrapped signature ability description (`ability_desc`).
- **Pre-Combat Level 1 Tutorial & Soft Portal Lighting:** Level 1 opens with a compact top-center 6-step `TutorialBanner` (enemies hold until the tutorial finishes or `[TAB]` skips), followed by a gold `"Sector Clear! Enter the Glowing Portal"` prompt once waves are cleared. Active portals in both the Sanctuary Lobby and cleared Levels 1–5 emit soft ambient cyan lighting (`portal_glow.png`), with a pulsing cyan-gold off-screen `PORTAL` arrow when off-camera.
- **Level Intro Badges & Low-Health Feedback:** Each sector and boss phase opens with an animated `LevelIntroBadge`, while dropping to `<= 40%` HP triggers a retro pixel-art vignette, one-time red pulse, and muffled BGM/SFX.
- **Smooth Looping BGM:** Non-blocking `dt`-driven fade-out/fade-in transitions between Menu/Lobby (`8bit Bossa`), Opening Cutscene (`Dark Ambience Loop`), Campaign Levels 1–5 (`Battle in the Winter`), Final Boss (`Blackmoor Colossus`), and Victory Cutscene (`Blackmoor Colossus — No Vocals`).
- **HUD & Navigation:** Stacked Crimson **HP Bar** + Metallic **Silver Shield Bar**, plus **Off-Screen Enemy, Boss & Portal Directional Arrows** along the playfield perimeter.

---

## Campaign Overview (5 Extended Scrolling Levels + Final Boss)

All five extended scrolling chambers run through a single reusable `Level` engine (`scenes/level.py`) with a smooth clamped 2D `Camera` (`core/camera.py`), animated industrial machineries, destructible crates (`+2 HP` medkit drop chance), and chain-reacting explosive barrels:

1. **Level 1 — Outpost Entry (`26x16`):** 2 waves (13 Scouts) introducing scrolling combat, crates, and explosive barrels.
2. **Level 2 — Barricade Hall (`28x18`):** 3 waves (17 Scouts & Troopers) across supply bays and cover clusters.
3. **Level 3 — Patrol Corridor (`30x18`):** 3 waves (22 Troopers & 2-round-burst Guards) patrolling structured lanes.
4. **Level 4 — Hazard Vault (`32x20`):** 4 waves (26 Scouts, Troopers & Guards) amidst timed floor spike traps.
5. **Level 5 — Command Gate (`34x20`):** 4 waves (32 mixed enemies including multiple charging Brutes). Clearing Level 5 unlocks the Final Boss.

Jaredian damage scales per level (`enemy_damage_mult`): L1 `1.0x`, L2 `1.1x`, L3 `1.2x`, L4 `1.35x`, L5 `1.5x` (projectile + contact/charge damage).
6. **Final Boss — Jaredian General (`24x16` Command Chamber):** Opens with an animated **Intro Cutscene** (`"What can you offer?"` -> `"It's time to rise and shine, my love."`), then battles across **3 phases**: Phase 1 **Human Form** (heavy 2-damage aimed Pistol) -> Phase 2 **Battle Mech** (dual shorter-fuse homing missiles, **3-pulse rotating circular energy orb barrages**, **Aerial Sky-Drop Missile Barrage**, and 1–2 minion reinforcements, max 3 alive; `0.35s` orb pulse spacing + `1.7s` recovery after each barrage) -> Phase 3 **Overdrive Mech** (+35% speed, +40% fire rate, a single **4-pulse rotating orb barrage** per cycle (`0.28s` pulse spacing, `1.7s` recovery), dual missiles, 5-missile aerial barrages, and 2-minion waves), plus his **"Groom"** heal & 15s DMG/SPD buff. Defeating him drops **Jared's Mask**, displayed on the Sanctuary Lobby Trophy Stand!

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
│   ├── camera.py              # Smooth clamped 2D scrolling Camera & world-space mouse conversion
│   └── progression.py         # ProgressionState (canonical Level Lock Rule & Jared's Mask trophy)
├── entities/
│   ├── __init__.py
│   ├── player.py              # Player movement, collision, 2-slot weapons, auto-aim/mouse-aim, melee
│   ├── enemies.py             # Enemy (Scout, Trooper, Guard, Brute) & JaredianGeneral
│   ├── abilities.py           # AbilityManager (Reinforcements, Kanlaon summons & meteors)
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

## Development Team & Asset Credits

- **Development Team:** Vinz Avila, Dale Clarence Mago, Harold Kent Sansait, Mark Joseph Songcog
- **Background Music:** `8bit Bossa` by **Joth** (`CC0`), `Dark Ambience Loop` by **Iwan Gabovitch** (`CC-BY 3.0`), `Battle in the Winter` by **jobromedia** (`CC-BY 3.0`), `Blackmoor Colossus (Loop & No Vocals)` by **Matthew Pablo** (`CC-BY 3.0`)
- **Sound Effects (35 cues):** RPG Pixel SFX Pack by **Helton Yan** (`CC-BY 4.0`)
- **Sprites, Tiles & VFX:** Procedural 16-bit pixel art generated with **Gemini (Neon)** and baked offline via `tools/generate_assets.py` (`CC0`)

See `assets/CREDITS.txt` for the complete asset register.

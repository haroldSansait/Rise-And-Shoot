---
tags: [design, campaign, levels]
updated: 2026-11-30
---

# Five-Level Campaign

All five chambers run through **one single `Level` class** in `scenes/level.py`, differentiated solely by `LEVEL_CONFIGS` in `core/settings.py` ([[Data and Progression System]]). Every level is an **extended scrolling map** (smooth clamped camera, `core/camera.py`) filled with animated machinery, destructible crates (`+2 HP` medkit drops), and chain-detonating explosive barrels.

## Progression Table

| Level | Chamber Name | Map | New Mechanic Introduced | Waves / Enemies | `enemy_damage_mult` | Win Condition |
| :---: | :--- | :---: | :--- | :--- | :---: | :--- |
| **1** | **Outpost Entry** — *Breach the Outer Sector* | `26x16` | Scrolling camera, shooting, crates & red barrels | 2 waves — 13 Scouts (`6` + `7`) | `1.0x` | Defeat all Jaredians & enter Exit Portal |
| **2** | **Barricade Hall** — *Flank Through Supply Bays* | `28x18` | Destructibles + enemy ranged fire (Troopers) | 3 waves — 17 Scouts & Troopers | `1.1x` | Defeat all waves & enter Exit Portal |
| **3** | **Patrol Corridor** — *Outmaneuver Jaredian Guards* | `30x18` | Patrolling Guards with proximity aggro & 2-round bursts | 3 waves — 22 Troopers & Guards | `1.2x` | Defeat all waves & enter Exit Portal |
| **4** | **Hazard Vault** — *Navigate Traps & Reactor Core* | `32x20` | Timed floor spike traps (`2.0s / 0.6s / 1.2s`) | 4 waves — 26 Scouts, Troopers & Guards | `1.35x` | Survive hazards, defeat waves & enter Exit Portal |
| **5** | **Command Gate** — *Survive the Brute Gauntlet* | `34x20` | Charging Brutes + traps (`2.2s / 0.6s / 1.1s`) | 4 waves — 32 mixed enemies incl. up to 2 Brutes per wave | `1.5x` | Clear all waves & enter Exit Portal -> **Unlocks Jaredian General Boss** |

Enemy counts total `13, 17, 22, 26, 32` (sum of wave `count` fields in `LEVEL_CONFIGS`).

### Player Continuity Between Levels
- Clearing a level automatically starts the next (`Level 5` -> Boss Fight).
- **HP carries over**; the **Silver Shield refills to full** each level and never regenerates mid-level. Crate medkits (`+2 HP`) are the only heal.
- Starting from `Level Select`, `Retry`, or pause `Restart` begins at full HP.

---

## Room Clear & Exit Portal Flow
1. Portal tile (`E`) renders **Locked / Dormant** while enemies remain or waves are pending.
2. Each next wave is announced (`"WAVE 2 / 3 INCOMING!"`) and spawns after a `0.8s` red floor telegraph, away from the player (`MIN_SPAWN_CLEARANCE = 200 px`).
3. When the final enemy of the final wave dies:
   - Play `portal_open.wav`.
   - Portal switches to its animated **Active** state.
   - HUD banner displays `"SECTOR CLEAR — ENTER PORTAL!"`.
4. When the player touches the portal:
   - `progression.finish_level(current_level)` unlocks the next level (or the Boss after Level 5).
   - The next level / boss fight starts with carried HP.

## Level Design Guardrails
- Never spawn an enemy within `200 px` of the player spawn.
- Always leave at least a `2-tile` (`96 px`) lane between solid pillars so the player is never wedged.
- Show a crisp 1-line mechanic hint for the first `3.5s` of each level (`HINT_BANNER_DURATION`).
- Off-screen enemies are marked by directional chevrons on the playfield edge (`draw_offscreen_indicators()`), since maps are larger than the screen.

Related: [[Boss Fight Design]] · [[Difficulty and Progression Curve]] · [[Data and Progression System]]

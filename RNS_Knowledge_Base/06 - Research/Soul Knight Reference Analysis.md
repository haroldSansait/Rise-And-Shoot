---
tags: [research, soul-knight, game-design]
updated: 2026-11-30
---

# Soul Knight Reference Analysis

## What Makes *Soul Knight* Feel Great (Keep These!)
1. **Effortless Auto-Aim (Plus Optional Mouse Aim):** Locking onto the closest enemy frees the player to focus on dodging bullet patterns and weaving behind cover—and maps naturally to keyboard (`WASD`/`Arrows` + `Space`) or mouse (`Left Click`) in Pygame!
2. **Sanctuary Lobby Vessel Selection:** Floating as a Ghost and possessing one of 4 distinct defenders (**Harold**, **MJ**, **Bai**, **Dale**) before entering the Sector Portal mirrors *Soul Knight*'s iconic living-room character hub.
3. **High-Contrast Bullet Readability:** Dark dungeon floors paired with bright glowing orbs make dodging feel fair and skillful.
4. **Clear Enemy Archetypes:** Melee rusher (`Scout`), ranged gunner (`Trooper`), patrol flanker (`Guard`), telegraphed charger (`Brute`), and multi-phase bullet-hell commander (`Jaredian General`).
5. **HP + Non-Regenerating Silver Shield:** Shield absorbs damage first and refills between levels while HP carries over—rewarding clean dodging without tedious mid-level stalling.

## Scope Discipline (2-Week Build Boundaries)
| *Soul Knight* Feature | Rise and Shoot Decision | Reason |
| :--- | :--- | :--- |
| Procedural multi-room floors | **Scoped** -> 5 hand-crafted extended scrolling chambers (`26x16` to `34x20`) | Keeps `scenes/level.py` clean, deterministic, and aligned with the 5-level rubric |
| 100+ weapons & energy bar | **Scoped** -> 2 fixed weapon slots + 1 signature ability per vessel (infinite ammo) | Gives distinct playstyles without inventory/loot UI bloat |
| Regenerating Armor + Coins | **Scoped** -> Silver Shield refills per level (no mid-level regen), HP carries over, crate medkits (`+2 HP`) | Clear attrition curve and clean HUD without shop/coin systems |
| Online multiplayer | **Cut** -> Single-player campaign + Ghost Lobby | Keeps scope focused and bug-free |

Related: [[Combat Mechanics]] · [[Five-Level Campaign]] · [[Visual References]]

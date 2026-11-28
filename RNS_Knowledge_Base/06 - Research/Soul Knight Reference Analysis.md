---
tags: [research, soul-knight, game-design]
updated: 2026-11-28
---

# Soul Knight Reference Analysis

## What Makes *Soul Knight* Feel Great (Keep These!)
1. **Effortless Auto-Aim:** Locking onto the closest enemy frees the player to focus on dodging bullet patterns and weaving behind cover—and maps naturally to pure keyboard controls (`WASD`/`Arrows` + `Space`) in Pygame!
2. **Single-Room Combat Rhythm:** Entering a chamber, fighting clear enemy waves behind pillars/crates, and watching the glowing exit portal activate gives an instantly satisfying gameplay loop.
3. **High-Contrast Bullet Readability:** Dark dungeon floors paired with bright glowing orbs make dodging feel fair and skillful.
4. **Clear Enemy Archetypes:** Melee rusher (`Scout`), ranged gunner (`Trooper`), patrol flanker (`Guard`), telegraphed charger (`Brute`), and multi-phase bullet-hell commander (`Jaredian General`).

## What We Deliberately Cut (2-Week Scope Discipline)
| *Soul Knight* Feature | Rise and Shoot Decision | Reason |
| :--- | :--- | :--- |
| Procedural multi-room floors | **Cut** -> 5 hand-crafted single-screen chambers | Matches 5-level rubric & keeps `level.py` clean and bug-free |
| 100+ weapons & energy bar | **Cut** -> 1 responsive pulse blaster (infinite ammo) | Eliminates inventory/loot UI bloat |
| Separate HP + regenerating Armor | **Cut** -> Single Hearts/Lives pool + i-frames | Matches rubric "losing all lives -> Game Over" cleanly |
| Multiple hero classes | **Cut** -> 1 polished Hero Defender | Focuses art time on crisp 4-row sprite animations |

Related: [[Combat Mechanics]] · [[Five-Level Campaign]] · [[Visual References]]

---
tags: [design, enemies, jaredians, roster]
updated: 2026-11-28
---

# Enemy Roster — Hero & Jaredian Forces

All characters share a cohesive humanoid pixel-art silhouette so the player can identify threat types in under half a second by **silhouette + accent color + weapon**.

## Playable Hero
| Unit | Role | HP / Lives | Speed | Weapon | Visual Identity |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **Defender (Hero)** | Player | 5 Hearts | `240 px/s` | Auto-aim Pulse Blaster | Cobalt-blue armor, glowing cyan visor, bright scarf/cape accent |

---

## Jaredian Invader Tiers (Levels 1–5)

| Enemy | First Seen | HP | Speed | Behavior / AI | Visual Silhouette & Palette |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Jaredian Scout** | Level 1 | 2 | `95 px/s` | Slow direct chase toward player; contact damage only. | Compact humanoid invader, slate armor, neon-lime visor, light baton/claws |
| **Jaredian Trooper** | Level 2 | 3 | `80 px/s` | Keeps mid-range distance (`200–300 px`), pauses briefly (telegraph), fires single crimson plasma bolt. | Medium armor, crimson shoulder pads & visor, plasma rifle |
| **Jaredian Guard** | Level 3 | 4 | `110 px/s` (patrol) / `145 px/s` (chase) | Patrols waypoints back and forth; switches to aggressive chase + short burst when player enters detection radius (`220 px`). | Tall helm crest, amber/orange visor, shield-arm silhouette |
| **Jaredian Brute** | Level 5 (and late Lv 4 optional) | 7 | `75 px/s` walk / `340 px/s` dash | Heavy charger: stops for `0.65s` (flashes amber telegraph line), then dashes fast along locked vector until hitting wall/cover. | Broad bulky torso (`24x24` or `32x32` native cell), heavy dark-violet/crimson plating |

---

## Final Boss

| Unit | First Seen | HP | Size | Behavior / AI | Visual Identity |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Jaredian General** | Boss Chamber (post-Lv 5) | 60 (tunable) | `48x48` native (`144x144` display at 3x) or `32x32` at 3x (`96x96`) | 3-phase bullet-hell & tactical arena commander — see [[Boss Fight Design]]. | Commanding horned/crested general armor, flowing commander cape, dual energy cannons; shifts palette in Phase 2 (`crimson -> blazing gold/magenta`), flashes pure white on hit |

## Sprite Sheet Coverage Requirements
Every unit above requires these minimum animation rows (see [[Sprite Sheet Packing and Slicing Standards]]):
- **Row 0:** `idle` (2–4 frames)
- **Row 1:** `walk` (4 frames)
- **Row 2:** `attack` / `telegraph` (2–4 frames)
- **Row 3:** `hit` / `death` (2–4 frames)

Related: [[Combat Mechanics]] · [[Five-Level Campaign]] · [[Boss Fight Design]] · [[Art Direction]]

---
tags: [design, enemies, roster, characters]
updated: 2026-11-30
---

# Enemy Roster

All stats below mirror `core/settings.py` (`CHARACTER_CONFIGS`, `ENEMY_STATS`, `BOSS_STATS`). For full playable weapon / ability numbers see [[Combat Mechanics]].

## Playable Vessels (Sanctuary Lobby)

| Character | HP | Shield | Speed | Weapons | Signature Ability | Accent / Silhouette |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **Harold** (Balanced Tactician) | `10` | `5` | `230` | Pistol (`1.5` dmg) + AK-47 | Reinforcements (`6.5s` / `15s` CD) | Amber-gold eyes |
| **MJ** (Agile Duelist) | `8` | `5` | `265` | Vandal (`2.5` dmg) + Karambit | Jett (`6.5s` / `14s` CD, 3x Dash + Kunai) | Ice-cyan eyes |
| **Bai** (Heavy Brawler) | `12` | `6` | `225` | Bisaya Gun M16 (`0.36s` burst cycle) + Hands | Kanlaon (`6.0s` / `15s` CD, `0.65s` meteor interval) | Fiery-orange eyes |
| **Dale** (Stealth Ops) | `8` | `4` | `255` | Glock 17 (`1.8` dmg) + Sniper Rifle (`8.5` dmg, `3`-pierce) | Dark Mode (`3.0s` / `14s` CD, stealth + `1.1x` dmg) | Neon-violet eyes |

Each vessel sits dormant on a Lobby pedestal until the Ghost possesses it (`dormant` -> `eyes_ignite` -> `idle`).

---

## Jaredian Invader Tiers (Levels 1–5)

Base values; each level multiplies damage by `enemy_damage_mult` (`1.0`, `1.1`, `1.2`, `1.35`, `1.5`).

| Enemy | First Seen | HP | Speed | Base Damage | Behavior / AI | Hitbox |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| **Jaredian Scout** | Level 1 | `5` | `115 px/s` | `1` (contact) | Direct chase toward the player; contact damage only. | `28x30` |
| **Jaredian Trooper** | Level 2 | `7` | `88 px/s` | `1` (shot) | Keeps `185–295 px` range, `0.28s` telegraph, fires a bolt (`295 px/s`) every `1.35s`. | `28x32` |
| **Jaredian Guard** | Level 3 | `10` | `118 px/s` patrol / `162 px/s` chase | `1` (shot) | Patrols lanes; inside `265 px` it chases and fires `2`-round bursts (`0.14s` apart, `310 px/s`) every `1.30s`. | `30x34` |
| **Jaredian Brute** | Level 5 | `16` | `82 px/s` walk / `375 px/s` dash | `2` (charge) | Within `400 px`: `0.60s` amber telegraph, `0.55s` dash along a locked vector, `1.85s` dash cooldown. | `44x48` |

All Jaredians **lose aggro and wander confused** while Dale is invisible in Dark Mode.

### Damage by Level (`round(base * mult, 1)`)
| Level | Mult | Scout / Trooper / Guard | Brute charge |
| :---: | :---: | :---: | :---: |
| 1 | `1.0x` | `1.0` | `2.0` |
| 2 | `1.1x` | `1.1` | `2.2` |
| 3 | `1.2x` | `1.2` | `2.4` |
| 4 | `1.35x` | `1.4` | `2.7` |
| 5 | `1.5x` | `1.5` | `3.0` |

---

## Final Boss

| Unit | First Seen | HP | Behavior / AI | Visual Identity |
| :--- | :---: | :---: | :--- | :--- |
| **Jaredian General** | Boss Chamber (after Level 5) | `220` | 3-phase commander: Phase 1 Human Form (heavy `2`-dmg aimed pistol) -> Phase 2 Open-Cockpit Battle Mech -> Phase 3 Overdrive Mech; `Groom` heal/buff, minion reinforcements (cap `3`), Aerial Sky-Drop Barrage — see [[Boss Fight Design]]. | Human sprite `32x32` cells (`jared_human_sheet.png`); Mech phases `48x48` cells (`jaredian_general_p2.png` / `p3.png`); intro portrait `64x64` cells; flashes white on hit. |

## Sprite Sheet Coverage Requirements
Standard Jaredians use 4 animation rows (see [[Sprite Sheet Packing and Slicing Standards]]):
- **Row 0:** `idle` (4 frames)
- **Row 1:** `walk` (4 frames)
- **Row 2:** `attack` / telegraph (4 frames)
- **Row 3:** `hit` (2 frames) / `death` (4 frames)

Playable vessels use a 6-row sheet (`dormant`, `eyes_ignite`, `idle`, `walk`, `attack`, and `ability` / `hit` / `death` sharing row 5).

Related: [[Combat Mechanics]] · [[Five-Level Campaign]] · [[Boss Fight Design]] · [[Art Direction]]

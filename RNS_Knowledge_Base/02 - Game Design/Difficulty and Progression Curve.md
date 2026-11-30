---
tags: [design, balancing, tuning]
updated: 2026-11-30
---

# Difficulty and Progression Curve

All balance numbers live in `core/settings.py` so the team can tune gameplay in seconds during peer playtesting without touching logic files.

## Tuning Levers (all data-driven)
| Lever | Where | Notes |
| :--- | :--- | :--- |
| Enemy HP / speed / damage | `ENEMY_STATS` | Scout `5 HP`, Trooper `7`, Guard `10`, Brute `16` |
| **Per-level enemy damage** | `LEVEL_CONFIGS[n]["enemy_damage_mult"]` | `1.0, 1.1, 1.2, 1.35, 1.5` |
| Waves & counts | `LEVEL_CONFIGS[n]["waves"]` | `13, 17, 22, 26, 32` enemies |
| Hazard timing | `LEVEL_CONFIGS[n]["trap_cycle"]` | L4 `2.0 / 0.6 / 1.2s`, L5 `2.2 / 0.6 / 1.1s` |
| Vessel survivability | `CHARACTER_CONFIGS` | HP `8–12`, Shield `4–6`, Speed `225–265` |
| Weapon / ability power | `WEAPON_CONFIGS`, `ABILITY_CONFIGS` | See [[Combat Mechanics]] |
| Boss pressure | `BOSS_STATS` | Phase cadence, orb spacing, recovery, minion cap |

## Progression Scaling Table

| Level | Map | Waves | Total Enemies | Enemy Mix | Enemy Dmg Mult | Hazards | Expected Feel |
| :---: | :---: | :---: | :---: | :--- | :---: | :--- | :--- |
| 1 | `26x16` | 2 | 13 | Scouts | `1.0x` | None | Instant empowerment, teaches scrolling & props |
| 2 | `28x18` | 3 | 17 | Scouts, Troopers | `1.1x` | None | Introduces cover, destructibles, dodging shots |
| 3 | `30x18` | 3 | 22 | Troopers, Guards | `1.2x` | None | Tighter positioning, burst-firing patrols |
| 4 | `32x20` | 4 | 26 | Scouts, Troopers, Guards | `1.35x` | `2.0s / 0.6s / 1.2s` spikes | Spatial awareness + floor timing |
| 5 | `34x20` | 4 | 32 | Scouts, Troopers, Guards, Brutes | `1.5x` | `2.2s / 0.6s / 1.1s` spikes | High-energy climax gauntlet |
| Boss | `24x16` | 3 phases | General `220 HP` | + `1–2` (P2) / `2` (P3) minions, max `3` alive | base | — | Pattern-reading finale |

## Survivability Model
- Damage drains the **Silver Shield** first, then HP. The Shield never regenerates mid-level but **refills each level**; **HP carries over**, so attrition across Levels 1–5 matters going into the boss.
- Because enemy damage scales (up to `1.5x`, Brute charge `3.0`), a high-HP vessel (Bai `12 HP / 6 SHD`) absorbs more mistakes while glass-cannon vessels (MJ / Dale `8 HP`) trade survivability for speed or stealth.
- Medkits (`+2 HP`, `22%` per broken crate) are the only mid-level healing.

## Vessel Balance Notes (post-balance pass)
- **Harold:** Pistol `1.5` dmg for precision beside the AK-47; Reinforcements (`6.5s` active / `15s` CD).
- **MJ:** Vandal buffed (`2.5` dmg / `0.24s` CD); Jett reworked to `6.5s` self-empowerment (`14s` CD, 3x `Left Shift` Wind Dash + `3.0`-dmg piercing kunai at `0.25s` interval).
- **Bai:** speed `225`, faster M16 cycle (`0.36s`), Kanlaon `6.0s` / `15s` CD with slower meteors (`0.65s`).
- **Dale:** Glock 17 tuned (`1.62` dmg / `0.18s` CD, `9.0` DPS) and Sniper Rifle tuned (`8.0` dmg / `0.75s` CD) for Boss DPS; Dark Mode `3.0s` / `14s` CD (stealth + `1.1x` dmg intact).

## Boss Fairness Levers
- Orb barrage pulse spacing: `0.35s` (P2), `0.28s` (P3); Phase 3 fires one barrage per cycle.
- `1.7s` recovery pause after every barrage before the next attack.
- Minion cap `3`; summons `1–2` (P2) and `2` (P3).

Related: [[Five-Level Campaign]] · [[Enemy Roster]] · [[Boss Fight Design]] · [[Known Issues]]

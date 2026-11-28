---
tags: [design, balancing, tuning]
updated: 2026-11-28
---

# Difficulty and Progression Curve

All balance numbers live in `settings.py` so the team can tune gameplay in seconds during peer playtesting without touching logic files.

## Tuning Targets
- **Target Run Length (Levels 1–5 + Boss):** ~4 to 6 minutes for a skilled player (fits cleanly inside the 3–5 min video demonstration and 5 min live demo).
- **Per-Level Clear Time:** 30–60 seconds.
- **Boss Fight Duration:** 45–75 seconds (around `60 HP` at `~4.5` shots/sec max DPS, accounting for dodging and cover).

## Progression Scaling Table

| Level | Waves | Total Enemies | Enemy Bullet Speed | Hazard Cycle (`Safe / Warn / Active`) | Expected Feel |
| :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | 1 | 5 Scouts | N/A | None | Instant empowerment, teaches auto-aim |
| 2 | 2 | 4 Scouts, 3 Troopers | `230 px/s` | None | Introduces cover & dodging shots |
| 3 | 2 | 3 Guards, 4 Troopers | `250 px/s` | None | Tighter positioning, flanking patrols |
| 4 | 2 | 4 Guards, 4 Troopers | `265 px/s` | `2.2s / 0.6s / 1.2s` | Spatial awareness + floor timing |
| 5 | 3 | 3 Scouts, 4 Troopers, 3 Guards, 2 Brutes | `280 px/s` | `2.0s / 0.6s / 1.2s` | High-energy climax gauntlet |
| Boss | 3 Phases | 1 General (+ up to 2 Scouts in P2) | `260–330 px/s` | None (4 cover pillars) | Memorable bullet-hell finale |

## Playtest Adjustment Knobs (`settings.py`)
- If testers die too fast on Level 2+: increase `PLAYER_LIVES` from `5` to `6`, or raise `PLAYER_IFRAMES` from `1.0s` to `1.25s`.
- If Level 5 drags too long: lower `BRUTE_HP` from `7` to `5` or reduce Wave 3 count.
- If Boss Phase 3 feels unfair: increase gap between Phase 3 attacks from `1.0s` to `1.25s` and widen radial bullet spacing.

Related: [[Five-Level Campaign]] · [[Boss Fight Design]] · [[Testing and Code Analysis Checklist]]

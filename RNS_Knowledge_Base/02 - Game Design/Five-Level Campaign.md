---
tags: [design, campaign, levels]
updated: 2026-11-28
---

# Five-Level Campaign

All five chambers run through **one single `Level` class** in `level.py`, differentiated solely by `LEVEL_CONFIGS` in `settings.py` ([[Data and Progression System]]).

## Progression Table

| Level | Chamber Name | New Mechanic Introduced | Active Enemies | Difficulty Escalation | Win Condition |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Outpost Entry** | Basic movement, auto-aim shooting, slow melee chase | Jaredian Scouts (4–5) | Wide open arena, generous spacing, no enemy projectiles | Defeat all Jaredians & step into Exit Portal |
| **2** | **Barricade Hall** | Solid crates/pillars (cover) + enemy ranged fire | Scouts + Jaredian Troopers | Adds cover layout; Troopers shoot back from across the room | Defeat all waves & enter Exit Portal |
| **3** | **Patrol Corridor** | Patrolling enemies with proximity aggro | Guards + Troopers | Narrower corridors formed by walls/pillars; faster patrol speed | Defeat all waves & enter Exit Portal |
| **4** | **Hazard Vault** | Timed floor traps (`dt` Safe -> Telegraph -> Active) | Troopers + Guards | Player must dodge timed floor spikes/lasers while returning fire | Survive hazards, defeat waves & enter Exit Portal |
| **5** | **Command Gate** | Multi-wave gauntlet + charging Brutes | Scouts, Troopers, Guards, Jaredian Brutes (2–3 waves) | Combines cover, floor hazards, ranged fire, patrols, and fast chargers | Clear all waves & enter Exit Portal -> **Unlocks Jaredian General Boss** |

---

## Room Clear & Exit Portal Flow
1. Portal tile (`E`) renders as **Locked / Dormant** (dim grey-blue stone ring) while `len(enemies) > 0` or pending waves remain.
2. When the final enemy of the final wave dies:
   - Play `portal_open.wav`.
   - Portal switches to its animated swirling cyan/gold **Active** state.
   - Top HUD banner displays `"SECTOR CLEAR — ENTER PORTAL!"`.
3. When `player.rect.colliderect(portal.rect)` is True:
   - Call `progression.finish_level(current_level)`.
   - Advance smoothly to the next level (or to `Boss Fight` / `Level Select` after Level 5).

## Level Design Guardrails
- Never spawn an enemy directly on top of `P` (keep minimum `180 px` spawn clearance).
- Always leave at least a `2-tile` (`96 px`) lane between solid pillars so the player never gets unfairly wedged.
- Show a crisp 1-line mechanic callout for the first `3.5s` of each level so players learn by doing rather than reading a wall of text.

Related: [[Boss Fight Design]] · [[Difficulty and Progression Curve]] · [[Data and Progression System]]

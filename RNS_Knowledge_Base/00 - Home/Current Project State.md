---
tags: [home, status]
updated: 2026-11-28
---

# Current Project State

**Last Updated:** 2026-11-28
**Current Phase:** Transitioning from Week 1 (Design & Plan) -> Week 2 (Build & Analyze)
**Master Workflow:** [[Rise and Shoot Knowledge Base and Prompt Workflow]]

## Completed So Far
- [x] Selected genre: Top-Down Dungeon Shooter (*Soul Knight*-inspired) — see [[Soul Knight Reference Analysis]].
- [x] Locked game identity: **Rise and Shoot**, enemies = **Jaredians** (`Scout`, `Trooper`, `Guard`, `Brute`), final boss = **Jaredian General**.
- [x] Drafted and exported the Game Design Document PDF covering 5 progressive levels and 3 boss phases.
- [x] Installed and verified Python + Pygame inside **Antigravity IDE**.
- [x] Initialized the `RNS_Knowledge_Base` Obsidian vault as canonical documentation.

## Immediate Next Actions (Build Order)
1. **Scaffold project folder** matching [[Script Architecture]] (`main.py`, `settings.py`, `menu.py`, `level.py`, `boss.py`, `screens.py`, `assets/`, `tools/`).
2. **Generate initial pixel-art assets** using [[Neon Pipeline Hub]] (`tools/generate_assets.py`) for Hero, 4 Jaredian tiers, Jaredian General, dungeon tiles, crates/pillars, spikes, bullets, and portal.
3. **Implement core loop + Main Menu + Level Select locks** (20% progress milestone).
4. **Implement Pause, Game Over, Victory overlays** (10% progress milestone -> 30% total).
5. **Implement reusable `level.py` + Level 1** (38% total), then populate Levels 2–5 data configs in `settings.py` (70% total).
6. **Implement `boss.py`** for the 3-phase Jaredian General fight (85% total).
7. **Wire full sprite animations, SFX, `CREDITS.txt`, and `README.md`** (100%).

## Current Blockers
- None yet. Track any emerging bugs in [[Known Issues]].

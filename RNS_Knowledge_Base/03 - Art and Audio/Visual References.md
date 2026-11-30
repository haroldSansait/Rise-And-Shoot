---
tags: [art, references, soul-knight]
updated: 2026-11-30
---

# Visual References & Style Targets

## *Soul Knight* Style Breakdown (Target Look & Feel)
- **Chunky Chibi/Tactical Proportions:** Slightly oversized heads/helmets make visor & eye colors (Harold amber, MJ cyan, Bai orange, Dale violet vs Jaredian lime/crimson/amber/violet) readable at `24x24` native resolution (`2x` -> `48x48`).
- **Camera Framing:** Extended scrolling chambers (`26x16` to `34x20`, plus `24x16` Boss Chamber) framed by dark outer walls and tracked by a smooth clamped 2D camera (`core/camera.py`), plus the `20x12` Sanctuary Lobby.
- **High-Contrast Combat Readability:** Dark desaturated stone/metal tiles (`#252A3A`) keep glowing plasma bolts, white-core enemy orbs, and telegraph lines unmistakable even during intense boss phases.

## Key Entity Visual Targets
- **Playable Vessels (`Harold`, `MJ`, `Bai`, `Dale`):** Distinct silhouettes and eye/visor accents; dormant dark-eyed pose in Lobby that ignites when possessed by the **Ghost**.
- **Jaredian Scouts / Troopers / Guards / Brutes:** Cohesive dark-slate invader faction separated clearly by scale (`24x24` vs `32x32` Brute) and visor/trim color (`#7CFF5B`, `#FF3B5C`, `#FFB020`, `#B832FF`).
- **Jaredian General (Boss):** Transitions visually across 3 forms — Human Form (`jared_human_sheet.png`, `32x32`) -> Open-Cockpit Battle Mech (`jaredian_general_p2.png`, `48x48`) -> Overdrive Mech (`jaredian_general_p3.png`, `48x48`), plus `64x64` animated Intro Cutscene portrait and `24x24` `Jared's Mask` trophy drop.

Related: [[Art Direction]] · [[Soul Knight Reference Analysis]] · [[Neon Pipeline Hub]]

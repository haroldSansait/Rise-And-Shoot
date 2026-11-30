---
tags: [roadmap, stretch-goals]
updated: 2026-11-30
---

# Future Implementations (Post-Core Stretch Goals)

> **Rule:** Core rubric requirements are 100% complete. Only consider items below if desired **after** final submission (respecting the **Dec 8 Feature Freeze**).

## Completed Stretch Upgrades (Already Shipped!)
- [x] **Multiple Playable Vessels:** 4 distinct characters (`Harold`, `MJ`, `Bai`, `Dale`) selectable via Ghost possession in the **Sanctuary Lobby**.
- [x] **Extended Scrolling Maps & Interactive Props:** Smooth clamped `Camera`, animated machinery, destructible crates with **`+2 HP` medkit drops**, and chain-detonating explosive barrels.
- [x] **Silver Shield & HP Carry-Over:** Non-regenerating Silver Shield (refills per level) with HP carry-over across consecutive levels.
- [x] **In-Game Credits, Settings & Controls Screens:** Scrollable `CreditsScreen`, live `SettingsScreen` (BGM/SFX sliders + fullscreen), and `ControlsScreen`.
- [x] **Looping BGM with Smooth Fades:** 3 licensed tracks (`8bit Bossa`, `Battle in the winter`, `Orbital Colossus_0`) with non-blocking `dt` crossfades.

## Potential Post-Submission Enhancements
- **Persistent Unlock Save:** Optional JSON save file in local folder (kept session-only for now to match instructor lock-testing flow).
- **Module Splitting (Tech Debt):** Split larger files (`entities/enemies.py`, `scenes/boss.py`, `ui/screens.py`) below 400 lines per module.
- **Extra Sector / Endless Mode:** Additional post-Boss endless arena wave mode.

## Explicitly Cut (Out of Scope)
- Procedural multi-room dungeon generation
- Weapon shops, coin economy, or energy bars
- Online multiplayer or leaderboards

Related: [[Soul Knight Reference Analysis]] · [[Project Timeline and Milestones]]

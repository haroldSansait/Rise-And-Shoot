---
tags: [history, milestones]
updated: 2026-11-30
---

# Completed Phases

- [x] **Phase 0 — Project Concept & Design Document (Nov 27, 2026):** Locked genre, pitch, 5-level progression, Jaredian General 3-phase boss design, and technical architecture.
- [x] **Phase 0.5 — Toolchain & Knowledge Base Setup (Nov 28, 2026):** Configured Python + Pygame in Antigravity IDE and built `RNS_Knowledge_Base` Obsidian vault.
- [x] **Phase 1 — Project Scaffold, Package Refactor & Pixel-Art Asset Generation:** Built modular `core/`, `ui/`, `entities/`, `scenes/`, `main.py` architecture and generated all sprite sheets, tilesets, props, and VFX via `tools/generate_assets.py`.
- [x] **Phase 2 — Core State Machine, Main Menu, Sanctuary Lobby, Level Select Locks & Overlays:** Implemented `MainMenu`, `Lobby` (4 vessels + Ghost possession), `LevelSelect` lock rule, `PauseScreen`, `GameOverScreen`, `VictoryScreen`, `ControlsScreen`, `SettingsScreen`, and `CreditsScreen`.
- [x] **Phase 3 — Reusable `scenes/level.py` Engine, `core/camera.py` & Levels 1–5:** Implemented scrolling Levels 1–5 with destructibles, machinery, floor traps, Silver Shield / HP carry-over, and progressive `enemy_damage_mult` (`1.0x–1.5x`).
- [x] **Phase 4 — Jaredian General Boss Fight (`scenes/boss.py`):** Implemented Intro Cutscene, 3-phase encounter (Human Form -> Battle Mech -> Overdrive Mech), `Groom`, Aerial Sky-Drop Missile Barrage, minion cap (`3`), orb recovery (`1.7s`), and `Jared's Mask` loot drop.
- [x] **Phase 5 — Audio (35 SFX + 3 BGM Tracks), Licensing (`CREDITS.txt`) & Full Balance Pass:** Imported Helton Yan SFX (`CC-BY 4.0`), wired non-blocking `dt` BGM fades, completed `CREDITS.txt` and `README.md`, tuned all 4 characters and Boss pacing, and synced `RNS_Knowledge_Base/`.

Related: [[Project Timeline and Milestones]] · [[Implementation Logs]]

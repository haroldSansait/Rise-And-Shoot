---
tags: [home, dashboard, hub]
updated: 2026-11-30
---

# Rise and Shoot — Project Dashboard

> **Goal:** Deliver a complete, crash-free, 2D top-down dungeon shooter in **Python + Pygame** from Main Menu to the 3-phase **Jaredian General** boss fight by **Sunday, December 13, 2026**.

## Quick Links
| Area | Core Notes |
| :--- | :--- |
| **Status & Rules** | [[Current Project State]] · [[Mandatory Rules]] · [[Clean Code and Architecture Standards]] · [[AI Agents and Tools]] · [[Backup Procedures]] |
| **Architecture** | [[Script Architecture]] · [[Game Loop and State Machine]] · [[Data and Progression System]] |
| **Game Design** | [[Combat Mechanics]] · [[Enemy Roster]] · [[Five-Level Campaign]] · [[Boss Fight Design]] · [[Difficulty and Progression Curve]] |
| **Art & Audio** | [[Art Direction]] · [[Animation Standards]] · [[UI Design Standards]] · [[SFX Library]] · [[Visual References]] |
| **Neon Asset Pipeline** | [[Neon Pipeline Hub]] · [[Sprite and Texture Generation Workflow]] · [[Sprite Sheet Packing and Slicing Standards]] · [[2D VFX and Feedback Workflow]] · [[Asset Import, Licensing and CREDITS Pipeline]] |
| **QA & Roadmap** | [[Project Timeline and Milestones]] · [[Progress Scoring and Rubric]] · [[Testing and Code Analysis Checklist]] · [[Known Issues]] · [[Future Implementations]] |
| **Research & Logs** | [[Soul Knight Reference Analysis]] · [[Implementation Logs]] · [[Completed Phases]] · [[Lessons Learned]] · [[Archive Index]] |

---

## Development Team
- **Vinz Avila**
- **Dale Clarence Mago**
- **Harold Kent Sansait**
- **Mark Joseph Songcog**

---

## Live Progress Tracker (Course Scoring Weights)

| Feature | Weight | Status | Target Owner |
| :--- | :---: | :---: | :--- |
| Main Menu (`Start`, `Level Select`, `Controls`, `Settings`, `Credits`, `Quit`) + Sanctuary Lobby | 10% | **Complete (10%)** | Development Team |
| Level Select with Lock Rule (greyed-out locked levels + Boss gate) | 10% | **Complete (10%)** | Development Team |
| Levels 1 to 5 (8% each, single reusable `scenes/level.py` + `core/camera.py`) | 40% | **Complete (40%)** | Development Team |
| Final Boss Fight (Jaredian General: Cutscene, 3 phases, `Groom`, Aerial Barrage, Mask Drop) | 15% | **Complete (15%)** | Development Team |
| Pause (`Esc`), Game Over, Victory, Controls, Settings & Credits Screens | 10% | **Complete (10%)** | Development Team |
| Assets, Animations, 35 SFX, 3 BGM Tracks & `CREDITS.txt` | 10% | **Complete (10%)** | Development Team |
| Code Organization (`core/ui/entities/scenes/main.py`) & `README.md` | 5% | **Complete (5%)** | Development Team |
| **Total Calculated Progress** | **100%** | **100% Complete (Feature & Balance Build Verified)** | — |

---

## Key Deadlines
- **Fri, Nov 27:** Design Document finalized & project folder scaffolded.
- **Mon, Nov 30 – Fri, Dec 4:** Week 2 build sprint, instructor code analysis, and **Friday Progress Report (%)**.
- **Tue, Dec 8:** **Feature Freeze** — bug fixes, peer playtest, polish, and clean-copy ZIP test only.
- **Sun, Dec 13:** Final submission (ZIP, `README.md`, 3–5 min 1080p MP4 video demo, updated Design Doc, Asset Register, live demo).

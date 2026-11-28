---
tags: [roadmap, rubric, grading]
updated: 2026-11-28
---

# Progress Scoring & Grading Rubric

## Friday Progress Report Weights (Dec 4)

| Feature | Weight | Scoring Criterion |
| :--- | :---: | :--- |
| Main Menu (`Start`, `Level Select`, `Quit`) | **10%** | Every button responds cleanly to Arrow keys & Enter |
| Level Select with Lock Rule | **10%** | Locked levels look grey and cannot be chosen |
| Levels 1 to 5 (`8%` per level) | **40%** | Playable from start to exit portal with unique mechanic |
| Final Boss Fight (Jaredian General) | **15%** | All 3 phases and `pygame.draw.rect` health bar work |
| Pause, Game Over, and Victory | **10%** | Each screen appears at the right trigger & transitions cleanly |
| Assets, Credits, and Polish | **10%** | All art & sound licensed/original and listed in `CREDITS.txt` |
| Code Organization & `README.md` | **5%** | Clean module structure + complete `README.md` |
| **Total** | **100%** | — |

---

## Final Grading Rubric (100 Points)

| Criteria | Points | How Rise and Shoot Earns Full Marks |
| :--- | :---: | :--- |
| **Playable game & features** | 30 | Full crash-free run from Main Menu -> Levels 1–5 -> Jaredian General -> Victory |
| **Level lock & progression** | 15 | Greyed-out locked levels, sequential unlock, persistent session state, Boss gated behind Lv 5 |
| **Lesson skills applied** | 15 | Shapes (HP bar/HUD), held-key + `dt` movement, `os.path` + `.convert_alpha()`, sprite sheet animation, flip & scale |
| **Code quality** | 15 | 6 clean files, single reusable `level.py`, zero copy-paste, readable names |
| **Creativity & polish** | 10 | Cohesive Jaredian sci-fi dungeon theme, crisp custom pixel art, auto-aim reticle, hit-flash, SFX |
| **Documentation & credits** | 10 | Accurate `README.md` + complete `assets/CREDITS.txt` + updated Design Doc |
| **Video demonstration** | 5 | 3–5 min 1080p MP4 showing every required state + narration/captions |
| **Total** | **100** | — |

Related: [[Project Timeline and Milestones]] · [[Testing and Code Analysis Checklist]]

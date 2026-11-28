---
tags: [development, ai, neon, antigravity, workflow]
updated: 2026-11-28
---

# AI Agents and Tools (Antigravity IDE + Neon)

## Active Toolchain
- **IDE:** Antigravity IDE + Codex extension
- **Build & Asset Agent:** **Neon**
- **Documentation Hub:** Obsidian (`RNS_Knowledge_Base` vault)
- **Version Control:** Manual Git via Windows PowerShell
- **Runtime:** Python 3.x + Pygame (`python -m pygame --version`)

## How to Direct Neon Effectively
1. **Point Neon to the Vault First:** Always tell Neon which `.md` files in `RNS_Knowledge_Base/` to read before touching code (use the templates in [[Rise and Shoot Knowledge Base and Prompt Workflow]]).
2. **One Milestone Per Prompt:** Never ask Neon to "build the entire game at once." Break work into clean testable steps:
   - Prompt 1: Project scaffold + `settings.py` + `main.py` state skeleton
   - Prompt 2: `tools/generate_assets.py` + visual contact-sheet check
   - Prompt 3: `menu.py` (Main Menu + Level Select with lock rule)
   - Prompt 4: `screens.py` (Pause, Game Over, Victory)
   - Prompt 5: `level.py` + Level 1 playable + `SpriteAnimator`
   - Prompt 6: Levels 2–5 configs in `settings.py` (cover, patrols, timed traps, Brutes)
   - Prompt 7: `boss.py` (Jaredian General 3 phases + health bar + hit-flash)
   - Prompt 8: Audio wiring (`SFX Library`) + `CREDITS.txt` + `README.md`
3. **Demand Readable, Explainable Code:** Remind Neon to write clean, concise Python with clear variable names and short docstrings—no over-engineered patterns or obscure one-liners that teammates can't explain during Code Analysis.
4. **Verify Before Accepting:** Run `python main.py` after every step, inspect `tools/preview_all_assets.png` after asset generation, and check `git diff` before committing.

Related: [[Rise and Shoot Knowledge Base and Prompt Workflow]] · [[Mandatory Rules]] · [[Neon Pipeline Hub]]

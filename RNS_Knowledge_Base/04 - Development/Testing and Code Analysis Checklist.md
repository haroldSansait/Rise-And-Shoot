---
tags: [development, qa, testing, rubric]
updated: 2026-11-30
---

# Testing and Code Analysis Checklist

Use this checklist before **every milestone**, before the **Instructor Code Analysis**, and before **Final Submission**.

## Instructor 6-Point Code Analysis Audit
- [x] **1. Structure:** Layered package architecture (`main.py`, `core/`, `ui/`, `entities/`, `scenes/`) with strictly one-way imports (`core -> ui / entities -> scenes -> main.py`), reusable `scenes/level.py`, zero copy-pasted level code.
- [x] **2. Game Loop:** `Events -> Update(dt) -> Draw -> Flip` run in strict order; all movement, timers, BGM fades, camera lerp, and `SpriteAnimator` steps use `dt` (capped at `MAX_DT = 0.05s`).
- [x] **3. Controls:** Held keys move the player smoothly, `Camera.screen_to_world()` keeps mouse aim accurate on scrolling maps, one-time `KEYDOWN` events handle menus & `Esc` pause, wall/playfield clamping prevents escaping bounds.
- [x] **4. Assets:** Images, BGM paths, and 35 SFX load **once** before the loop via `os.path.join` relative to `PROJECT_ROOT`, with `.convert()` / `.convert_alpha()` called after `pygame.display.set_mode()`.
- [x] **5. Level Logic:** Level 1 unlocked by default; locked levels appear grey and cannot be selected; clearing Level `n` unlocks `n+1`; progress persists when returning to Main Menu; Boss opens ONLY after Level 5.
- [x] **6. Readability:** Clear descriptive names, concise helpful comments, zero dead/commented-out junk code, complete `assets/CREDITS.txt` and `README.md`.

---

## Functional Playtest Matrix
Run through this exact flow before recording the video or submitting the ZIP:

| Test Case | Expected Behavior | Status |
| :--- | :--- | :---: |
| Main Menu arrow keys / mouse + Enter | Navigates `Start`, `Level Select`, `Controls`, `Settings`, `Credits`, `Quit` cleanly | [ ] |
| Sanctuary Lobby Ghost possession | Ghost floats, possesses any of the 4 vessels (`Harold`, `MJ`, `Bai`, `Dale`), ejects with `G`, enters Sector Portal | [ ] |
| Locked level click/Enter | Grey visual, blocked selection, `"LOCKED — Clear Level X first!"` toast + `ui_locked.wav` | [ ] |
| Level 1 -> Level 5 full clear | Scrolling camera, destructibles, traps, `1.0x–1.5x` enemy damage, HP carry-over & Shield refill, unlocks next via portal | [ ] |
| Return to Main Menu mid-run | Previously unlocked levels remain unlocked | [ ] |
| `Esc` during gameplay & Boss | Opens Pause (`Resume`, `Restart`, `Controls`, `Settings`, `Main Menu`); `Resume` continues from exact positions/HP | [ ] |
| Lose all HP (`hp <= 0.0`) | Opens Game Over with working `Retry` and `Main Menu` | [ ] |
| Boss Cutscene & Phase 1 -> 2 -> 3 | Intro dialogue advances cleanly; HP bar shrinks smoothly; P1 Human -> P2 Mech -> P3 Overdrive + `Groom` + Aerial Barrage + 3-minion cap | [ ] |
| Defeat Jaredian General & Claim Mask | Drops `Jared's Mask`, Victory screen shows `LOOT OBTAINED: JARED'S MASK`, Trophy Pedestal updates in Lobby | [ ] |
| Clean-Copy ZIP run | Runs from fresh folder with zero path errors (`python main.py`) | [ ] |

Related: [[Mandatory Rules]] · [[Known Issues]] · [[Progress Scoring and Rubric]]

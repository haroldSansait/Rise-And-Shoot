---
tags: [development, qa, testing, code-analysis]
updated: 2026-11-28
---

# Testing and Code Analysis Checklist

## Part 1 — Instructor 6-Point Code Analysis Audit (Week 2)
Verify every single item before the instructor review session:

- [ ] **1. Structure:** One file per screen (`main.py`, `settings.py`, `menu.py`, `level.py`, `boss.py`, `screens.py`), reusable functions/classes, zero copy-pasted level code.
- [ ] **2. Game Loop:** `Events -> Update -> Draw -> Flip` run in strict order; all movement, timers, and animations use `dt`.
- [ ] **3. Controls:** Held keys move the player smoothly, one-time `KEYDOWN` events handle menus & `Esc` pause, screen/arena limits prevent escaping bounds.
- [ ] **4. Assets:** Images and sounds load **once** before the loop, paths use `os.path.join`, and `.convert()` / `.convert_alpha()` are called properly after `set_mode()`.
- [ ] **5. Level Logic:** Level 1 unlocked by default; locked levels appear grey and cannot be selected; clearing Level `n` unlocks `n+1`; progress persists when returning to Main Menu; Boss opens ONLY after Level 5.
- [ ] **6. Readability:** Clear descriptive names, concise helpful comments, zero dead/commented-out junk code, complete `assets/CREDITS.txt` and `README.md`.

---

## Part 2 — Functional Playtest Matrix (Peer Playtest)

| Test Case | Expected Result | Pass? |
| :--- | :--- | :---: |
| Main Menu arrow keys + Enter | Navigates `Start`, `Level Select`, `Quit` cleanly | [ ] |
| Locked level click/Enter | Grey visual, blocked selection, feedback shown | [ ] |
| Level 1 -> Level 5 full clear | Each level introduces its new mechanic and unlocks next via portal | [ ] |
| Return to Main Menu mid-run | Previously unlocked levels remain unlocked | [ ] |
| `Esc` during gameplay & Boss | Opens Pause; `Resume` continues from exact positions/HP | [ ] |
| Lose all lives (`0` hearts) | Opens Game Over with working `Retry` and `Main Menu` | [ ] |
| Boss Phase 1 -> 2 -> 3 | Health bar shrinks smoothly (`pygame.draw.rect`); P2 changes color + adds pattern; P3 combines patterns + flashes white on hit | [ ] |
| Defeat Jaredian General | Opens Victory screen and returns cleanly to Main Menu | [ ] |
| Clean-Copy ZIP run | Runs from fresh folder with zero path errors | [ ] |

Related: [[Progress Scoring and Rubric]] · [[Known Issues]] · [[Backup Procedures]]

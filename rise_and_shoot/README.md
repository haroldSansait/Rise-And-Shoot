# Rise and Shoot

**Genre:** 2D Top-Down Dungeon Shooter (*Soul Knight*-inspired)  
**Tech Stack:** Python 3 + `pygame` (standard library only at runtime)

Fight through five invaded chambers as a lone defender, blasting waves of humanoid Jaredians with keyboard auto-aiming firepower to unlock and overthrow the **Jaredian General**.

---

## How to Run

1. Make sure Python 3 and `pygame` (or `pygame-ce`) are installed:
   ```bash
   pip install pygame
   ```
2. Run from inside the `rise_and_shoot/` directory:
   ```bash
   cd rise_and_shoot
   python main.py
   ```

*(Offline asset regeneration is optional because all `.png` sprite sheets are pre-baked in `assets/`. To regenerate art and the 4x contact sheet preview, run `python tools/generate_assets.py`.)*

---

## Controls

| Action | Keys |
| :--- | :--- |
| Move (8-way) | `WASD` or `Arrow Keys` |
| Auto-Aim Fire Blaster | `Space` (hold or tap) |
| Manual Aim Fire (Optional) | Left Mouse Click |
| Menu Navigation | `Arrow Keys` / `WASD` (or Mouse Hover) |
| Confirm / Select | `Enter` (or Left Click) |
| Pause / Resume / Back | `Esc` |
| Toggle Sound Mute | `M` |

---

## Campaign Overview (5 Levels + Final Boss)

All five chambers run through a single reusable `Level` engine (`level.py`) driven by `LEVEL_CONFIGS` in `settings.py`. Clearing a level's Exit Portal unlocks the next level in `Level Select`:

1. **Level 1 — Outpost Entry:** Open arena introducing movement, *Soul Knight*-style nearest-enemy auto-aim, and melee Jaredian Scouts.
2. **Level 2 — Barricade Hall:** Introduces solid cover crates that block projectiles and ranged Jaredian Troopers.
3. **Level 3 — Patrol Corridor:** Adds patrolling Jaredian Guards with proximity aggro inside structured lanes.
4. **Level 4 — Hazard Vault:** Introduces `dt`-timed floor spike traps (`Safe -> Amber Telegraph -> Active`).
5. **Level 5 — Command Gate:** Multi-wave gauntlet combining cover, hazards, ranged enemies, and charging Jaredian Brutes. Clearing Level 5 unlocks the Final Boss.
6. **Final Boss — Jaredian General:** 3-phase boss encounter in a symmetrical command chamber with a top `pygame.draw.rect` health bar, Phase 2 enraged palette shift, and Phase 3 combined attack patterns with white hit-flash feedback.

---

## Asset Credits

All sprite sheets, dungeon tiles, and VFX are original team pixel art baked via `tools/generate_assets.py`. See `assets/CREDITS.txt` for the complete asset register.


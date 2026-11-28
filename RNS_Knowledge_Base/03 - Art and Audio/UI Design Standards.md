---
tags: [art, ui, ux, hud]
updated: 2026-11-28
---

# UI Design Standards

Guided by **uncluttered readability** and **action-first feedback** (no walls of text). Every menu must work smoothly via **Arrow Keys / WASD + Enter + Esc**.

## 1. Main Menu (`menu.py`)
- **Background:** Subtle animated dark dungeon/starfield backdrop or tiled outpost floor with vignette.
- **Title Banner:** Bold `"RISE AND SHOOT"` header with cyan/crimson drop shadow.
- **Vertical Button Stack:**
  1. `Start`
  2. `Level Select`
  3. `Quit`
- **Active Selection Feedback:** Highlighted cyan border (`#38F2FF`), slight horizontal nudge (`+8 px`), animated selector arrow `>` on the left.
- **Footer Hint:** Crisp single line: `Arrows/WASD: Navigate  |  Enter: Select`.

## 2. Level Select with Lock Rule (`menu.py`)
- **Layout:** Clean grid showing `Level 1` through `Level 5` plus a wide highlighted `FINAL BOSS: JAREDIAN GENERAL` card below.
- **Visual States:**
  - **Unlocked:** Deep slate fill (`#2A3248`), bright white text, cyan highlight border when focused, subtitle showing chamber name.
  - **Cleared:** Adds a small gold/cyan checkmark badge (`CLEAR`).
  - **Locked:** Muted grey fill (`#3A3D46`), dim grey text (`#7A7E8A`), lock icon sprite drawn over corner. **Cannot be selected** — pressing `Enter` plays a soft error buzz and shows `"Clear Level X first"` toast.

## 3. In-Game HUD (`64 px` Top Bar)
Reserved strip above the playfield so UI never covers enemies or bullets:
- **Left:** Pixel heart icons (Full red `#FF3B5C` vs empty dark outline) representing `player.lives`.
- **Center (Levels 1–5):** Chamber label (`LV 2 — BARRICADE HALL`) + subtle wave indicator (`WAVE 1/2`).
- **Center (Boss Fight):** Wide Boss Health Bar drawn strictly with `pygame.draw.rect`:
  - Outer dark border `#141824`
  - Empty trough `#2B1D28`
  - Dynamic HP fill (`#FF3B5C` in P1, `#B832FF` in P2, `#FFB020` pulsing in P3)
  - Thin vertical phase notches at `66%` and `33%`
  - Label above bar: `"JAREDIAN GENERAL — PHASE 1/2/3"`
- **Right:** Enemies remaining counter + `[ESC] Pause`.

## 4. Overlay Screens (`screens.py`)
- **Pause (`Esc`):** Semi-transparent dark veil `(10, 12, 20, 180)` over frozen gameplay. Options: `Resume`, `Restart`, `Main Menu`.
- **Game Over:** Crimson tint overlay, `"MISSION FAILED"` title, options: `Retry` and `Main Menu`.
- **Victory:** Cyan/gold celebratory panel, `"INVASION ENDED — VICTORY!"`, brief credits callout, `Enter` returns to `Main Menu`.

Related: [[Art Direction]] · [[Game Loop and State Machine]] · [[Progress Scoring and Rubric]]

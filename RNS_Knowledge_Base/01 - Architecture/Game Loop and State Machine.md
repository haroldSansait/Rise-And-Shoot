---
tags: [architecture, game-loop, state-machine, controls]
updated: 2026-11-28
---

# Game Loop and State Machine

## Canonical Main Loop Order
Every frame in `main.py` MUST execute in strict order (checked during instructor Code Analysis — see [[Testing and Code Analysis Checklist]]):

1. **Clock & Delta Time (`dt`)**:
   ```python
   dt = min(clock.tick(FPS) / 1000.0, 0.05)  # cap at 50ms to prevent tunneling on window drag
   ```
2. **Events** (`pygame.event.get()`): One-time key presses (`KEYDOWN`) for menu navigation, `Enter` confirm, `Esc` pause/resume, and `QUIT`.
3. **Update (`dt`)**: Held keys (`pygame.key.get_pressed()`) for continuous movement and shooting cooldown; enemy AI, bullet travel, trap timers, and `SpriteAnimator.update(dt)`.
4. **Draw**: Clear/blit tiled background -> floor traps & portal -> cover pillars -> shadows -> Y-sorted entities (player, Jaredians, boss) -> projectiles & VFX -> HUD / overlays.
5. **Flip**: `pygame.display.flip()`.

---

## Screen States & Transitions

```text
                ┌──────────────────┐
                │    MAIN_MENU     │◄─────────────────────────────┐
                └─┬──────┬───────┬─┘                              │
          Start   │      │ Level │ Quit                           │
                  ▼      │ Select▼                                │
           ┌─────────┐   │  ┌──────────────┐                      │
           │ LEVEL 1 │◄──┴──┤ LEVEL_SELECT │                      │
           └────┬────┘      └──────┬───────┘                      │
        Portal  │                  │ (Unlocked 1–5 or Boss)       │
                ▼                  ▼                              │
         ┌─────────────┐    ┌─────────────┐                       │
         │ LEVELS 2–5  ├───►│ BOSS_FIGHT  ├─── Boss HP == 0 ──► ┌─┴───────┐
         └──────┬──────┘    └──────┬──────┘                     │ VICTORY │
                │                  │                            └─────────┘
         Esc    │                  │ Lives == 0
                ▼                  ▼
         ┌─────────────┐    ┌─────────────┐
         │   PAUSED    │    │  GAME_OVER  ├─── Retry ──► Restart current level/boss
         └─────────────┘    └──────┬──────┘
         Resume -> exact           └─── Main Menu ──► MAIN_MENU
         frozen state
```

### State Rules
- **`MAIN_MENU`:** Keyboard-only navigable (`Up`/`Down` or `W`/`S` + `Enter`). Options: `Start` (launches highest unlocked level or Level 1), `Level Select`, `Quit`.
- **`LEVEL_SELECT`:** Displays Levels 1–5 + `Final Boss`. Uses `can_select(n)` and `boss_unlocked` from [[Data and Progression System]]. Locked buttons appear grey and produce a subtle locked buzz/shake on `Enter` without transitioning.
- **`PLAYING`:** Runs active `Level` instance (`1..5`). Pressing `Esc` switches state to `PAUSED` without destroying the `Level` object so Resume restores the exact frame/positions.
- **`BOSS_FIGHT`:** Runs `BossFight` instance. Supports `Esc` -> `PAUSED`.
- **`PAUSED`:** Draws the frozen gameplay frame underneath a dark translucent overlay (`pygame.Surface(..., pygame.SRCALPHA)`), with `Resume`, `Restart`, and `Main Menu`.
- **`GAME_OVER`:** Triggered when `player.lives <= 0`. Options: `Retry` (resets current level or boss) and `Main Menu`.
- **`VICTORY`:** Triggered when `JaredianGeneral.hp <= 0`. Displays Victory banner + credits summary; `Enter` returns to `MAIN_MENU` with all unlocked levels preserved.

## Input Handling Discipline
| Action | Input Method | Reason |
| :--- | :--- | :--- |
| Player movement (`WASD` / Arrows) | `pygame.key.get_pressed()` | Smooth held-key motion scaled by `dt` |
| Rapid / sustained firing (`Space`) | `pygame.key.get_pressed()` + fire cooldown timer | Responsive *Soul Knight* gun feel |
| Menu cursor move (`Up`/`Down`/`Left`/`Right`) | `KEYDOWN` event | Prevents cursor flying across options |
| Menu confirm (`Enter`) | `KEYDOWN` event | Single clean activation |
| Pause / Resume (`Esc`) | `KEYDOWN` event | Toggles once per press |

Related: [[Script Architecture]] · [[Combat Mechanics]] · [[UI Design Standards]]

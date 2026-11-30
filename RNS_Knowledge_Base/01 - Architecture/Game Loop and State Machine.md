---
tags: [architecture, game-loop, state-machine, controls]
updated: 2026-11-30
---

# Game Loop and State Machine

## Canonical Main Loop Order
Every frame in `main.py` MUST execute in strict order (checked during instructor Code Analysis — see [[Testing and Code Analysis Checklist]]):

1. **Clock & Delta Time (`dt`)**:
   ```python
   dt = min(clock.tick(settings.FPS) / 1000.0, settings.MAX_DT)  # MAX_DT = 0.05 prevents tunneling on window drag
   ```
2. **Events** (`pygame.event.get()`): window resize (`VIDEORESIZE`), global `F11` / `Alt+Enter` fullscreen, global `M` mute, window-to-logical mouse mapping (`window_to_logical`), then one-time `KEYDOWN` / click handling routed to the active state.
3. **Update (`dt`)**: `assets.update_music(dt)` (non-blocking BGM fade), held keys (`pygame.key.get_pressed()`), logical mouse position, then the active scene's `update(dt, keys, mouse_pos)` — enemy AI, bullets, traps, abilities, camera, `SpriteAnimator.update(dt)`.
4. **Draw**: everything renders onto a fixed `960x640` logical surface (tiles -> props & traps -> shadows -> Y-sorted entities -> projectiles & VFX -> HUD / overlays), which is then nearest-neighbor scaled with dark 3:2 letterboxing onto the real window.
5. **Flip**: `pygame.display.flip()`.

---

## Screen States & Transitions

```text
                          ┌──────────────────────────────────────────┐
        ┌────────────────►│                MAIN_MENU                 │◄───────────────┐
        │  Back           └─┬──────┬───────┬────────┬────────┬──────┘                │
        │                   │Start │Level  │Controls│Settings│Credits   Quit → exit   │
        │                   ▼      │Select ▼        ▼        ▼                        │
        │            ┌───────────┐ │  ┌──────────┐ ┌────────┐ ┌─────────┐            │
        │            │   LOBBY   │ │  │ CONTROLS │ │SETTINGS│ │ CREDITS │ (all Back) │
        │            └─────┬─────┘ │  └──────────┘ └────────┘ └─────────┘            │
        │     Sector Portal│  ▲ L  ▼   (CONTROLS / SETTINGS also open from PAUSED)     │
        │                  ▼  │ ┌──────────────┐                                      │
        │                  └──┴─┤ LEVEL_SELECT ├── Back ──────────────────────────────┘
        │                       └───┬──────┬───┘
        │            play_level n   │      │ play_boss (after Level 5 cleared)
        │                           ▼      ▼
        │                  ┌─────────────┐  portal  ┌──────────────────────────────┐
        │                  │ PLAYING     ├─────────►│ PLAYING (n+1)  ... Level 5 ─►│
        │                  │ (Level 1–5) │ HP carry └──────────────┬───────────────┘
        │                  └──┬───────┬──┘                         │ Level 5 portal (HP carry)
        │              Esc    │       │ hp <= 0                    ▼
        │                     ▼       ▼                   ┌────────────────┐
        │              ┌─────────┐  ┌───────────┐         │  BOSS_FIGHT    │
        │              │ PAUSED  │  │ GAME_OVER │◄────────┤ CUTSCENE ->    │
        │              └─────────┘  └───────────┘ hp <= 0 │ COMBAT ->      │
        │              Resume / Restart / Main Menu       │ LOOT_DROP ->   │
        │                                                 │ LOOT_CLAIMED   │
        │                                                 └───────┬────────┘
        │                                                         │ Jared's Mask claimed
        │                                                         ▼
        └─────────────────────────── Main Menu ◄──────────── ┌─────────┐
                                                              │ VICTORY │
                                                              └─────────┘
```

### State Rules
- **`MAIN_MENU`:** Navigable by `Up`/`Down` or `W`/`S` + `Enter` (or mouse). Options: `Start` (enters `LOBBY`), `Level Select`, `Controls`, `Settings`, `Credits`, `Quit`. Shows the currently possessed vessel on a showcase pedestal.
- **`LOBBY`:** Sanctuary Lobby. The player floats as a Ghost, possesses one of 4 vessels (Harold, MJ, Bai, Dale; `E` / `Enter` / click), may eject with `G`, and enters the **Sector Portal** to reach `LEVEL_SELECT` with that vessel. `Esc` returns to `MAIN_MENU` (keeping the possessed character). The **Trophy Pedestal** shows `EMPTY TROPHY STAND` until Jared's Mask is claimed, then a floating `JARED'S MASK`.
- **`LEVEL_SELECT`:** Displays Levels 1–5 + `Final Boss`. Uses `can_select(n)` and `boss_unlocked` from [[Data and Progression System]]. Locked buttons appear grey and produce a locked buzz/shake on `Enter` without transitioning. `L` (or `[L] CHANGE VESSEL`) returns to `LOBBY`; `Esc` returns to `MAIN_MENU`. Starting a level from here begins at full HP.
- **`PLAYING`:** Runs the active `Level` instance (`1..5`). `Esc` switches to `PAUSED` without destroying the `Level` object, so Resume restores the exact frame.
- **`BOSS_FIGHT`:** Runs the `BossFight` instance with an internal sub-state machine: `CUTSCENE` (typewriter dialogue, skippable/advanceable) -> `COMBAT` (3 phases) -> `LOOT_DROP` (Jared's Mask on the floor) -> `LOOT_CLAIMED` (walk over the mask -> `"victory"`). `Esc` -> `PAUSED` is supported.
- **`PAUSED`:** Draws the frozen gameplay frame underneath a dark translucent overlay with `Resume`, `Restart`, `Controls`, `Settings`, and `Main Menu`.
- **`CONTROLS` / `SETTINGS`:** Modal reference / slider screens opened from `MAIN_MENU` or `PAUSED`; `Back` returns to whichever state opened them (`controls_return_state` / `settings_return_state`). `SETTINGS` has live Music / SFX volume sliders and a fullscreen toggle synced with `F11`.
- **`CREDITS`:** Scrollable team + asset-license screen opened from `MAIN_MENU`; `Back` returns to `MAIN_MENU`.
- **`GAME_OVER`:** Triggered when `player.lives <= 0` (`hp` reaches `0.0`). Options: `Retry` (restarts the current level or boss at full HP, no carry-over) and `Main Menu`.
- **`VICTORY`:** Triggered once Jared's Mask is claimed (after the General's `hp <= 0`). Calls `progression.claim_jareds_mask()`, shows the `LOOT OBTAINED: JARED'S MASK` badge, and `Main Menu` returns to `MAIN_MENU` with all progress preserved.

### HP Carry-Over & Silver Shield Refill (Between Consecutive Levels)
| Transition | HP | Silver Shield |
| :--- | :--- | :--- |
| `Level n` cleared -> `Level n+1` (`n < 5`) | **Carries over** (`start_level(n + 1, carry_hp=player.hp)`) | **Refills to full** (`Player.__init__` always starts at `max_shield`) |
| `Level 5` cleared -> `BOSS_FIGHT` | **Carries over** (`start_boss(carry_hp=...)`) | **Refills to full** |
| `LEVEL_SELECT` -> any level / boss | Full `max_hp` | Full |
| `Retry` / pause `Restart` | Full `max_hp` | Full |
| During a level | Medkit `+2 HP` (crate drop) only | **Never regenerates** mid-level |

Carried HP is clamped to `[1.0, max_hp]` so a cleared level can never start the next one at 0.

### BGM Routing
| State | Track key |
| :--- | :--- |
| `MAIN_MENU`, `LOBBY`, `LEVEL_SELECT`, `SETTINGS`, `CREDITS`, `VICTORY` | `menu` (`8bit Bossa.mp3`) |
| `PLAYING` | `level` (`Battle in the winter.mp3`) |
| `BOSS_FIGHT` (cutscene + all phases) | `boss` (`Orbital Colossus_0.mp3`) |

## Input Handling Discipline
| Action | Input Method | Reason |
| :--- | :--- | :--- |
| Player movement (`WASD` / Arrows) | `pygame.key.get_pressed()` | Smooth held-key motion scaled by `dt` |
| Rapid / sustained firing (`Space`, hold) | `pygame.key.get_pressed()` + fire cooldown timer | Responsive *Soul Knight* gun feel |
| Manual aim fire (Left Click) | Logical mouse position + `Camera.screen_to_world()` | Aim stays correct while the map scrolls and the window is letterboxed |
| Weapon swap (`Q` / Right Click / Wheel), ability (`E` / `Left Shift`) | `KEYDOWN` / mouse events | Single clean activation |
| Menu cursor move (`Up`/`Down`/`Left`/`Right`) | `KEYDOWN` event | Prevents cursor flying across options |
| Menu confirm (`Enter`) | `KEYDOWN` event | Single clean activation |
| Pause / Resume / Back (`Esc`) | `KEYDOWN` event | Toggles once per press |
| Fullscreen (`F11` / `Alt+Enter`), Mute (`M`) | Global `KEYDOWN` in `main.py` | Works in every state (`M` ignored while `PAUSED`) |

Related: [[Script Architecture]] · [[Combat Mechanics]] · [[UI Design Standards]]

---
tags: [art, ui, ux, hud]
updated: 2026-11-30
---

# UI Design Standards

Guided by **uncluttered readability** and **action-first feedback** (no walls of text). Every menu works with **Arrow Keys / WASD + Enter + Esc** and also with the mouse. All shared primitives live in `ui/widgets.py`; modal overlays live in `ui/screens.py`.

## 1. Shared Widget Library (`ui/widgets.py`)
| Helper | Purpose |
| :--- | :--- |
| `draw_beveled_panel()` | 16-bit beveled panel (light top/left bevel, dark bottom ledge, optional corner accents) |
| `draw_hud_plate()` | Beveled HUD plate with accent border |
| `draw_arcade_button()` | Menu / overlay button with focus nudge + selector arrow |
| `draw_corner_brackets()` | Targeting-style corner brackets around cards and plates |
| `draw_pixel_crosshair()` | Manual-aim mouse crosshair |
| `format_stat(value)` | Whole numbers show as integers (`10`), fractions with 1 decimal (`8.5`) — never raw float artifacts |
| `draw_hp_shield_bars()` | Stacked Crimson HP bar + Metallic Silver Shield bar in the top-left HUD plate |
| `draw_offscreen_indicators()` | Directional chevrons for off-screen enemies, the boss, and unlocked `PORTAL` targets |
| `LevelIntroBadge` | Pre-rendered animated level/boss intro badge (`0.30s` fade-in -> hold -> `0.65s` fade-out, `2.30s` total; zero per-frame allocations) |
| `TutorialBanner` | Pre-rendered bottom-center 6-step Level 1 tutorial (`TUTORIAL X/6`, `[TAB]` Next/Skip, persistent Exit Portal Guide on clear) |

## 2. Main Menu (`scenes/menu.py`)
- **Background:** pre-baked tiled dungeon backdrop with vignette and scanline depth; the currently possessed vessel stands on a glowing showcase pedestal.
- **Title Banner:** `"RISE AND SHOOT"` with crimson / dark drop shadow.
- **Vertical Button Stack:** `Start` (-> Sanctuary Lobby), `Level Select`, `Controls`, `Settings`, `Credits`, `Quit`.
- **Active Selection Feedback:** highlighted cyan border (`#38F2FF`), slight horizontal nudge, animated selector arrow.

## 3. Level Select with Lock Rule (`scenes/menu.py`)
- **Layout:** `TACTICAL SECTOR SELECT` header, grid of `Level 1`–`Level 5` plus a wide `FINAL BOSS: JAREDIAN GENERAL` card.
- **Visual States:**
  - **Unlocked:** deep slate fill (`#2A3248`), white text, cyan border when focused, chamber name subtitle.
  - **Cleared:** gold/cyan `CLEAR` badge.
  - **Locked:** muted grey fill (`#3A3D46`), dim text (`#7A7E8A`), lock icon. **Cannot be selected** — `Enter` plays `ui_locked.wav` and shows a `LOCKED — Clear Level X first!` toast (the boss card says `LOCKED — Clear Level 5 first to unlock the Jaredian General!`).
- **`[L] CHANGE VESSEL`** returns to the Sanctuary Lobby; the active vessel is shown on the screen.

## 4. Sanctuary Lobby UI (`scenes/lobby.py`)
- **HUD plates:** left `FORM: GHOST (SPIRIT)` / `VESSEL: <NAME>` in the vessel accent color; center `SANCTUARY LOBBY` (`Approach a Vessel -> [E] Possess -> Enter Top Portal`, sized with `>= 18px` horizontal padding); right controls.
- **Lobby Character Cards (`324px` wide, dynamic height clamped below HUD):** header `NAME — Title` in accent color, compact **HP / SHD / SPD stat bars with exact numbers** (caps `12` HP, `6` SHD, `280` SPD), `Weapons:` and `Ability:` lines (`weapons_label`, `ability_label`), wrapped **`ability_desc`** description, and a `[E] / [ENTER] / [CLICK] POSSESS BODY` prompt pill with corner brackets.
- **Trophy Pedestal:** `EMPTY TROPHY STAND` until Jared's Mask is claimed, then a floating `JARED'S MASK` label + glowing mask sprite.
- **Sector Portal Glow:** once a vessel is possessed, `portal_glow_lobby_frames` (`132x132` additive aura) pulses behind the top Sector Portal.

## 5. In-Game HUD (`64 px` Top Bar)
Reserved strip above the playfield so UI never covers enemies or bullets. **Pixel hearts are no longer used.**
- **Left plate (Levels, Boss, via `draw_hp_shield_bars()`):**
  - Top: rich **Crimson HP bar** (`COLOR_HP_FILL`) with text `HP  <format_stat(hp)>/<max_hp>` (e.g., `HP  10/10`, `HP  8.5/10`).
  - Bottom: **Metallic Silver Shield bar** (`COLOR_SHIELD_FILL` with sheen and dark edge) with `SHD <format_stat(shield)>/<max_shield>`. The Shield drains first, never regenerates mid-level, and refills at the start of each level.
- **Center (Levels 1–5):** `LV n — CHAMBER NAME` + `WAVE x/y` badge (turns into cyan `PORTAL OPEN` after clear).
- **Center (Boss Fight):** wide Boss Health Bar drawn strictly with `pygame.draw.rect` (`496x18`):
  - Outer dark border `#141824`, empty trough `#2B1D28`
  - Dynamic fill in the phase accent: Crimson (P1), Violet (P2), Amber (P3)
  - Thin notches at `33%` and `66%`
  - Label `JAREDIAN GENERAL — PHASE n (HUMAN FORM / BATTLE MECH / OVERDRIVE MECH)`
  - Live `GROOM BUFF: xx.xs (+DMG / +SPD)` countdown bar under the HP bar while buffed
- **Right plate:** `HOSTILES: n` counter + `[ESC] PAUSE` (switches to `MUTE` / `MUTED [M]` when audio is muted).
- **Bottom-left:** loadout plate (`Player.draw_loadout_hud`) with weapon slots and ability cooldown / active ring.
- **Banners:** a beveled callout under the HUD shows the mechanic hint for `3.5s`, then wave callouts (`WAVE 2 / 3 INCOMING!`, `SECTOR CLEAR — ENTER PORTAL!`).

### Off-Screen Indicators — `draw_offscreen_indicators(surface, camera, targets)`
Because maps are larger than the `960x576` viewport, every living enemy outside the view gets a beveled chevron pinned to the playfield edge (`22 px` margin) pointing toward it. `targets` is a list of `(world_x, world_y, is_boss)`; ordinary enemies use a small red/white chevron, the **boss** a larger amber chevron with a crimson rim. Indicators never draw on top of the HUD band.

## 6. Overlay Screens (`ui/screens.py`)
All overlays share `_OverlayMenu` (keyboard + mouse beveled panel) or the same bevel style, and return action strings to `main.py`.
- **Pause (`Esc`):** dark veil over the frozen frame; `Resume`, `Restart`, `Controls`, `Settings`, `Main Menu`.
- **Game Over:** crimson tint, `"MISSION FAILED"`; `Retry` and `Main Menu`.
- **Victory (fixed layout):** `VICTORY!` panel (subtitle `INVASION ENDED  //  All unlocks & trophy preserved in session`) plus a glowing **`LOOT OBTAINED: JARED'S MASK`** badge. The badge and panel are **sized dynamically from the rendered text and mask icon width**, so nothing overflows; `Main Menu` returns to the title.
- **Controls Screen** (from Main Menu and Pause): grouped keybinding reference — *Movement & Combat* (move, `Space` auto-aim fire, Left Click manual aim, `Q` / Right Click / Scroll swap, `E` / `Left Shift` ability), *Sanctuary Lobby* (`E` / `Enter` / Click possess, `G` eject), and *Menus & System* (`M` mute, `F11` / `Alt+Enter` fullscreen, `Esc`).
- **Settings Screen** (from Main Menu and Pause): live **MUSIC VOL** (cyan) and **SFX VOL** (amber) sliders — keyboard and mouse drag — plus a **Fullscreen `[ON/OFF]`** toggle synced with `F11`.
- **Credits Screen** (from Main Menu): scrollable (`Up`/`Down`/wheel) `CREDITS & LICENSES` list: Development Team (`Vinz Avila`, `Dale Clarence Mago`, `Harold Kent Sansait`, `Mark Joseph Songcog`), Background Music, Sound Effects, and original pixel art.
- **Boss Intro Overlay:** letterboxed `COMMAND CHAMBER // INCOMING TRANSMISSION` header, bottom dialogue box with an animated `192x192` Jared portrait, `JAREDIAN GENERAL` nameplate, typewriter text, and a `[ENTER / SPACE / CLICK] CONTINUE (n/2)` prompt.

Related: [[Art Direction]] · [[Game Loop and State Machine]] · [[Progress Scoring and Rubric]]

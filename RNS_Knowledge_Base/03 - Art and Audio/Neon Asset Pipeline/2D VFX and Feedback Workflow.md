---
tags: [neon, pipeline, vfx, game-feel, pygame]
updated: 2026-11-30
---

# 2D VFX and Feedback Workflow

Good 2D shooter "juice" takes very little code in Pygame and earns full marks on **Creativity & Polish (10 pts)** in [[Progress Scoring and Rubric]].

## 1. Sprite-Based VFX (`assets/vfx/`)
Generated offline in `tools/generate_assets.py` using the same pixel-art grid standards and sliced in `core/assets.py`:
- **Projectiles (`projectiles.png`, `12x12` @ `2x` -> `24x24`, 4x10 grid):**
  - Rows 0–4: Player weapons (`pistol`, `ak47`, `vandal`, `m16`, `shotgun`)
  - Row 5: Enemy crimson plasma orb
  - Row 6: Boss energized orb
  - Row 7: Dale `sniper` piercing round
  - Row 8: Boss Phase 1 `boss_pistol` heavy bolt
  - Row 9: Boss Phase 2/3 `boss_missile` homing missile
- **One-Shot Effects (`effects.png`, `24x24` @ `2x`–`4x`):**
  - Row 0: Muzzle flash (3 frames @ 22 FPS)
  - Row 1: Bullet impact spark (4 frames @ 18 FPS)
  - Row 2: Enemy defeat burst (4 frames @ 14 FPS)
  - Row 3: Melee bullet deflect spark (4 frames @ 20 FPS)
  - Row 4: Crate splinter break (4 frames @ 16 FPS)
  - Row 5: Explosive barrel blast (`4x` -> `96x96`, 4 frames @ 16 FPS)
- **Ability VFX (`ability_vfx.png`, `24x24` @ `2x`–`4x`):**
  - Row 0: `karambit_slash` (`3x`, 22 FPS)
  - Row 1: `hands_punch` (`3x`, 24 FPS)
  - Row 2: `jett_kunai` projectile (`2x`)
  - Row 3: `kanlaon_explosion` (`4x`, 14 FPS)
  - Row 4: `kanlaon_meteor` (`2x`, 14 FPS)

## 2. Lightweight Procedural Feedback (Pure Pygame, Zero Bloat)
- **Boss & Enemy Hit-Flash:** Swap to pre-cached white silhouette surface (`make_hit_flash`) for `0.08s` (`HIT_FLASH_DURATION`) — see [[Animation Standards]].
- **Auto-Aim Lock Ring:** Draw a crisp cyan targeting reticle under the currently auto-locked enemy (within `440 px` `AUTO_AIM_RANGE`).
- **Telegraph Lines & Rings:** Amber danger line for Brute (`0.60s`) & Boss Mech Dash (`0.60s`), crimson laser-sight for Boss P1 heavy pistol (`0.45s`), red floor spawn rings (`0.80s`) for wave & minion spawns, and ground target rings for Aerial Sky-Drop Missiles & Kanlaon meteors.
- **Off-Screen Indicators (`draw_offscreen_indicators`):** Directional chevrons along the playfield perimeter pointing to off-screen enemies and the Boss.
- **Micro Screen Shake:** `Camera.trigger_shake(duration, intensity)` offsets world blits without affecting the top `64 px` HUD.
- **Grounded Shadows:** Pre-cached translucent dark ellipses (`small`, `medium`, `large`) blitted beneath `midbottom` with zero per-frame allocation.

Related: [[Animation Standards]] · [[Sprite Sheet Packing and Slicing Standards]] · [[Combat Mechanics]]

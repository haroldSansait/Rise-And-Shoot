---
tags: [design, combat, mechanics, soul-knight]
updated: 2026-11-28
---

# Combat Mechanics

## Core Loop (Every 3–5 Seconds)
**Move & Dodge** -> **Use Cover** -> **Fire Auto-Aimed Blaster** -> **Watch Enemy Telegraphs** -> **Clear Wave** -> **Enter Unlocked Exit Portal**.

---

## 1. Player Movement & Screen Clamping
- **Controls:** `WASD` or `Arrow Keys` (held keys via `pygame.key.get_pressed()`).
- **Diagonal Normalization:** Normalize `(dx, dy)` using `math.hypot(dx, dy)` so diagonal speed equals cardinal speed (`PLAYER_SPEED = 240 px/s`).
- **Axis-Separated Collision:** Move on X and resolve solid wall/cover `pygame.Rect` collisions first, then move on Y and resolve collisions. This gives smooth wall-sliding with zero snagging.
- **Screen Clamping:** Clamp player hitbox inside the arena playfield rect as an extra safety net.

## 2. *Soul Knight* Auto-Aim System (Pure Keyboard!)
Instead of requiring a mouse, pressing/holding `Space` automatically targets the nearest living enemy inside range:
1. Scan active enemies (or the Boss) and pick the target with minimum `math.hypot(ex - px, ey - py)` within `AUTO_AIM_RANGE` (`420 px`).
2. Compute firing angle: `angle = math.atan2(target_y - player_y, target_x - player_x)`.
3. Spawn projectile velocity: `(math.cos(angle) * BULLET_SPEED, math.sin(angle) * BULLET_SPEED)`.
4. **Facing Sync:** Flip Hero sprite horizontally toward the active target (or last movement direction if no enemy is in range).
5. **Fallback Rule:** If no enemy is in range (or if line-of-sight is blocked), shoot along the player's last non-zero facing direction.
6. **Visual Readability:** Draw a subtle target reticle ring under the currently auto-locked enemy so the player immediately feels and understands the auto-aim!

## 3. Cover & Projectiles
- **Player Bullets:** Fast cyan/gold plasma bolts (`540 px/s`), fire cooldown `0.22s`, deal `1` damage. Destroyed on hitting walls (`#`), crates/pillars (`C`), or enemies.
- **Enemy Bullets:** Bright red/magenta glowing orbs (`240–320 px/s`) with a bright white core so they pop unmistakably against dark dungeon floors. Destroyed on walls (`#`), crates/pillars (`C`), or hitting the player.
- **Crate/Pillar Cover:** Introduced in Level 2. Both player and enemies can use cover to block projectiles—encouraging peek-and-shoot *Soul Knight* gameplay.

## 4. Health, Lives & Invulnerability Frames (i-Frames)
- **Lives / Hearts:** Player starts each level with `5` Hearts (configurable in `settings.py`).
- **Damage Handling:** Taking a hit from an enemy bullet, enemy contact, or active floor spike subtracts `1` Heart and triggers `1.0s` of **invulnerability frames** (Hero blinks every `0.1s` so the player cannot get insta-melted in 3 frames).
- **Loss Condition:** `lives <= 0` immediately transitions to `GAME_OVER`.

## 5. Floor Hazards (Level 4+)
- Timed spike/laser tiles cycle through 3 clear visual states using a `dt` timer:
  1. **Safe (`2.0s`):** Retracted flat floor plate.
  2. **Telegraph (`0.6s`):** Warning amber glow / rising spike tips (deals NO damage yet — teaches fairness).
  3. **Active (`1.2s`):** Full spikes/laser extended — deals 1 damage on overlap.

Related: [[Enemy Roster]] · [[Five-Level Campaign]] · [[Boss Fight Design]] · [[Animation Standards]]

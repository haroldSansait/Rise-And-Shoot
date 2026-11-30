---
tags: [design, combat, mechanics, soul-knight]
updated: 2026-11-30
---

# Combat Mechanics

## Core Loop (Every 3–5 Seconds)
**Move & Dodge** -> **Use Cover / Break Props** -> **Fire Auto-Aimed (or Mouse-Aimed) Weapon** -> **Watch Enemy Telegraphs** -> **Use Signature Ability** -> **Clear Wave** -> **Enter Unlocked Exit Portal**.

---

## 1. Player Movement & Collision
- **Controls:** `WASD` or `Arrow Keys` (held keys via `pygame.key.get_pressed()`).
- **Diagonal Normalization:** `(dx, dy)` is normalized with `math.hypot` so diagonal speed equals cardinal speed.
- **Per-Vessel Speed:** each character defines its own `speed` in `CHARACTER_CONFIGS` (`PLAYER_SPEED = 245` is only a fallback) — see the roster below.
- **Axis-Separated Collision:** move on X and resolve solid wall / cover / prop `pygame.Rect` collisions first, then Y — smooth wall-sliding with zero snagging.
- **Scrolling Camera:** `core/camera.py` follows the player with a `dt` lerp, clamped to map edges; `Camera.screen_to_world()` keeps mouse aim exact.

## 2. Aiming & Weapon Slots
- Each vessel has **two weapon slots** (`Q`, Right Click, or Mouse Wheel to swap) and one **signature ability** (`E` or `Left Shift`).
- **Auto-Aim (`Space`, hold or tap):** locks onto the nearest living enemy (or the boss) inside `AUTO_AIM_RANGE = 440 px` using `math.atan2` / `math.hypot`; a target reticle ring shows the lock. With no target, the player fires along the last facing direction.
- **Manual Aim (Left Click):** fires toward the mouse cursor (converted with `screen_to_world()`).
- **Melee Weapons** (`Karambit`, `Hands`) swing an arc, knock enemies back, and **deflect enemy bullets**.

## 3. Playable Roster (values from `core/settings.py`)

| Character | HP | Shield | Speed | Slot 1 | Slot 2 | Signature Ability |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **Harold** — Balanced Tactician | `10` | `5` | `230` | **Pistol** (`0.22s`, `1.5` dmg) | **AK-47** (`0.11s`, `1` dmg, `7°` spread) | **Reinforcements** — `6.5s` duration, `15s` CD; 3 red-bandana soldier allies |
| **MJ** — Agile Duelist | `8` | `5` | `265` | **Vandal** (`0.24s`, `2.5` dmg) | **Karambit** (`0.26s`, `2` dmg melee, deflects) | **Jett** — `6.5s` duration, `14s` CD; self-empowerment: **3x Wind Dash** (`Left Shift`, `0.20s` i-frames) + piercing kunai (`0.25s`, `3` dmg, `820 px/s`, `2`-pierce) |
| **Bai** — Heavy Brawler | `12` | `6` | `225` | **Bisaya Gun / M16** (`0.36s` cycle, 3-round burst, `1` dmg) | **Hands** (`0.22s`, `2` dmg melee, knockback, deflects) | **Kanlaon** — `6.0s` duration, `15s` CD; meteors every `0.65s` (`3` dmg, `68 px` AoE, player-safe) |
| **Dale** — Stealth Ops | `8` | `4` | `255` | **Glock 17** (`0.18s`, `1.62` dmg) | **Sniper Rifle** (`0.75s`, `8.0` dmg, pierces up to `3`) | **Dark Mode** — `3.0s` duration, `14s` CD; true stealth (enemies lose aggro) + `1.1x` damage |

Role notes: Harold's Pistol (`1.5`) stays a precision tool beside the AK-47's volume; Dale's Glock (`1.62` / `0.18s`) and Sniper (`8.0` / `0.75s`) plus MJ's Vandal (`2.5` / `0.24s`) keep their single-target Boss DPS competitive with Harold and Bai while preserving original weapon cadences; Dark Mode's short `3.0s` window rewards aggressive opening shots rather than permanent invisibility.

## 4. Projectiles & Cover
- **Player Bullets:** speeds and damage come from `WEAPON_CONFIGS` (e.g., Pistol `560 px/s`, Sniper `920 px/s`); destroyed on walls (`#`), cover (`C`), props, or enemies. Weapon damage is multiplied by `damage_multiplier` (`1.1x` while Dale is in Dark Mode).
- **Enemy Bullets:** glowing crimson orbs with white cores (`295–330 px/s` depending on unit). Destroyed on walls, cover, or the player; the **Karambit** and **Hands** deflect them.
- **Cover & Props:** pillars (`C`) and machinery (`M`) are permanent; **crates** (`B`, `4 HP`) shatter and may drop a `+2 HP` medkit (`22%`); **explosive barrels** (`X`, `2 HP`) deal `8` AoE damage in a `120 px` radius, damage enemies, break crates, and chain-detonate (`0.12s` fuse). A barrel blast also deals `1` damage to the player.

## 5. Health, Silver Shield & Invulnerability Frames (i-Frames)
- **HP + Silver Shield:** each vessel has HP and a Silver Shield (see roster). Damage **drains the Shield first**; only the overflow reduces HP. `Player.take_damage(amount)` accepts float damage, rounds drift away, and clamps HP / Shield at `0.0`.
- **No mid-level regeneration:** the Shield refills to full only when the next level (or the boss fight) begins. **HP carries over** between consecutive levels; a `+2 HP` crate medkit is the only mid-level heal.
- **HUD text:** whole values show as integers (`HP 10/10`), fractions with one decimal (`HP 8.5/10`) via `format_stat()` — never raw float artifacts.
- **i-Frames:** any hit grants `PLAYER_IFRAME_DURATION = 1.0s` of invulnerability (the sprite blinks every `0.1s`).
- **Loss Condition:** `hp <= 0` immediately transitions to `GAME_OVER`.

## 6. Progressive Enemy Damage Scaling
Each level multiplies enemy projectile **and** contact/charge damage by `LEVEL_CONFIGS[n]["enemy_damage_mult"]`, rounded to 1 decimal (`round(base * mult, 1)`):

| Level | Mult | Scout / Trooper / Guard | Brute charge |
| :---: | :---: | :---: | :---: |
| 1 | `1.0x` | `1.0` | `2.0` |
| 2 | `1.1x` | `1.1` | `2.2` |
| 3 | `1.2x` | `1.2` | `2.4` |
| 4 | `1.35x` | `1.4` (rounded) | `2.7` |
| 5 | `1.5x` | `1.5` | `3.0` |

Boss-summoned minions use the base (`1.0x`) values.

## 7. Floor Hazards (Levels 4–5)
Timed spike plates cycle through 3 clear visual states using a `dt` timer (`trap_cycle` in `LEVEL_CONFIGS`):
1. **Safe:** retracted flat plate (`2.0s` in L4, `2.2s` in L5).
2. **Telegraph (`0.6s`):** warning glow / rising tips — deals NO damage yet.
3. **Active:** full spikes deal `1` damage on overlap (`1.2s` in L4, `1.1s` in L5).

Related: [[Enemy Roster]] · [[Five-Level Campaign]] · [[Boss Fight Design]] · [[Animation Standards]]

---
tags: [neon, pipeline, sprite-sheets, grid-specs]
updated: 2026-11-28
---

# Sprite Sheet Packing and Slicing Standards

Every sprite sheet in `assets/sprites/` must follow this exact contract so `SpriteAnimator` in [[Animation Standards]] can load any character with **one reusable slicing function**.

## 1. Standard Character Sheet Layout

All character sheets use **4 columns x 4 rows** (`margin=0`, `spacing=0`):

| Row | Animation State | Col 0 | Col 1 | Col 2 | Col 3 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **0** | `idle` (loop, 6 FPS) | Neutral stance | Subtle breathe down 1px | Neutral + visor glint | Subtle breathe up |
| **1** | `walk` (loop, 10 FPS) | Left foot forward | Passing neutral (up 1px) | Right foot forward | Passing neutral (up 1px) |
| **2** | `attack` (once, 14 FPS) | Telegraph / raise weapon | Flash / fire recoil | Follow-through | Recover to neutral |
| **3** | `hit` / `death` (once, 10 FPS) | Knockback flash frame | Stagger / tilt | Dissolve / collapse | Vaporized sparks |

*(Facing convention: **ALL sprites are authored facing RIGHT**. Left-facing frames are generated automatically at load time via `pygame.transform.flip(frame, True, False)`.)*

---

## 2. Canonical File Dimensions

| Asset File | Native Cell | Grid (`Cols x Rows`) | PNG Size | In-Game Scale | Display Size |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `assets/sprites/hero_sheet.png` | `16x16` | `4 x 4` | `64 x 64` | `3x` | `48 x 48` |
| `assets/sprites/jaredian_scout.png` | `16x16` | `4 x 4` | `64 x 64` | `3x` | `48 x 48` |
| `assets/sprites/jaredian_trooper.png` | `16x16` | `4 x 4` | `64 x 64` | `3x` | `48 x 48` |
| `assets/sprites/jaredian_guard.png` | `16x16` | `4 x 4` | `64 x 64` | `3x` | `48 x 48` |
| `assets/sprites/jaredian_brute.png` | `24x24` | `4 x 4` | `96 x 96` | `3x` | `72 x 72` |
| `assets/sprites/jaredian_general_p1.png` | `32x32` | `4 x 4` | `128 x 128` | `3x` | `96 x 96` |
| `assets/sprites/jaredian_general_p2.png` | `32x32` | `4 x 4` | `128 x 128` | `3x` | `96 x 96` |
| `assets/tiles/dungeon_tileset.png` | `16x16` | `8 x 4` | `128 x 64` | `3x` | `48 x 48` |
| `assets/vfx/projectiles.png` | `8x8` | `4 x 3` | `32 x 24` | `3x` | `24 x 24` |
| `assets/vfx/effects.png` | `16x16` | `4 x 3` | `64 x 48` | `3x` | `48 x 48` |

## 3. Anchor & Hitbox Rules
- **Feet Baseline:** Leave `1px` bottom margin max; align every frame's feet on the exact same Y-row (`y = cell_h - 1`) so characters never float or sink when switching from `idle` to `walk`.
- **Forgiving Hitboxes:** Gameplay collision `pygame.Rect` should be slightly **smaller** than the rendered sprite (`~65–75%` of display width/height, centered near the lower body) so dodging bullets feels fair and responsive like *Soul Knight*.

Related: [[Animation Standards]] · [[Sprite and Texture Generation Workflow]] · [[2D VFX and Feedback Workflow]]

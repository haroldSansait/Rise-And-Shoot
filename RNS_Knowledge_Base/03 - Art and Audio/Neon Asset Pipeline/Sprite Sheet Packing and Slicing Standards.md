---
tags: [neon, pipeline, sprite-sheets, grid-specs]
updated: 2026-11-30
---

# Sprite Sheet Packing and Slicing Standards

Every sprite sheet in `assets/sprites/` follows a deterministic grid contract so `SpriteAnimator` and `AssetManager` in `core/assets.py` ([[Animation Standards]]) can slice and pre-cache every character, prop, and VFX cleanly.

## 1. Standard Character Sheet Layout

Standard 4x4 sheets (Jaredians, `hero_sheet.png`, Boss Mech P2 & P3) use **4 columns x 4 rows** (`margin=0`, `spacing=0`):

| Row | Animation State | Col 0 | Col 1 | Col 2 | Col 3 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **0** | `idle` (loop, 6 FPS) | Neutral stance | Subtle breathe down 1px | Neutral + visor glint | Subtle breathe up |
| **1** | `walk` (loop, 10 FPS) | Left foot forward | Passing neutral (up 1px) | Right foot forward | Passing neutral (up 1px) |
| **2** | `attack` (once, 14 FPS) | Telegraph / raise weapon | Flash / fire recoil | Follow-through | Recover to neutral |
| **3** | `hit` / `death` (once, 10 FPS) | Knockback flash frame | Stagger / tilt | Dissolve / collapse | Vaporized sparks |

Playable vessels (`harold`, `mj`, `bai`, `dale`) add 2 extra rows at the top (`dormant` on Row 0, `eyes_ignite` on Row 1) and pack `ability` / `hit` / `death` onto Row 5 (`4 cols x 6 rows`).

*(Facing convention: **ALL sprites are authored facing RIGHT**. Left-facing frames are generated automatically at load time via `pygame.transform.flip(frame, True, False)`.)*

---

## 2. Canonical File Dimensions (`PIXEL_SCALE = 2`)

| Asset File | Native Cell | Grid (`Cols x Rows`) | In-Game Scale | Display Size |
| :--- | :---: | :---: | :---: | :---: |
| `assets/sprites/ghost_sheet.png` | `24x24` | `4 x 3` | `2x` | `48 x 48` |
| `assets/sprites/harold_sheet.png` · `mj_sheet.png` · `bai_sheet.png` · `dale_sheet.png` | `24x24` | `4 x 6` | `2x` (+ `4x` menu showcase) | `48 x 48` (`96 x 96`) |
| `assets/sprites/hero_sheet.png` | `24x24` | `4 x 4` | `2x` | `48 x 48` |
| `assets/sprites/jaredian_scout.png` · `_trooper.png` · `_guard.png` | `24x24` | `4 x 4` | `2x` | `48 x 48` |
| `assets/sprites/jaredian_brute.png` | `32x32` | `4 x 4` | `2x` | `64 x 64` |
| `assets/sprites/jared_human_sheet.png` | `32x32` | `4 x 5` | `2x` | `64 x 64` |
| `assets/sprites/jaredian_general_p2.png` · `p3.png` | `48x48` | `4 x 4` | `2x` | `96 x 96` |
| `assets/sprites/jared_cutscene_sheet.png` | `64x64` | `4 x 2` | `3x` | `192 x 192` |
| `assets/sprites/jareds_mask.png` | `24x24` | `4 x 1` | `2x` | `48 x 48` |
| `assets/sprites/summon_npa_soldier.png` · `summon_jett.png` | `24x24` | `4 x 3` / `4 x 4` | `2x` | `48 x 48` |
| `assets/sprites/summon_kanlaon.png` | `48x48` | `4 x 2` | `2x` | `96 x 96` |
| `assets/sprites/weapons.png` | `24x12` | `2 x 9` | `2x` (`36x18` icon) | `48 x 24` |
| `assets/tiles/dungeon_tileset.png` | `24x24` | `8 x 4` | `2x` (`1x` UI icons) | `48 x 48` (`24 x 24`) |
| `assets/tiles/dungeon_props.png` | `24x24` | `4 x 5` | `2x` | `48 x 48` |
| `assets/tiles/lobby_tileset.png` | `24x24` (+ `48x48` portal) | `240 x 144` px | `2x` | `48 x 48` (`96 x 96` portal) |
| `assets/vfx/projectiles.png` | `12x12` | `4 x 10` | `2x` | `24 x 24` |
| `assets/vfx/effects.png` | `24x24` | `4 x 6` | `2x` (`4x` barrel blast) | `48 x 48` (`96 x 96`) |
| `assets/vfx/ability_vfx.png` | `24x24` | `4 x 5` | `2x–4x` | `48–96 px` |

## 3. Anchor & Hitbox Rules
- **Feet Baseline:** Align every frame's feet on the exact same bottom baseline so characters never float or sink when switching from `idle` to `walk`.
- **Forgiving Hitboxes:** Gameplay collision `pygame.Rect` is smaller than the rendered sprite (e.g., `28x30` for Player/Scout, `44x48` for Brute, `44x50` for Boss P1, `68x74` for Boss Mech P2/P3) so dodging bullets feels fair and responsive like *Soul Knight*.

Related: [[Animation Standards]] · [[Sprite and Texture Generation Workflow]] · [[2D VFX and Feedback Workflow]]

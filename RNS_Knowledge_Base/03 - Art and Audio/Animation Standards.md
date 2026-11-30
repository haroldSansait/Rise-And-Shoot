---
tags: [art, animation, pygame, sprites]
updated: 2026-11-30
---

# Animation Standards — Applying Animations to Sprites in Pygame

This note defines the exact, performance-safe pattern for loading sprite sheets, slicing frames, flipping, scaling, and animating every entity in **Rise and Shoot**. The reference implementation is `core/assets.py` (`slice_row`, `SpriteAnimator`, `AssetManager`).

## 1. Golden Rules (Checked in Code Analysis)
1. **Load Once Before the Loop:** `pygame.image.load(os.path.join(...)).convert_alpha()` runs **after** `pygame.display.set_mode()`, inside `AssetManager.__init__()` — NEVER inside `update()` or `draw()`.
2. **Use `subsurface()` for Zero-Copy Slicing:** `sheet.subsurface(pygame.Rect(col * w, row * h, w, h))`, then immediately scale into a separate surface.
3. **Pre-Scale, Pre-Flip, Pre-Flash & Pre-Stealth at Load Time:** Never call `pygame.transform.scale()` / `flip()` or build masks every frame. `slice_row()` builds `right`, `left`, `right_flash`, `left_flash` (and `right_stealth`, `left_stealth` for Dale) exactly once.
4. **Always `dt`-Driven:** Advance frame timers by `dt` seconds, never by frame count — a `10 FPS` walk runs identically at any refresh rate.
5. **Anchor at `midbottom`:** Keep feet locked to the hitbox bottom when switching frames or states.
6. **Never mutate a shared frame in place** — `subsurface()` shares pixels with the parent sheet.

---

## 2. Canonical Implementation (`core/assets.py`)

```python
def slice_row(sheet, row, frame_w, frame_h, count,
              scale=settings.PIXEL_SCALE, start_col=0,
              with_flash=True, with_stealth=False) -> dict:
    """Slice one row via subsurface(), integer-scale, and pre-cache flips, flashes & stealth."""
    ...
    return {"right": [...], "left": [...],
            "right_flash": [...], "left_flash": [...],            # when with_flash
            "right_stealth": [...], "left_stealth": [...]}        # when with_stealth


class SpriteAnimator:
    def __init__(self, animations: dict, default_state: str = "idle") -> None: ...
    def set_state(self, new_state: str, force_reset: bool = False) -> None: ...   # ignores unknown states
    def set_facing(self, dx: float) -> None: ...                                   # "right" / "left"
    def update(self, dt: float) -> None: ...                                       # dt-driven frame advance, loop / finished
    def get_image(self, flash: bool = False, stealth: bool = False) -> pygame.Surface:
        # flash -> white silhouette; stealth -> pre-tinted translucent copy; else normal frame
```

`animations[state] = {"right": [...], "left": [...], "fps": 8.0, "loop": True, ...}`. `AssetManager.create_animator(key, default_state=...)` returns a fresh `SpriteAnimator` that shares the pre-cached frame lists.

---

## 3. Animation State Tables

### Standard 4x4 Sheets (Jaredians, Hero, Mech Phases 2 & 3)
| State | Row | Frames | FPS | Loop? | Trigger |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `idle` | `0` | 4 | 6 | Yes | Not moving / not attacking |
| `walk` | `1` | 4 | 10 | Yes | Moving |
| `attack` | `2` | 4 | 14 | No | Firing / charge telegraph, returns to `idle`/`walk` |
| `hit` | `3` (cols 0–1) | 2 | 12 | No | Brief recoil |
| `death` | `3` (cols 0–3) | 4 | 10 | No | Plays once on `hp <= 0`, then removes entity |

### Playable Vessel Sheets (`harold`, `mj`, `bai`, `dale` — 6 rows x 4 cols)
| State | Row / Cols | Frames | FPS | Loop? | Trigger |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `dormant` | `0` | 4 | 4 | Yes | Standing on a Lobby pedestal, eyes dark |
| `eyes_ignite` | `1` | 4 | 9 | No | Ghost possession dive lands |
| `idle` | `2` | 4 | 6 | Yes | Not moving |
| `walk` | `3` | 4 | 10 | Yes | Moving |
| `attack` | `4` | 4 | 14 | No | Firing / melee swing |
| `ability` | `5` (cols 0–1) | 2 | 10 | No | Signature ability cast |
| `hit` | `5` (col 2) | 1 | 12 | No | Damage taken |
| `death` | `5` (cols 2–3) | 2 | 8 | No | `hp <= 0` |

Dale's sheet (`dale_sheet.png`) is sliced with `with_stealth=True`; while **Dark Mode** is active the player draws `get_image(stealth=True)` and his Glock / Sniper use the `*_stealth` weapon copies.

### Jaredian General — Phase 1 Human Form (`jared_human_sheet.png`, `32x32`, 5 rows)
| State | Row / Cols | Frames | FPS | Loop? |
| :--- | :---: | :---: | :---: | :---: |
| `idle` | `0` | 4 | 6 | Yes |
| `walk` | `1` | 4 | 9 | Yes |
| `pistol_shoot` / `attack` | `2` | 4 | 14 | No |
| `command_groom` | `3` | 4 | 10 | No |
| `hit` / `death` | `4` (cols 0–1) | 2 | 12 / 8 | No |
| `mount` | `4` (cols 2–3) | 2 | 8 | No |

### Intro Cutscene Portrait (`jared_cutscene_sheet.png`, `64x64`, drawn at `3x`)
| State | Row | Frames | FPS | Loop? | Used for |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `talk_idle` | `0` | 4 | 8 | Yes | `"What can you offer?"` |
| `talk_gesture` | `1` | 4 | 9 | Yes | `"It's time to rise and shine, my love."` |

### Summons, Mask & Lobby Props
| Asset | States / Frames |
| :--- | :--- |
| `npa_soldier` (`24x24`) | `idle` 6 FPS, `walk` 10 FPS, `shoot` 14 FPS (no loop) |
| `jett` (`24x24`) | `idle` 8, `wind_dash` 14, `throw_knives` 16 (no loop), `vanish` 12 (no loop) |
| `kanlaon` (`48x48`) | `erupt_idle` 7 FPS, `spew_lava` 12 FPS (no loop) |
| `ghost` (`24x24`) | `float_idle` 6, `float_move` 10, `possess_dive` 14 (no loop) |
| `jareds_mask` (`24x24`) | 4-frame floating glow (loot drop, Trophy Pedestal, Victory badge) |
| `dungeon_props.png` | Machinery (generator / server / turbine) 4 frames each; barrel idle / flash; medkit 2 frames |
| `lobby_tileset.png` | Torches 4 frames (`8` ticks/s), consoles 4 frames (`4` ticks/s), banners 3, portal 4 frames |

---

## 4. Non-Destructive Hit-Flash, Stealth & Boss Form Swaps

### Pure White Hit-Flash
```python
def make_hit_flash(surface):
    mask = pygame.mask.from_surface(surface)
    return mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)).convert_alpha()
```
Pre-generated per frame in `slice_row()`; when `hit_flash_timer > 0` (`HIT_FLASH_DURATION = 0.08s`) `get_image(flash=True)` returns the cached silhouette. Zero per-frame allocation.

### Stealth Copy (Dale only)
```python
def make_stealth_copy(surface, alpha=92):
    copy = surface.copy()
    tint = pygame.Surface(copy.get_size(), pygame.SRCALPHA)
    tint.fill((190, 145, 255, alpha))
    copy.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return copy.convert_alpha()
```
Generated once at load for every Dale frame and for the Glock 17 / Sniper Rifle held-weapon sprites (`idle_stealth`, `fire_stealth`, and flipped variants).

### Boss Form Swaps
The General uses **separate pre-built animation sets** rather than runtime palette swaps:
- Phase 1 -> `jared_human` (Human Form)
- Phase 2 (HP `<= 66%`) -> `general_p2` (open-cockpit Battle Mech)
- Phase 3 (HP `<= 33%`) -> `general_p3` (Overdrive Mech, animation clock `1.3x`)

A brief `phase_pulse_timer` flicker (`0.65–0.70s`) plus `boss_phase.wav` marks each transition.

Related: [[Sprite Sheet Packing and Slicing Standards]] · [[2D VFX and Feedback Workflow]] · [[Boss Fight Design]]

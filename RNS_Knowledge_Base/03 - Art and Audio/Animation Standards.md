---
tags: [art, animation, pygame, sprites]
updated: 2026-11-28
---

# Animation Standards — Applying Animations to Sprites in Pygame

This note defines the exact, performance-safe pattern for loading sprite sheets, slicing frames, flipping, scaling, and animating every entity in **Rise and Shoot**.

## 1. Golden Rules (Checked in Code Analysis)
1. **Load Once Before the Loop:** Call `pygame.image.load(os.path.join(...)).convert_alpha()` **after** `pygame.display.set_mode()`, inside startup/AssetManager—NEVER inside `update()` or `draw()`.
2. **Use `subsurface()` for Zero-Copy Slicing:** Slice grid cells using `sheet.subsurface(pygame.Rect(col * w, row * h, w, h))`.
3. **Pre-Scale & Pre-Flip at Load Time:** Never call `pygame.transform.scale()` or `pygame.transform.flip()` every frame at 60 FPS. Pre-build `frames_right` and `frames_left` once when loading!
4. **Always `dt`-Driven:** Advance frame timers by `dt` seconds (`self.timer += dt`), never by frame count—so a `10 FPS` walk cycle runs identically at 60 Hz or 144 Hz.
5. **Anchor at `midbottom`:** Keep feet locked cleanly to the hitbox bottom when switching frames or states.

---

## 2. Canonical `SpriteAnimator` Implementation

```python
import os
import pygame

def slice_row(sheet: pygame.Surface, row: int, frame_w: int, frame_h: int,
              count: int, scale: int = 3) -> dict[str, list[pygame.Surface]]:
    """Slice one animation row, integer-scale it, and pre-cache left/right flips."""
    right_frames = []
    left_frames = []
    for col in range(count):
        rect = pygame.Rect(col * frame_w, row * frame_h, frame_w, frame_h)
        raw = sheet.subsurface(rect)
        scaled = pygame.transform.scale(raw, (frame_w * scale, frame_h * scale))
        right_frames.append(scaled)
        left_frames.append(pygame.transform.flip(scaled, True, False))
    return {"right": right_frames, "left": left_frames}


class SpriteAnimator:
    def __init__(self, animations: dict[str, dict], default_state: str = "idle"):
        # animations[state] = {"right": [...], "left": [...], "fps": 8, "loop": True}
        self.animations = animations
        self.state = default_state
        self.facing = "right"
        self.frame_index = 0
        self.timer = 0.0
        self.finished = False

    def set_state(self, new_state: str, force_reset: bool = False) -> None:
        if new_state != self.state or force_reset:
            self.state = new_state
            self.frame_index = 0
            self.timer = 0.0
            self.finished = False

    def set_facing(self, dx: float) -> None:
        if dx > 0.01:
            self.facing = "right"
        elif dx < -0.01:
            self.facing = "left"

    def update(self, dt: float) -> None:
        anim = self.animations[self.state]
        frames = anim[self.facing]
        frame_duration = 1.0 / anim["fps"]
        self.timer += dt
        while self.timer >= frame_duration:
            self.timer -= frame_duration
            if self.frame_index + 1 < len(frames):
                self.frame_index += 1
            elif anim.get("loop", True):
                self.frame_index = 0
            else:
                self.finished = True
                break

    def get_image(self) -> pygame.Surface:
        return self.animations[self.state][self.facing][self.frame_index]
```

---

## 3. Animation State Machine & Timing Table

| State | Row Index | Frame Count | FPS | Loop? | Trigger Condition |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `idle` | `0` | 4 | 6 FPS | Yes | Velocity == 0 and not attacking |
| `walk` | `1` | 4 | 10 FPS | Yes | Moving (`dx != 0` or `dy != 0`) |
| `attack` | `2` | 4 | 14 FPS | No | Firing weapon / charge telegraph -> returns to `idle`/`walk` on finish |
| `hit` | `3` (cols 0–1) | 2 | 12 FPS | No | Brief recoil when taking damage |
| `death` | `3` (cols 0–3) | 4 | 10 FPS | No | Plays once on `hp <= 0`, then removes entity |

---

## 4. Non-Destructive Hit-Flash & Boss Phase Color Shift
Because `subsurface()` shares pixel memory with the parent sheet, **never modify a frame in place**. Instead:

### Pure White Hit-Flash (Boss Phase 3 & Enemies)
Pre-generate a white silhouette mask per frame at load time (or on demand using `pygame.mask.from_surface(frame).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))`):
```python
def make_hit_flash(surface: pygame.Surface) -> pygame.Surface:
    mask = pygame.mask.from_surface(surface)
    return mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)).convert_alpha()
```
When `hit_flash_timer > 0`, blit the pre-cached white flash surface for `0.08s`! Zero per-frame allocation, ultra-crisp arcade feel.

### Boss Phase 2 Color Shift
Pre-load two sheets (or generate a palette-swapped `Surface` once at load time in `assets.py`):
- `boss_general_p1.png` (Crimson & Steel)
- `boss_general_p2.png` (Enraged Violet & Gold)
When Boss HP drops below `66%`, swap `boss.animator` to the Phase 2 frame set cleanly.

Related: [[Sprite Sheet Packing and Slicing Standards]] · [[2D VFX and Feedback Workflow]] · [[Boss Fight Design]]

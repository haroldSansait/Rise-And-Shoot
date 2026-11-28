---
tags: [neon, pipeline, licensing, credits, opengameart]
updated: 2026-11-28
---

# Asset Import, Licensing and CREDITS Pipeline

Compliance here directly protects **10% of Progress Weight** and **10 Grading Rubric Points** ([[Progress Scoring and Rubric]]).

## 1. Approved Asset Origins
Every single image, sprite, tile, sound effect, and music track MUST come from one of two sources:
1. **Original Team Art / Audio:** Hand-drawn or generated via our team's `tools/generate_assets.py` / `tools/generate_sfx.py` scripts.
2. **OpenGameArt.org** strictly under **CC0**, **OGA-BY**, or **CC-BY** licenses.
- **FORBIDDEN:** Unlicensed Google Images, copyrighted sprites ripped from commercial games (e.g., actual *Soul Knight* sprites), or uncredited tracks.

## 2. Pygame Path & Loading Standard (Code Analysis Requirement)
```python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

def load_image(subfolder: str, filename: str, alpha: bool = True) -> pygame.Surface:
    path = os.path.join(ASSETS_DIR, subfolder, filename)
    img = pygame.image.load(path)
    return img.convert_alpha() if alpha else img.convert()
```
- **Never** use hardcoded absolute paths like `C:\Users\...\assets\hero.png`.
- **Always** use `os.path.join` relative to `__file__` so the Clean-Copy ZIP test passes on the instructor's computer.
- **Always** call `.convert_alpha()` for sprites with transparency and `.convert()` for opaque backgrounds, **after** `pygame.display.set_mode()`.

## 3. Mandatory `assets/CREDITS.txt` Template
Keep `assets/CREDITS.txt` updated immediately whenever any file is added to `assets/`:

```text
RISE AND SHOOT — ASSET CREDITS & LICENSE REGISTER
==================================================

[SPRITES & TILESETS]
- assets/sprites/hero_sheet.png
  Author: Rise and Shoot Team (Original Art via tools/generate_assets.py)
  License: Original Team Asset (CC0)
  Source: In-house

- assets/sprites/jaredian_scout.png
- assets/sprites/jaredian_trooper.png
- assets/sprites/jaredian_guard.png
- assets/sprites/jaredian_brute.png
- assets/sprites/jaredian_general_p1.png
- assets/sprites/jaredian_general_p2.png
  Author: Rise and Shoot Team (Original Art via tools/generate_assets.py)
  License: Original Team Asset (CC0)
  Source: In-house

- assets/tiles/dungeon_tileset.png
- assets/vfx/projectiles.png
- assets/vfx/effects.png
  Author: Rise and Shoot Team (Original Art via tools/generate_assets.py)
  License: Original Team Asset (CC0)
  Source: In-house

[AUDIO / SFX]
- assets/sfx/<filename>.wav
  Author: <Author Name or Team>
  License: <CC0 / OGA-BY / CC-BY 3.0 / Original Team Asset>
  Source: <Exact OpenGameArt URL or In-house>
```

Related: [[Neon Pipeline Hub]] · [[Mandatory Rules]] · [[Testing and Code Analysis Checklist]]

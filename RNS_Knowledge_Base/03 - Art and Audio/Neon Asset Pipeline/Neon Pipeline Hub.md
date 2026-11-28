---
tags: [neon, pipeline, assets, art, workflow]
updated: 2026-11-28
---

# Neon Asset Pipeline Hub

This pipeline defines **exactly how we direct Neon** (our AI coding agent in Antigravity IDE) to generate, clean, pack, verify, and integrate every 2D texture, sprite sheet, and VFX asset for **Rise and Shoot** without breaking the course's Python/Pygame rules.

## Pipeline Architecture
```text
[1. Art Spec & Palette]  (Art Direction.md + Enemy Roster.md)
           │
           ▼
[2. Asset Generation by Neon]  ──►  Sprite and Texture Generation Workflow
    ├── Track A: Procedural Pixel-Art Baker (tools/generate_assets.py using pygame.Surface -> PNG)
    └── Track B: Generated/External PNG + Python Grid Cleaner & Palette Quantizer
           │
           ▼
[3. Sheet Packing & Validation]  ──►  Sprite Sheet Packing and Slicing Standards
    └── Strict uniform grid, transparent RGBA, contact sheet preview check
           │
           ▼
[4. Runtime Animation Wiring]  ──►  Animation Standards + 2D VFX and Feedback Workflow
    └── Load once -> .convert_alpha() -> subsurface() -> pre-scale & pre-flip -> dt SpriteAnimator
           │
           ▼
[5. Licensing & CREDITS Audit]  ──►  Asset Import, Licensing and CREDITS Pipeline
    └── Log every file in assets/CREDITS.txt + clean-copy ZIP test
```

## Sub-Documents
1. [[Sprite and Texture Generation Workflow]] — How Neon generates pixel-art sprites & tile textures reliably.
2. [[Sprite Sheet Packing and Slicing Standards]] — Grid dimensions, row layouts, padding, and validation rules.
3. [[2D VFX and Feedback Workflow]] — Projectiles, muzzle flashes, sparks, spikes, portals, hit-flash, and screen shake.
4. [[Asset Import, Licensing and CREDITS Pipeline]] — Course compliance, `os.path`, OpenGameArt fallback, and `CREDITS.txt`.

## Why Track A (`tools/generate_assets.py`) Is Our Secret Weapon
- **100% Original Team Art:** Zero copyright/license ambiguity for the rubric!
- **Pixel-Perfect Grid Alignment:** Every frame lands on exact `(col * w, row * h)` pixels with true `0` alpha backgrounds—no AI smear, no uneven frame drift, no blurry anti-aliasing.
- **Instant Iteration:** Want the Jaredian General's Phase 2 armor to be violet instead of crimson, or want the Hero's visor brighter? Neon updates 3 color constants in `tools/generate_assets.py`, re-runs it in 0.2 seconds, and every frame updates cleanly!
- **Zero Extra Dependencies:** Uses `pygame.Surface((w, h), pygame.SRCALPHA)` + `pygame.image.save(surf, path)` — works right inside the exact Python + Pygame setup already in Antigravity!

Related: [[Art Direction]] · [[Animation Standards]] · [[AI Agents and Tools]]

---
tags: [neon, pipeline, sprites, textures, generation]
updated: 2026-11-28
---

# Sprite and Texture Generation Workflow (Neon)

There are **two approved ways** to make Neon generate textures and sprites for **Rise and Shoot**. **Track A** is the default for speed, crispness, and perfect animation alignment; **Track B** is used if you import external/AI-drawn pixel art and need Neon to clean and slice it for Pygame.

---

## Track A (Primary): Deterministic Pygame Pixel-Art Baker (`tools/generate_assets.py`)

Neon writes and runs an offline generator script (`tools/generate_assets.py`) that paints pixel-grid art directly onto transparent `pygame.Surface` grids and saves production `.png` sprite sheets into `assets/`.

### How It Works
1. Define a **color legend dictionary** mapped strictly to [[Art Direction]] hex/RGB tokens:
   ```python
   PALETTE = {
       ".": (0, 0, 0, 0),          # Transparent
       "K": (20, 24, 36, 255),     # 1px Dark Outline
       "B": (46, 124, 246, 255),   # Hero Primary Armor
       "D": (28, 76, 170, 255),    # Hero Armor Shadow
       "C": (56, 242, 255, 255),   # Cyan Visor / Glow
       "W": (255, 255, 255, 255),  # Specular Highlight
   }
   ```
2. Author each character frame as a **pixel-art ASCII matrix** (e.g., `16x16` for standard units, `24x24` for Brute, `32x32` for Jaredian General) OR compose layered modular parts (body + animated leg offsets + weapon recoil + visor pulse) so Walk/Attack frames stay anatomically consistent!
3. Render each matrix onto a `pygame.Surface((w, h), pygame.SRCALPHA)` pixel-by-pixel with `surf.set_at((x, y), rgba)` and blit each frame into its exact `(col * w, row * h)` slot on the master sprite sheet.
4. Save with `pygame.image.save(sheet, os.path.join("assets", "sprites", "hero_sheet.png"))`.
5. **Visual Proof Step (MANDATORY):** Have `tools/generate_assets.py` also save a `4x`-scaled contact sheet (`tools/preview_all_assets.png`) on a dark checkerboard background so you can visually inspect every sprite and tile before accepting Neon's output!

### Procedural Tile Textures (Floors, Walls, Crates, Spikes, Portal)
For dungeon tiles (`assets/tiles/dungeon_tileset.png`, `16x16` per tile):
- **Floor Variants (4 tiles):** Base dark slate `#252A3A` + subtle seeded pixel noise, beveled tile seams, hairline cracks, or metallic floor grate accents so tiled arenas never look flat or repetitive.
- **Walls & Crates (3/4 Top-Down):** Top `10px` lighter cap (`#4A5572`) with 1px bevel highlight + bottom `6px` darker vertical face (`#343C54`) + bottom drop shadow strip.
- **Timed Floor Spikes (3 tiles):** Col 0 = recessed plate (Safe), Col 1 = glowing amber warning dots + tips (Telegraph), Col 2 = gleaming white/silver extended spikes with crimson tips (Active).
- **Exit Portal (5 tiles):** Col 0 = dormant stone ring; Cols 1–4 = rotating glowing cyan/gold vortex animation frames.

---

## Track B (Hybrid): Cleaning External / AI-Generated Sprite Sheets with Neon

If you bring in an AI-generated image or an OpenGameArt sheet that has messy backgrounds, uneven spacing, or mismatched resolutions:

1. **Drop raw image** into `tools/raw_inputs/`.
2. **Direct Neon to run a Pygame cleanup utility (`tools/clean_sheet.py`):**
   - Remove solid background color (flood-fill from corners so interior colors are preserved) -> convert to true alpha `0`.
   - Detect bounding boxes of individual sprites or re-sample onto exact native pixel grid (`16x16`, `24x24`, `32x32`) using nearest-neighbor downscaling.
   - Center each sprite by `midbottom` inside uniform cells (`frame_w x frame_h`) so characters never bob sideways during animations.
   - Enforce palette consistency (snap near-duplicate anti-aliased fringe pixels to `0` alpha or `#141824` outline).
   - Export clean `.png` to `assets/sprites/` and update `assets/CREDITS.txt`.

---

## Neon Quality Gate (Before Accepting Any Generated Asset)
- [ ] Opens cleanly in viewer at `4x` zoom with zero blurry edges or stray halo pixels.
- [ ] Transparent background is true RGBA `(0, 0, 0, 0)` (no white/black/magenta boxes in-game).
- [ ] Hero is unmistakably distinct from all 4 Jaredian tiers at gameplay speed.
- [ ] Enemy bullets pop brightly against every floor tile theme.
- [ ] `tools/generate_assets.py` stays in `tools/` and is **never** imported by `main.py` at runtime.

Related: [[Sprite Sheet Packing and Slicing Standards]] · [[Animation Standards]] · [[Art Direction]]

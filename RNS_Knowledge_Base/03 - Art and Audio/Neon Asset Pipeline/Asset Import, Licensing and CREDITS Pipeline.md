---
tags: [neon, pipeline, licensing, credits, opengameart]
updated: 2026-11-30
---

# Asset Import, Licensing and CREDITS Pipeline

Compliance here directly protects **10% of Progress Weight** and **10 Grading Rubric Points** ([[Progress Scoring and Rubric]]).

## 1. Approved Asset Origins
Every single image, sprite, tile, sound effect, and music track MUST come from one of two sources:
1. **Original Team Art / Audio:** Generated offline via our team's `tools/generate_assets.py` script (`CC0`).
2. **OpenGameArt.org** (or equivalent verified open license) strictly under **CC0**, **OGA-BY**, or **CC-BY** licenses, imported/trimmed via `tools/import_sfx.py`.
- **FORBIDDEN:** Unlicensed Google Images, copyrighted sprites ripped from commercial games (e.g., actual *Soul Knight* sprites), or uncredited tracks.

## 2. Pygame Path & Loading Standard (`core/assets.py`)
```python
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")

def load_image(subfolder: str, filename: str, alpha: bool = True) -> pygame.Surface:
    path = os.path.join(ASSETS_DIR, subfolder, filename)
    img = pygame.image.load(path)
    return img.convert_alpha() if alpha else img.convert()
```
- **Never** use hardcoded absolute paths like `C:\Users\...\assets\hero.png`.
- **Always** use `os.path.join` relative to `PROJECT_ROOT` so the Clean-Copy ZIP test passes on the instructor's computer.
- **Always** call `.convert_alpha()` for sprites with transparency and `.convert()` for opaque backgrounds, **after** `pygame.display.set_mode()`.

## 3. Verified `assets/CREDITS.txt` Register
`rise_and_shoot/assets/CREDITS.txt` is complete and synced with zero `[VERIFY PACK AUTHOR & LICENSE]` placeholders:
- **Sprites, Weapons, Summons, Tilesets & VFX:** Original Team Asset (`CC0`, via `tools/generate_assets.py`) — includes all 4 vessels, Ghost, 4 Jaredian tiers, `jared_human_sheet.png`, `jaredian_general_p2.png`/`p3.png`, `jared_cutscene_sheet.png`, `jareds_mask.png`, `dungeon_props.png`, `lobby_tileset.png`, `weapons.png`, and `vfx/*.png`.
- **BGM (3 tracks):**
  - `assets/bgm/8bit Bossa.mp3` — **Joth** (`CC0`)
  - `assets/bgm/Battle in the winter.mp3` — **jobromedia** (`CC-BY 3.0`)
  - `assets/bgm/Orbital Colossus_0.mp3` — **Matthew Pablo** (`CC-BY 3.0`)
- **SFX (35 `.wav` cues):** *RPG Pixel SFX* pack by **Helton Yan** (`CC-BY 4.0`), trimmed to 44.1kHz 16-bit stereo PCM via `tools/import_sfx.py`. Full cue-by-cue list is documented in [[SFX Library]].

Related: [[Neon Pipeline Hub]] · [[SFX Library]] · [[Mandatory Rules]] · [[Testing and Code Analysis Checklist]]

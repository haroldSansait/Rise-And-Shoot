---
tags: [history, retrospective]
updated: 2026-11-30
---

# Lessons Learned

Use this note to capture technical takeaways during development—these double as ready-made talking points for each team member's final submission reflection.

## Architecture & Pygame Takeaways
- **Data-Driven `LEVEL_CONFIGS` Beat Copy-Pasted Levels:** Keeping all 5 extended scrolling chambers in `core/settings.py` lets `scenes/level.py` stay reusable, debuggable, and compliant with the zero copy-paste rule.
- **Pre-Cache Flips, Integer Scales, Hit-Flashes & Stealth Copies Once:** Calling `pygame.transform.scale()`, `flip()`, or mask generation inside the game loop wastes CPU and creates stutter; pre-computing them in `core/assets.py` keeps 60 FPS rock-solid.
- **Deterministic Pixel-Art Baker (`tools/generate_assets.py`):** Generating crisp RGBA PNG sheets via Pygame `Surface` avoids misaligned AI frames and guarantees clean `CC0` original-art compliance for `CREDITS.txt`.
- **Non-Blocking `dt` BGM Crossfades:** Avoiding `pygame.mixer.music.fadeout()` blocking calls and instead stepping `_bgm_fade_level` by `dt` in `AssetManager.update_music(dt)` keeps menu and scene transitions instant and responsive.
- **Float Damage Precision & HUD Formatting:** Rounding `Player.take_damage()` drift to 2 decimals and formatting HUD text via `format_stat()` prevents raw float artifacts (`8.8999999`) when scaling enemy damage by `1.1x`, `1.2x`, `1.35x`, `1.5x`.
- **Dynamic Modal Sizing:** Computing `VictoryScreen` loot badge dimensions from rendered text + icon widths guarantees zero text overflow across resolutions.

Related: [[Implementation Logs]] · [[Testing and Code Analysis Checklist]]

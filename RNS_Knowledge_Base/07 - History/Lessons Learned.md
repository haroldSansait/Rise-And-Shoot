---
tags: [history, retrospective]
updated: 2026-11-28
---

# Lessons Learned

Use this note to capture technical takeaways during development—these double as ready-made talking points for each team member's final submission reflection.

## Early Architecture Takeaways
- **Single-Screen Chambers Beat Procedural Dungeons for 2-Week Scopes:** Data-driven `LEVEL_CONFIGS` in `settings.py` keep `level.py` compact, debuggable, and compliant with the zero copy-paste rule.
- **Pre-Cache Flips & Integer Scales Once:** Calling `pygame.transform.scale()` or `flip()` inside the game loop wastes CPU and creates stutter; pre-computing frames at load time keeps 60 FPS rock-solid.
- **Deterministic Pixel-Art Baker (`tools/generate_assets.py`):** Generating crisp RGBA PNG sheets via Pygame `Surface` avoids misaligned AI frames and guarantees clean `CC0`/original-art compliance for `CREDITS.txt`.

*(Append Week 2 & Playtest takeaways below as we build.)*

Related: [[Implementation Logs]] · [[Testing and Code Analysis Checklist]]

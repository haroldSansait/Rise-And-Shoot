---
tags: [development, bugs, issues]
updated: 2026-11-30
---

# Known Issues & Risk Mitigations

## Active Bugs & Technical Debt
*(No active runtime bugs. Minor architectural debt tracked below for post-submission cleanup if desired.)*

| ID | Severity | File / Area | Symptom / Note | Status |
| :--- | :---: | :--- | :--- | :--- |
| TD-1 | Low | `entities/enemies.py`, `scenes/boss.py`, `ui/screens.py` | Several runtime modules exceed the `~350–400` line target in [[Clean Code and Architecture Standards]] due to Phase 1–3 Boss patterns, cutscene/loot sub-states, and Settings/Credits/Controls modals. | Deferred (working cleanly; no refactor needed before Dec 8 freeze) |

---

## Pre-Identified Design Risks & Implemented Mitigations
1. **Auto-aim angle edge cases:**
   - *Implemented:* Cleanly falls back to firing along the player's last facing direction when no target is inside `AUTO_AIM_RANGE = 440 px`, plus full manual mouse-aim via Left Click (`Camera.screen_to_world()`).
2. **Complex animations & stealth/flash states:**
   - *Implemented:* All frames, horizontal flips, white hit-flash silhouettes, and Dale's stealth alpha copies are pre-cached once at load time in `core/assets.py`.
3. **Boss Phase 2/3 minion spawning & orb barrages causing arena clutter:**
   - *Implemented:* Active minion cap reduced to `3` (`1–2` in P2, `2` in P3), Phase 3 orb barrage fires once per cycle, pulse intervals widened (`0.35s` P2 / `0.28s` P3), and a `1.7s` recovery window follows every barrage.

Related: [[Testing and Code Analysis Checklist]] · [[Combat Mechanics]] · [[Boss Fight Design]]

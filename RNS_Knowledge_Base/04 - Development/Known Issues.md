---
tags: [development, bugs, issues]
updated: 2026-11-28
---

# Known Issues & Risk Mitigations

## Active Bugs
*(None logged yet — add bugs here during Week 2 development and peer playtesting.)*

| ID | Severity | File / Area | Symptom | Fix / Status |
| :--- | :---: | :--- | :--- | :--- |
| — | — | — | No active bugs yet | — |

---

## Pre-Identified Design Risks & Approved Fallbacks
From our approved Design Document:
1. **Auto-aim angle edge cases (shooting through walls or jittering between equidistant enemies):**
   - *Mitigation:* Add slight target stickiness (`20 px` hysteresis) or fall back cleanly to firing in the player's last facing direction when no target is in range.
2. **Complex 4-frame animations slowing down schedule:**
   - *Fallback:* Ship crisp 2-frame walk cycles with pre-cached horizontal `pygame.transform.flip` first, then expand to 4 frames before Dec 8 freeze.
3. **Boss Phase 2 minion spawning causing arena clutter:**
   - *Fallback:* Cap live minions to `2` max, or swap minion summon for a 6-way rotating plasma ring + faster aimed spread.

Related: [[Testing and Code Analysis Checklist]] · [[Combat Mechanics]] · [[Boss Fight Design]]

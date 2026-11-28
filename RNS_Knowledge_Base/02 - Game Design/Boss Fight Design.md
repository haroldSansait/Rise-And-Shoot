---
tags: [design, boss, jaredian-general]
updated: 2026-11-28
---

# Final Boss Fight — Jaredian General

- **Unlock Requirement:** Strictly locked until **Level 5 (Command Gate)** is cleared (`boss_unlocked == True`).
- **Module:** `boss.py`
- **Arena Layout:** Symmetrical command chamber with 4 destructible-looking (solid) corner cover pillars and an open central arena so bullet patterns remain fair and readable.
- **Health Bar:** Drawn at top-center of screen using `pygame.draw.rect` (dark backing frame + dynamic crimson/gold fill bar proportional to `boss.hp / boss.max_hp` + phase tick markers at 66% and 33% + `"JAREDIAN GENERAL"` label).

---

## Three-Phase Encounter Design

### Phase 1 — Tactical Command (`100%` to `66%` HP)
- **Visual State:** Standard crimson & dark-steel General sprite.
- **Movement:** Slow, steady lateral hover/stride across upper-mid arena.
- **Attack Pattern:** Slow, readable **4-way / 8-way radial plasma burst** every `1.8s`.
- **Design Goal:** Let the player read the General's rhythm, learn bullet speed, and use the 4 cover pillars.

### Phase 2 — Overclocked Assault (`66%` to `33%` HP)
- **Transition Cue:** Brief `0.5s` pulse + `boss_phase.wav` SFX + **General changes color** (swaps to enraged violet/crimson-gold sprite palette).
- **Movement:** Faster repositioning (`1.35x` speed) between arena anchor points.
- **Attack Patterns (Alternating):**
  1. Faster **aimed 3-shot plasma spread** directed at player position.
  2. **Reinforcement Call** (spawns 2 Jaredian Scouts, capped at max 2 alive at once so the room never floods) — *Fallback: replace with a 6-way rotating ring burst if minion pacing feels crowded*.

### Phase 3 — Desperation Protocol (`33%` to `0%` HP)
- **Transition Cue:** Intense energy flare + `boss_phase.wav` + faster animation cycle.
- **Visual Feedback:** **Boss flashes bright white on every hit** (`0.08s` hit-flash overlay) so every landed shot feels punchy and unmistakable.
- **Attack Patterns (Combined, shorter cooldowns `1.0s`):**
  - Combines **rotating radial bursts** + **rapid aimed 3-shot spreads** + **telegraphed charge dash** across the chamber with a brief `0.7s` recovery window afterward for player counter-fire.

---

## Win & Lose Transitions
- **Boss HP reaches `0`:** Play death burst VFX + defeat SFX -> brief `1.0s` slow-down/beat -> transition to `VICTORY` screen (`screens.py`) -> return to `MAIN_MENU`.
- **Player Lives reach `0`:** Transition to `GAME_OVER` screen with `Retry` (restarts Boss Fight fresh) and `Main Menu`.

Related: [[Enemy Roster]] · [[Combat Mechanics]] · [[2D VFX and Feedback Workflow]] · [[Animation Standards]]

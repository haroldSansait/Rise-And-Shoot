---
tags: [design, boss, jaredian-general]
updated: 2026-11-30
---

# Final Boss Fight — Jaredian General

- **Unlock Requirement:** Strictly locked until **Level 5 (Command Gate)** is cleared (`boss_unlocked == True`).
- **Module:** `scenes/boss.py` (`BossFight`) driving `entities/enemies.py` (`JaredianGeneral`); tuning lives in `BOSS_STATS` in `core/settings.py`.
- **Arena:** `24x16` Command Chamber (`BOSS_ARENA_GRID`) with the scrolling `Camera`, cover, and destructible props so bullet patterns stay fair and readable.
- **Health:** `220 HP`. Phase changes at `66%` and `33%` HP. HP bar drawn with `pygame.draw.rect` plus the `"JAREDIAN GENERAL"` label.
- **Player carry-over:** the player enters with the HP carried from Level 5 and a freshly refilled Silver Shield (see [[Game Loop and State Machine]]).
- **BGM:** `Orbital Colossus_0.mp3` for the cutscene and all three phases.

---

## Sub-States (`BossFight.sub_state`)
`CUTSCENE` -> `COMBAT` -> `LOOT_DROP` -> `LOOT_CLAIMED` -> `VICTORY`

1. **Intro Cutscene:** animated close-up portrait (`jared_cutscene_sheet.png`, `talk_idle` / `talk_gesture`) with typewriter dialogue (`boss_talk.wav` blips): `"What can you offer?"` -> `"It's time to rise and shine, my love."`. `Enter` / `Space` / click completes the line, then advances.
2. **Combat:** three phases below.
3. **Loot Drop:** on defeat a floating **Jared's Mask** (`jareds_mask.png`) drops; walking over it plays `mask_pickup.wav`, calls `progression.claim_jareds_mask()`, and triggers `VICTORY`. The mask then sits on the Lobby **Trophy Pedestal**.

---

## Three-Phase Encounter Design

### Phase 1 — Human Form (`100%` to `66%` HP)
- **Visual:** human General (`jared_human_sheet.png`, `32x32` cells, `44x50` hitbox).
- **Movement:** speed `135`, keeps `175–310 px` spacing and strafes.
- **Attack:** heavy aimed **pistol** bolt (`2` damage, `395 px/s`) with a `0.45s` laser-sight telegraph, every `1.45s`.
- **Design Goal:** let the player read the rhythm and learn bullet speed.

### Phase 2 — Open-Cockpit Battle Mech (`66%` to `33%` HP)
- **Transition Cue:** `boss_phase.wav`, brief pulse, and the sprite swaps to the mech (`jaredian_general_p2.png`, `68x74` hitbox).
- **Movement:** speed `150`, strides along the upper arena.
- **Attack cycle (every `1.32s`, 4 steps):**
  1. **Orb barrage:** `3` pulses of `13` orbs, **`0.35s` between pulses**, rotating half-step offset each ring.
  2. **Dual homing missiles:** `2` per salvo, `2` damage, `265 px/s`, `1.65s` fuse, explosive.
  3. **Aerial Sky-Drop Barrage:** `3` missiles launch straight up and rain onto random arena spots (`0.75s` ground telegraph, `64 px` blast, `2` damage).
  4. **Reinforcements:** summon **`1–2`** Scouts / Troopers (telegraphed `0.8s` red floor rings); if the cap is reached, fires an extra orb barrage instead.

### Phase 3 — Overdrive Mech (`33%` to `0%` HP)
- **Transition Cue:** `boss_phase.wav`, flare, faster animation (`1.3x`), speed `202` (+35%).
- **Fire rate:** cooldown `0.88s` scaling down to `0.50s` as HP approaches `0`.
- **Attack cycle (5 steps):**
  1. **Orb barrage — once per cycle:** `4` pulses of `15` orbs, **`0.28s` between pulses**, `330 px/s`.
  2. Dual homing missiles (`1.1x` speed).
  3. **Aerial Sky-Drop Barrage** with `5` missiles.
  4. & 5. **Reinforcements:** summon **`2`** Jaredians (a Scout + a Trooper — the summon pool also lists Guards, but a 2-unit summon only draws the first two entries); if the cap is reached, the General telegraphs (`0.6s`) a mech **dash** (`415 px/s`, `0.55s`, then `0.55s` recovery) instead.
- **Visual Feedback:** the General flashes pure white on every hit (`0.08s`).

### Orb Barrage Recovery (Phases 2 & 3)
After the **final pulse of every orb barrage** the General waits at least **`1.7s`** (`orb_recovery`) before starting his next attack — a fair window for the player to reposition and counterattack. A new attack cannot begin while a barrage is still firing.

### Minion Reinforcements
| Setting | Value |
| :--- | :--- |
| Max alive at once (`boss_max_minions`) | `3` (includes spawns still telegraphing) |
| Phase 2 summon size | `1–2` (`p2_summon_range`) |
| Phase 3 summon size | `2` (`p3_summon_range`) |
| Spawn telegraph | `0.8s` red floor ring |

### Signature Ability — `Groom`
- Becomes available once HP `<= 85%` (or any time in Phase 2+); cooldown `18s`, **max `3` casts**.
- **Heals `25 HP`** and grants a `15s` buff: `+35%` move speed and `+1` damage to his attacks (pulsing violet/amber aura ring).
- Cast animation `command_groom` (Human) / `attack` (Mech) plus `boss_groom.wav`.

### Summary Table
| Phase | HP Range | Cadence | Signature Threats |
| :---: | :---: | :---: | :--- |
| 1 | `100–66%` | `1.45s` | Aimed 2-dmg pistol bolt |
| 2 | `66–33%` | `1.32s` | 3x13 orb barrage (`0.35s`), dual homing missiles, 3-missile aerial strike, 1–2 minions |
| 3 | `33–0%` | `0.88s -> 0.50s` | 4x15 orb barrage (`0.28s`, once per cycle), 5-missile aerial strike, 2 minions / dash |

---

## Win & Lose Transitions
- **Boss HP reaches `0`:** defeat VFX -> `LOOT_DROP` -> claim Jared's Mask -> `VICTORY` screen (`LOOT OBTAINED: JARED'S MASK`) -> `MAIN_MENU`.
- **Player HP reaches `0`:** `GAME_OVER` with `Retry` (restarts the boss fight at full HP, cutscene included) and `Main Menu`.

Related: [[Enemy Roster]] · [[Combat Mechanics]] · [[2D VFX and Feedback Workflow]] · [[Animation Standards]]

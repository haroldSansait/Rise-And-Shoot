---
tags: [master, workflow, neon, prompt-guide, canonical]
updated: 2026-11-28
---

# Rise and Shoot — Master Knowledge Base & Prompt Workflow

> **Canonical Rule:** Before writing code, generating assets, or modifying any system, **Neon** (and every team member) must read the relevant notes linked here and obey [[Mandatory Rules]].

## 1. Project Identity
- **Title:** Rise and Shoot
- **Genre:** 2D Top-Down Dungeon Shooter (*Soul Knight*-inspired)
- **Pitch:** Fight through five invaded chambers as a lone defender, blasting waves of humanoid Jaredians with auto-aiming firepower to overthrow the Jaredian General.
- **Runtime Stack (STRICT):** Python + `pygame` ONLY, plus Python standard library (`os`, `math`, `random`). No third-party runtime dependencies.
- **Deliverable Window:** November 23 – December 13, 2026 (see [[Project Timeline and Milestones]]).
- **Knowledge Base Root:** `RNS_Knowledge_Base/`

---

## 2. Architecture & System Map
- [[Script Architecture]] — Clean package layout (`core/`, `entities/`, `scenes/`, `ui/`, and thin `main.py`) with strict one-way imports
- [[Game Loop and State Machine]] — `Events -> Update(dt) -> Draw -> Flip`, keyboard-first navigation, overlay screens
- [[Data and Progression System]] — `unlocked` array, `boss_unlocked` flag, data-driven `LEVEL_CONFIGS`

---

## 3. Core Gameplay & Content Map
- [[Combat Mechanics]] — 8-way `dt` movement, nearest-enemy auto-aim via `math.atan2`/`math.hypot`, cover collisions, i-frames
- [[Enemy Roster]] — Playable Vessels (Harold, MJ, Bai, Dale), Jaredian Scout, Trooper, Guard, Brute, Jaredian General
- [[Five-Level Campaign]] — Five progressive extended scrolling chambers (`26x16` to `34x20`), destructibles/traps, portal unlock flow
- [[Boss Fight Design]] — Jaredian General 3-phase encounter (100%–66%–33%–0%), color shift, hit-flash, `pygame.draw.rect` health bar
- [[Difficulty and Progression Curve]] — HP, speed, wave count, and trap timing balance levers

---

## 4. Art, Animation & Neon Asset Pipeline Map
- [[Art Direction]] — Crisp 16-bit pixel art, readable silhouettes, integer scaling only
- [[Animation Standards]] — Uniform sprite sheets, `subsurface()`, `.convert_alpha()`, pre-cached flip/scale, `dt` `SpriteAnimator`
- [[UI Design Standards]] — Uncluttered HUD, greyed-out locked levels, clean overlays
- [[SFX Library]] — `pygame.mixer` event map and license-safe audio sourcing
- [[Visual References]] — *Soul Knight* readability + Hero/Jaredian sprite sheet references
- [[Neon Pipeline Hub]] — End-to-end guide for making Neon generate textures, sprites, and VFX:
  - [[Sprite and Texture Generation Workflow]]
  - [[Sprite Sheet Packing and Slicing Standards]]
  - [[2D VFX and Feedback Workflow]]
  - [[Asset Import, Licensing and CREDITS Pipeline]]

---

## 5. Governance, QA & History Map
- [[Mandatory Rules]] — Non-negotiable technical, academic, and workflow guardrails
- [[Clean Code and Architecture Standards]] — Package boundaries, anti-spaghetti rules, one-way imports, and Pygame hygiene
- [[AI Agents and Tools]] — Exact prompting & safety protocol for Neon in Antigravity IDE
- [[Backup Procedures]] — Pre-edit snapshots, PowerShell Git discipline, clean-copy ZIP test
- [[Testing and Code Analysis Checklist]] — Instructor 6-point code audit + peer playtest checklist
- [[Known Issues]] — Active bugs and edge cases
- [[Progress Scoring and Rubric]] — 100% progress weights & grading criteria
- [[Implementation Logs]] | [[Completed Phases]] | [[Lessons Learned]]

---

## 6. Standard Prompt Templates for Neon

### Template A — Feature Implementation Prompt
```text
Read RNS_Knowledge_Base/04 - Development/Mandatory Rules.md,
RNS_Knowledge_Base/04 - Development/Clean Code and Architecture Standards.md,
RNS_Knowledge_Base/01 - Architecture/Script Architecture.md, and
RNS_Knowledge_Base/02 - Game Design/<TARGET_DOC>.md before editing.

Task: Implement <FEATURE> in <TARGET_FILE>.
Constraints:
- Runtime imports MUST be strictly Python standard library (os, math, random, sys) + pygame.
- Obey one-way package imports (core -> ui / entities -> scenes -> main.py) with zero circular imports.
- All movement, timers, and animations MUST use dt (delta time).
- Do NOT duplicate level code across files; drive differences from core/settings.py data.
- Load all images/sounds once before the main loop using os.path.join and .convert()/.convert_alpha().
- Do NOT touch unrelated files or refactor working screens without explicit approval.
- After finishing, summarize changed files and exact lines so I can review and update Implementation Logs.
```

### Template B — Neon Pixel-Art Sprite & Texture Generation Prompt
```text
Read RNS_Knowledge_Base/03 - Art and Audio/Art Direction.md,
RNS_Knowledge_Base/03 - Art and Audio/Neon Asset Pipeline/Sprite and Texture Generation Workflow.md, and
RNS_Knowledge_Base/03 - Art and Audio/Neon Asset Pipeline/Sprite Sheet Packing and Slicing Standards.md.

Task: Generate/update the pixel-art sprite sheet for <ENTITY_OR_TILESET> via tools/generate_assets.py
and export it to assets/<SUBFOLDER>/<FILENAME>.png.
Specs:
- Native cell size: <16x16 | 24x24 | 32x32 | 64x64> px, transparent RGBA background.
- Row layout: Row 0=Idle (4f), Row 1=Walk (4f), Row 2=Attack (4f), Row 3=Hit/Death (4f).
- Palette: Strictly follow Art Direction.md palette tokens with 1px dark outline.
- Output verification: Render a contact sheet preview to tools/preview_sheet.png and confirm zero stray pixels or clipping.
- Update assets/CREDITS.txt with "Original team art generated via tools/generate_assets.py".
```

### Template C — Applying Animations to Generated Sprites
```text
Read RNS_Knowledge_Base/03 - Art and Audio/Animation Standards.md.

Task: Wire assets/<PATH>.png into <CLASS_NAME> using our SpriteAnimator.
Constraints:
- Load sheet ONCE at startup after pygame.display.set_mode() using .convert_alpha().
- Slice frames with sheet.subsurface(pygame.Rect(col * w, row * h, w, h)).
- Pre-scale with integer pygame.transform.scale() and pre-cache horizontal flips once at load time.
- Advance frames using dt seconds; anchor rect at midbottom to prevent jitter.
- Support hit-flash feedback without mutating the shared base sprite sheet surface.
```

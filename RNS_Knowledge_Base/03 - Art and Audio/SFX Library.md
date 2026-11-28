---
tags: [audio, sfx, pygame-mixer, credits]
updated: 2026-11-28
---

# SFX Library

All audio runs through `pygame.mixer` and is loaded **once at startup** via `os.path.join("assets", "sfx", ...)`. Wrap mixer calls in a safe check so the game never crashes on machines without an audio device.

## Sound Effect Event Map

| File | Trigger Event | Volume | Character / Style |
| :--- | :--- | :---: | :--- |
| `ui_move.wav` | Menu cursor move | `0.35` | Crisp retro tick |
| `ui_select.wav` | Menu confirm (`Enter`) | `0.45` | Punchy synth confirm |
| `ui_locked.wav` | Pressing `Enter` on locked level | `0.40` | Short low buzz |
| `player_shoot.wav` | Hero fires plasma blaster | `0.35` | Tight sci-fi laser pew |
| `enemy_shoot.wav` | Trooper / Boss fires orb | `0.30` | Deeper plasma pulse |
| `enemy_hit.wav` | Bullet hits Jaredian or Boss | `0.40` | Metallic impact pop |
| `enemy_death.wav` | Jaredian defeated | `0.45` | Short crunch/burst |
| `player_hurt.wav` | Hero loses 1 heart | `0.55` | Sharp warning thud |
| `portal_open.wav` | Last wave cleared, exit activates | `0.55` | Rising sci-fi chime |
| `boss_phase.wav` | Jaredian General enters P2 or P3 | `0.65` | Dramatic power-up alarm |
| `victory.wav` | Boss defeated | `0.65` | Short triumphant fanfare |
| `game_over.wav` | Lives hit 0 | `0.55` | Descending power-down tone |

## Sourcing & Procedural Generation
1. **Track A (Zero-License-Risk Original SFX):** Neon can include a lightweight offline Python script (`tools/generate_sfx.py` using stdlib `wave`, `math`, `struct`, `random` only!) to synthesize crisp retro chiptune `.wav` files directly into `assets/sfx/`—100% original team assets!
2. **Track B (OpenGameArt):** Download **CC0 / OGA-BY / CC-BY** `.wav`/`.ogg` packs from OpenGameArt and log every file in `assets/CREDITS.txt` (see [[Asset Import, Licensing and CREDITS Pipeline]]).

Related: [[Asset Import, Licensing and CREDITS Pipeline]] · [[Neon Pipeline Hub]]

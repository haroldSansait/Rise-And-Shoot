---
tags: [audio, sfx, bgm, pygame-mixer, credits]
updated: 2026-11-30
---

# SFX Library

All audio runs through `pygame.mixer` and is loaded **once at startup** by `AssetManager` (`core/assets.py`) using `os.path.join(ASSETS_DIR, "sfx", ...)` (SFX) and `os.path.join(ASSETS_DIR, "bgm", ...)` (music paths). Mixer initialization is wrapped in a safe check so the game never crashes on machines without an audio device. Per-cue volumes live in `SFX_FILES`, and track names in `BGM_FILES`, inside `core/settings.py`.

- **35 SFX cues**, all from the *RPG Pixel SFX* pack by **Helton Yan** (`CC-BY 4.0`), trimmed and converted to `44.1 kHz 16-bit stereo PCM` with `tools/import_sfx.py`.
- **3 BGM tracks** by three different authors (table below).
- Master controls: `Music Volume` (default `0.55`), `SFX Volume` (default `0.80`) via the Settings screen, and the global `M` mute.

## Sound Effect Event Map (35 cues)
Every row: **Author = Helton Yan, License = CC-BY 4.0.** *Pack source file* is the original filename inside `RPG_Pixel_SFX/` (suffix `_HY_PC-001.wav` omitted).


### Core 12 (UI, combat feedback, game flow)

| File | Trigger Event | Volume | Character | Pack Source File | Author / License |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `ui_move.wav` | Menu cursor move | `0.35` | Crisp metallic tick | `UIClick_INTERFACE-Metallic Click` | Helton Yan (CC-BY 4.0) |
| `ui_select.wav` | Menu confirm / pause open | `0.45` | Positive click | `UIClick_INTERFACE-Positive Click` | Helton Yan (CC-BY 4.0) |
| `ui_locked.wav` | Enter on a locked level | `0.40` | Short lock buzz | `UIMisc_INTERFACE-Lock` | Helton Yan (CC-BY 4.0) |
| `player_shoot.wav` | Legacy generic player shot (fallback) | `0.35` | Zap laser | `DSGNMisc_HIT-Zap Laser` | Helton Yan (CC-BY 4.0) |
| `enemy_shoot.wav` | Trooper / Guard shot, boss orb pulses | `0.30` | Dark energy sphere | `DSGNTonl_SKILL RELEASE-Dark Energy Sphere` | Helton Yan (CC-BY 4.0) |
| `enemy_hit.wav` | Bullet hits a Jaredian or the boss | `0.40` | Laser pebble pop | `DSGNMisc_HIT-Laser Pebble` | Helton Yan (CC-BY 4.0) |
| `enemy_death.wav` | Jaredian defeated | `0.45` | Cruncher burst | `DSGNImpt_EXPLOSION-Cruncher` | Helton Yan (CC-BY 4.0) |
| `player_hurt.wav` | Vessel takes damage | `0.55` | Bit kick thud | `DSGNMisc_HIT-Bit Kick` | Helton Yan (CC-BY 4.0) |
| `portal_open.wav` | Sector clear / boss reinforcements spawn | `0.55` | Rising energy riser | `MAGSpel_CAST-Energy Riser` | Helton Yan (CC-BY 4.0) |
| `boss_phase.wav` | General enters Phase 2 or 3 | `0.65` | Strong energy cast | `MAGSpel_CAST-Strong Energy` | Helton Yan (CC-BY 4.0) |
| `victory.wav` | Boss defeated -> Victory screen | `0.65` | Mecha level-up fanfare | `DSGNSynth_BUFF-Mecha Level Up` | Helton Yan (CC-BY 4.0) |
| `game_over.wav` | Player HP reaches 0 | `0.55` | Forced-shutdown explosion | `DSGNImpt_EXPLOSION-Forced Shutdown` | Helton Yan (CC-BY 4.0) |

### Expanded 13 (possession, weapons, melee deflect, abilities)

| File | Trigger Event | Volume | Character | Pack Source File | Author / License |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `possess_ignite.wav` | Ghost possesses a Lobby vessel | `0.55` | Aura rise | `MAGSpel_CAST-Aura Rise` | Helton Yan (CC-BY 4.0) |
| `weapon_switch.wav` | Swap weapon slot | `0.42` | Mecha equip upgrade | `DSGNTonl_USABLE-Mecha Upgrade Equip` | Helton Yan (CC-BY 4.0) |
| `shoot_pistol.wav` | Harold Pistol / NPA soldiers | `0.36` | Mecha laser pistol | `DSGNMisc_HIT-Mecha Laser Pistol` | Helton Yan (CC-BY 4.0) |
| `shoot_ak47.wav` | Harold AK-47 / Scatter Shotgun (NPA soldiers) | `0.26` | Bitcrusher rattle | `DSGNMisc_HIT-Bitcrusher` | Helton Yan (CC-BY 4.0) |
| `shoot_vandal.wav` | MJ Vandal | `0.38` | Mecha armor piercer | `DSGNMisc_HIT-Mecha Armor Piercer` | Helton Yan (CC-BY 4.0) |
| `shoot_m16.wav` | Bai Bisaya Gun (M16) bursts | `0.28` | Zap clap | `DSGNMisc_HIT-Zap Clap` | Helton Yan (CC-BY 4.0) |
| `melee_karambit.wav` | MJ Karambit swing | `0.48` | Sword slash | `DSGNMisc_MELEE-Sword Slash` | Helton Yan (CC-BY 4.0) |
| `melee_hands.wav` | Bai Hands punch | `0.48` | Strong punch | `FGHTImpt_HIT-Strong Punch` | Helton Yan (CC-BY 4.0) |
| `bullet_deflect.wav` | Melee deflects an enemy bullet | `0.52` | Sword deflect | `DSGNMisc_MELEE-Sword Deflect` | Helton Yan (CC-BY 4.0) |
| `ability_npa.wav` | Harold Reinforcements | `0.55` | Sharp summon | `MAGSpel_CAST-Sharp Summon` | Helton Yan (CC-BY 4.0) |
| `ability_jett.wav` | MJ Jett | `0.52` | Flying blades | `DSGNMisc_SKILL RELEASE-Flying Blades` | Helton Yan (CC-BY 4.0) |
| `ability_kanlaon.wav` | Bai Kanlaon eruption | `0.58` | Volcanic eruption | `DSGNImpt_EXPLOSION-Eruption` | Helton Yan (CC-BY 4.0) |
| `meteor_impact.wav` | Kanlaon meteor lands | `0.42` | Pyro burst | `DSGNImpt_EXPLOSION-Pyro Burst` | Helton Yan (CC-BY 4.0) |

### Expansion 10 (Dale, destructibles, boss rework, mask loot)

| File | Trigger Event | Volume | Character | Pack Source File | Author / License |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `shoot_glock.wav` | Dale Glock 17 | `0.36` | Laser shot | `DSGNMisc_PROJECTILE-Laser Shot` | Helton Yan (CC-BY 4.0) |
| `shoot_sniper.wav` | Dale Sniper Rifle | `0.48` | Mecha black laser | `DSGNMisc_SKILL IMPACT-Mecha Black Laser` | Helton Yan (CC-BY 4.0) |
| `ability_dark_mode.wav` | Dale Dark Mode activates | `0.50` | Phase sweep | `WHSH_MOVEMENT-Phase Sweeps` | Helton Yan (CC-BY 4.0) |
| `crate_break.wav` | Destructible crate shatters | `0.44` | Crunchy burst | `DSGNImpt_EXPLOSION-Crunchy Burst` | Helton Yan (CC-BY 4.0) |
| `barrel_explode.wav` | Explosive barrel detonates | `0.60` | Mecha engine blast | `DSGNImpt_EXPLOSION-Mecha Engine Blast` | Helton Yan (CC-BY 4.0) |
| `boss_pistol.wav` | General Phase 1 heavy pistol shot | `0.52` | Laser impact | `DSGNImpt_EXPLOSION-Laser Impact` | Helton Yan (CC-BY 4.0) |
| `boss_missile.wav` | General missiles / aerial launch | `0.48` | High whoosh | `DSGNMisc_PROJECTILE-High Whoosh` | Helton Yan (CC-BY 4.0) |
| `boss_groom.wav` | General casts Groom | `0.58` | High powering up | `MAGSpel_CAST-High Powering Up` | Helton Yan (CC-BY 4.0) |
| `boss_talk.wav` | Intro cutscene typewriter blips | `0.26` | Tonal click | `DSGNTonl_INTERFACE-Tonal Click` | Helton Yan (CC-BY 4.0) |
| `mask_pickup.wav` | Player claims Jared's Mask | `0.65` | Buff pickup | `MAGAngl_BUFF-Buff Pickup` | Helton Yan (CC-BY 4.0) |

> [!NOTE]
> The newest ten cues (`shoot_glock` through `mask_pickup`) were added with Dale, destructible props, the boss rework, and the Jared's Mask loot drop.

## Background Music (BGM)

| File | Author | License | Used In | Registry Key |
| :--- | :--- | :---: | :--- | :--- |
| `8bit Bossa.mp3` | Joth | `CC0` | Main Menu, Level Select, Sanctuary Lobby, Settings, Credits & Victory | `menu` |
| `Battle in the winter.mp3` | jobromedia | `CC-BY 3.0` | Campaign Levels 1–5 | `level` |
| `Orbital Colossus_0.mp3` | Matthew Pablo | `CC-BY 3.0` | Final Boss (Intro Cutscene & Phases 1–3) | `boss` |

### Non-Blocking Fade Architecture
`AssetManager` owns a small `dt`-driven state machine (`idle` -> `fading_out` -> `fading_in` -> `playing`):
1. `main.py` calls `assets.play_bgm("menu" | "level" | "boss", fade_time=0.65)` on state transitions. Requesting the track that is already playing is a no-op.
2. If another track is audible, `update_music(dt)` lowers `_bgm_fade_level` by `dt / fade_time` until `0`, then loads and loops (`-1`) the requested file at volume `0`.
3. It then raises the fade level back to `1.0` at the same rate. Effective volume is `music_volume * fade_level` (or `0` when muted).
4. `update_music(dt)` is called **once per frame** at the top of the Update step — there is never a blocking `time.sleep` / `fadeout()` call, so menus and gameplay stay responsive during crossfades.

## Sourcing & Licensing Notes
- Every audio file is registered in `assets/CREDITS.txt` (Author, License, original source filename). See [[Asset Import, Licensing and CREDITS Pipeline]].
- **CC-BY** tracks/SFX require visible credit — satisfied by `CREDITS.txt` and the in-game `Credits` screen.
- Zero `[VERIFY PACK AUTHOR & LICENSE]` placeholders remain.

Related: [[Asset Import, Licensing and CREDITS Pipeline]] · [[Neon Pipeline Hub]] · [[UI Design Standards]]

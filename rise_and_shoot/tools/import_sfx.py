"""
Offline SFX Import & Trim Utility for Rise and Shoot.

Reads the 25 selected source WAV files (12 core + 13 expanded character, weapon,
and ability cues) from the sibling `../RPG_Pixel_SFX` folder (STRICTLY READ-ONLY),
trims dead trailing silence with a smooth fade-out, converts 96kHz 24-bit PCM to
crisp 44.1kHz 16-bit stereo PCM for universal pygame.mixer compatibility, and
writes the canonical WAVs into `assets/sfx/`.

STRICT RULE: Offline development tool ONLY. NEVER imported by runtime game code.
"""

import os
import struct
import wave

TARGET_RATE = 44100

# Canonical slot -> exact source filename inside ../RPG_Pixel_SFX
SFX_SELECTION = {
    # Core 12 SFX
    "ui_move.wav": "UIClick_INTERFACE-Metallic Click_HY_PC-001.wav",
    "ui_select.wav": "UIClick_INTERFACE-Positive Click_HY_PC-001.wav",
    "ui_locked.wav": "UIMisc_INTERFACE-Lock_HY_PC-001.wav",
    "player_shoot.wav": "DSGNMisc_HIT-Zap Laser_HY_PC-001.wav",
    "enemy_shoot.wav": "DSGNTonl_SKILL RELEASE-Dark Energy Sphere_HY_PC-001.wav",
    "enemy_hit.wav": "DSGNMisc_HIT-Laser Pebble_HY_PC-001.wav",
    "enemy_death.wav": "DSGNImpt_EXPLOSION-Cruncher_HY_PC-001.wav",
    "player_hurt.wav": "DSGNMisc_HIT-Bit Kick_HY_PC-001.wav",
    "portal_open.wav": "MAGSpel_CAST-Energy Riser_HY_PC-001.wav",
    "boss_phase.wav": "MAGSpel_CAST-Strong Energy_HY_PC-001.wav",
    "victory.wav": "DSGNSynth_BUFF-Mecha Level Up_HY_PC-001.wav",
    "game_over.wav": "DSGNImpt_EXPLOSION-Forced Shutdown_HY_PC-001.wav",
    # Expanded 13 SFX (Lobby Possession, Weapons, Melee Deflect & Abilities)
    "possess_ignite.wav": "MAGSpel_CAST-Aura Rise_HY_PC-001.wav",
    "weapon_switch.wav": "DSGNTonl_USABLE-Mecha Upgrade Equip_HY_PC-001.wav",
    "shoot_pistol.wav": "DSGNMisc_HIT-Mecha Laser Pistol_HY_PC-001.wav",
    "shoot_ak47.wav": "DSGNMisc_HIT-Bitcrusher_HY_PC-001.wav",
    "shoot_vandal.wav": "DSGNMisc_HIT-Mecha Armor Piercer_HY_PC-001.wav",
    "shoot_m16.wav": "DSGNMisc_HIT-Zap Clap_HY_PC-001.wav",
    "melee_karambit.wav": "DSGNMisc_MELEE-Sword Slash_HY_PC-001.wav",
    "melee_hands.wav": "FGHTImpt_HIT-Strong Punch_HY_PC-001.wav",
    "bullet_deflect.wav": "DSGNMisc_MELEE-Sword Deflect_HY_PC-001.wav",
    "ability_npa.wav": "MAGSpel_CAST-Sharp Summon_HY_PC-001.wav",
    "ability_jett.wav": "DSGNMisc_SKILL RELEASE-Flying Blades_HY_PC-001.wav",
    "ability_kanlaon.wav": "DSGNImpt_EXPLOSION-Eruption_HY_PC-001.wav",
    "meteor_impact.wav": "DSGNImpt_EXPLOSION-Pyro Burst_HY_PC-001.wav",
    # Stage 6 Expansion 10 SFX (Dale, Destructibles, Boss Rework & Mask Loot)
    "shoot_glock.wav": "DSGNMisc_PROJECTILE-Laser Shot_HY_PC-001.wav",
    "shoot_sniper.wav": "DSGNMisc_SKILL IMPACT-Mecha Black Laser_HY_PC-001.wav",
    "ability_dark_mode.wav": "WHSH_MOVEMENT-Phase Sweeps_HY_PC-001.wav",
    "crate_break.wav": "DSGNImpt_EXPLOSION-Crunchy Burst_HY_PC-001.wav",
    "barrel_explode.wav": "DSGNImpt_EXPLOSION-Mecha Engine Blast_HY_PC-001.wav",
    "boss_pistol.wav": "DSGNImpt_EXPLOSION-Laser Impact_HY_PC-001.wav",
    "boss_missile.wav": "DSGNMisc_PROJECTILE-High Whoosh_HY_PC-001.wav",
    "boss_groom.wav": "MAGSpel_CAST-High Powering Up_HY_PC-001.wav",
    "boss_talk.wav": "DSGNTonl_INTERFACE-Tonal Click_HY_PC-001.wav",
    "mask_pickup.wav": "MAGAngl_BUFF-Buff Pickup_HY_PC-001.wav",
    # Stage 7 Cutscene, Boss Intro, Ending & Cheats UI SFX (14 cues from RPG_Pixel_SFX)
    "sfx_alarm_klaxon.wav": "DSGNSynth_BUFF-Mecha Barrier Fail_HY_PC-001.wav",
    "sfx_hull_explosion.wav": "DSGNImpt_EXPLOSION-Mecha Core Damage_HY_PC-001.wav",
    "sfx_plasma_fire.wav": "DSGNMisc_PROJECTILE-Laser Bursts_HY_PC-001.wav",
    "sfx_hero_fall.wav": "DSGNMisc_SKILL IMPACT-Dramatic Finish_HY_PC-001.wav",
    "sfx_ghost_awaken.wav": "MAGAngl_BUFF-Shimmering Winds_HY_PC-001.wav",
    "sfx_pod_powerup.wav": "DSGNSynth_BUFF-Mecha Lock In_HY_PC-001.wav",
    "sfx_narrator_blip.wav": "UIGlitch_USABLE-Glassy Click_HY_PC-001.wav",
    "sfx_boss_footstep.wav": "FEETMisc_STEP-Boots on Metal_HY_PC-001.wav",
    "sfx_dialogue_blip.wav": "UIClick_INTERFACE-Strong Click 2_HY_PC-001.wav",
    "sfx_boss_sting.wav": "DSGNImpt_EXPLOSION-Bass Hit_HY_PC-001.wav",
    "sfx_boss_shockwave.wav": "DSGNImpt_EXPLOSION-Mecha Manablast_HY_PC-001.wav",
    "sfx_camera_whoosh.wav": "WHSH_MOVEMENT-Mecha Ship Passby_HY_PC-001.wav",
    "sfx_ending_victory.wav": "DSGNSynth_BUFF-Invigoration_HY_PC-001.wav",
    "sfx_cheat_unlock.wav": "DSGNTonl_USABLE-Scifi Select_HY_PC-001.wav",
}


def convert_and_trim_wav(src_path: str, dst_path: str, silence_threshold: int = 18000) -> tuple[float, int]:
    """Read 24-bit/16-bit WAV, trim trailing silence, resample to 44.1kHz 16-bit stereo."""
    with wave.open(src_path, "rb") as w:
        src_rate = w.getframerate()
        channels = w.getnchannels()
        sampwidth = w.getsampwidth()
        nframes = w.getnframes()
        raw = w.readframes(nframes)

    frame_bytes = channels * sampwidth

    # Find last frame exceeding silence threshold (scanning in 5ms blocks)
    block = max(1, src_rate // 200)
    last_active = block
    for f in range(0, nframes, block):
        off = f * frame_bytes
        if sampwidth == 3:
            sample_val = int.from_bytes(raw[off:off + 3], "little", signed=True)
        elif sampwidth == 2:
            sample_val = struct.unpack_from("<h", raw, off)[0] * 256
        else:
            sample_val = 0
        if abs(sample_val) > silence_threshold:
            last_active = f

    # Keep a small 40ms tail past last active block so natural decay isn't clipped
    end_frame = min(nframes, last_active + block + int(src_rate * 0.04))
    out_frames = max(1, int(round(end_frame * TARGET_RATE / float(src_rate))))
    fade_len = min(out_frames // 4, int(TARGET_RATE * 0.02))  # 20ms smooth fade-out

    ratio = src_rate / float(TARGET_RATE)
    out_samples = bytearray(out_frames * 4)  # 2ch * 2 bytes (16-bit stereo)

    for i in range(out_frames):
        src_idx = min(end_frame - 1, int(i * ratio))
        base_off = src_idx * frame_bytes

        gain = 1.0
        if fade_len > 0 and i >= out_frames - fade_len:
            gain = (out_frames - 1 - i) / float(fade_len)

        for ch_idx in range(2):
            c = ch_idx if ch_idx < channels else 0
            off = base_off + c * sampwidth
            if sampwidth == 3:
                v24 = int.from_bytes(raw[off:off + 3], "little", signed=True)
                v16 = int((v24 >> 8) * gain)
            elif sampwidth == 2:
                v16 = int(struct.unpack_from("<h", raw, off)[0] * gain)
            else:
                v16 = 0
            v16 = max(-32768, min(32767, v16))
            struct.pack_into("<h", out_samples, i * 4 + ch_idx * 2, v16)

    with wave.open(dst_path, "wb") as out_w:
        out_w.setnchannels(2)
        out_w.setsampwidth(2)
        out_w.setframerate(TARGET_RATE)
        out_w.writeframes(bytes(out_samples))

    return out_frames / float(TARGET_RATE), os.path.getsize(dst_path)


def main() -> None:
    tools_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(tools_dir)
    workspace_root = os.path.dirname(project_root)

    src_dir = os.path.join(workspace_root, "RPG_Pixel_SFX")
    dst_dir = os.path.join(project_root, "assets", "sfx")
    os.makedirs(dst_dir, exist_ok=True)

    total_bytes = 0
    for canonical, source_name in SFX_SELECTION.items():
        src_path = os.path.join(src_dir, source_name)
        dst_path = os.path.join(dst_dir, canonical)
        if not os.path.isfile(src_path):
            raise FileNotFoundError(f"Missing source SFX: {src_path}")
        dur, size = convert_and_trim_wav(src_path, dst_path)
        total_bytes += size
        print(f"{canonical:<20} <- {source_name:<56} {dur:.2f}s  {size / 1024:6.1f} KB")

    print(f"Total assets/sfx size: {total_bytes / 1024:.1f} KB ({total_bytes / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()

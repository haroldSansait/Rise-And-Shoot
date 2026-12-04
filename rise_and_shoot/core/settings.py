"""
Central configuration, palette tokens, character/weapon/ability rosters,
combat tuning, Lobby sanctuary layout, and data-driven LEVEL_CONFIGS (Levels 1-5)
+ Boss Arena layout for Rise and Shoot.

No game loop or rendering code belongs here.
"""

import math

# ---------------------------------------------------------------------------
# Display, Logical Canvas, Grid & Loop Constants
# ---------------------------------------------------------------------------
TITLE = "Rise and Shoot"
LOGICAL_W = 960
LOGICAL_H = 640
SCREEN_WIDTH = LOGICAL_W
SCREEN_HEIGHT = LOGICAL_H
HUD_HEIGHT = 64  # Reserved top bar so UI never overlaps playfield tiles

TILE_NATIVE_SIZE = 24
PIXEL_SCALE = 2
TILE_SIZE = TILE_NATIVE_SIZE * PIXEL_SCALE  # 48x48 display tile (zero mixels)
GRID_COLS = 20  # 20 * 48 = 960 px
GRID_ROWS = 12  # 12 * 48 = 576 px -> 64 + 576 = 640 px

FPS = 60
MAX_DT = 0.05  # Cap delta time at 50ms to prevent wall tunneling on drag

# ---------------------------------------------------------------------------
# Canonical Color Palette (Art Direction.md & UI Design Standards.md)
# ---------------------------------------------------------------------------
COLOR_OUTLINE = (20, 24, 36)         # #141824 Deep Void / Border
COLOR_HUD_BG = (16, 20, 32)          # Top HUD bar background
COLOR_FLOOR_BASE = (37, 42, 58)      # #252A3A
COLOR_FLOOR_ACCENT = (49, 56, 77)    # #31384D
COLOR_WALL_TOP = (74, 85, 114)       # #4A5572
COLOR_WALL_FRONT = (52, 60, 84)      # #343C54

COLOR_HERO = (46, 124, 246)          # #2E7CF6
COLOR_CYAN = (56, 242, 255)          # #38F2FF
COLOR_LIME = (124, 255, 91)          # #7CFF5B
COLOR_CRIMSON = (255, 59, 92)        # #FF3B5C
COLOR_AMBER = (255, 176, 32)         # #FFB020
COLOR_ORANGE = (255, 118, 42)        # Fiery orange (Bai / Kanlaon)
COLOR_VIOLET = (184, 50, 255)        # #B832FF
COLOR_WHITE = (255, 255, 255)        # #FFFFFF
COLOR_TEXT_DIM = (165, 175, 200)

# UI specific colors
COLOR_CARD_UNLOCKED = (42, 50, 72)   # #2A3248
COLOR_CARD_LOCKED = (58, 61, 70)     # #3A3D46
COLOR_TEXT_LOCKED = (122, 126, 138)  # #7A7E8A
COLOR_BOSS_TROUGH = (43, 29, 40)     # #2B1D28
COLOR_BEVEL_LIGHT = (98, 114, 152)   # Inner top/left 2px bevel highlight
COLOR_BEVEL_SHADOW = (14, 17, 26)    # Bottom 4px 3D ledge shadow
COLOR_PLATE_BG = (26, 32, 48)        # Beveled HUD plate fill
COLOR_HP_FILL = (232, 59, 85)        # #E83B55 Rich crimson HP bar fill
COLOR_HP_HI = (255, 130, 148)        # HP bar top specular
COLOR_SHIELD_FILL = (200, 210, 224)  # #C8D2E0 Metallic silver shield bar
COLOR_SHIELD_HI = (240, 246, 255)    # #F0F6FF Silver top sheen
COLOR_SHIELD_DARK = (125, 136, 153)  # #7D8899 Silver lower edge

# ---------------------------------------------------------------------------
# Background Music (BGM) Registry & Default Audio Multipliers
# ---------------------------------------------------------------------------
BGM_FILES = {
    "menu": "8bit Bossa.mp3",
    "intro": "Iwan Gabovitch - Dark Ambience Loop.mp3",
    "level": "Battle in the winter.mp3",
    "boss": "Blackmoor Colossus Loop.wav",
    "ending": "Blackmoor Colossus Loop (No Vocals).wav",
}
DEFAULT_MUSIC_VOLUME = 0.55
DEFAULT_SFX_VOLUME = 0.80

# ---------------------------------------------------------------------------
# Canonical SFX Volumes (SFX Library.md + Expanded Arsenal & Abilities)
# ---------------------------------------------------------------------------
SFX_FILES = {
    "ui_move": ("ui_move.wav", 0.35),
    "ui_select": ("ui_select.wav", 0.45),
    "ui_locked": ("ui_locked.wav", 0.40),
    "player_shoot": ("player_shoot.wav", 0.35),
    "enemy_shoot": ("enemy_shoot.wav", 0.30),
    "enemy_hit": ("enemy_hit.wav", 0.40),
    "enemy_death": ("enemy_death.wav", 0.45),
    "player_hurt": ("player_hurt.wav", 0.55),
    "portal_open": ("portal_open.wav", 0.55),
    "boss_phase": ("boss_phase.wav", 0.65),
    "victory": ("victory.wav", 0.65),
    "game_over": ("game_over.wav", 0.55),
    # Expanded SFX
    "possess_ignite": ("possess_ignite.wav", 0.55),
    "weapon_switch": ("weapon_switch.wav", 0.42),
    "shoot_pistol": ("shoot_pistol.wav", 0.36),
    "shoot_ak47": ("shoot_ak47.wav", 0.26),
    "shoot_vandal": ("shoot_vandal.wav", 0.38),
    "shoot_m16": ("shoot_m16.wav", 0.28),
    "melee_karambit": ("melee_karambit.wav", 0.48),
    "melee_hands": ("melee_hands.wav", 0.48),
    "bullet_deflect": ("bullet_deflect.wav", 0.52),
    "ability_npa": ("ability_npa.wav", 0.55),
    "ability_jett": ("ability_jett.wav", 0.52),
    "ability_kanlaon": ("ability_kanlaon.wav", 0.58),
    "meteor_impact": ("meteor_impact.wav", 0.42),
    # Stage 6 Expansion SFX (Dale, Destructibles, Boss Overhaul & Loot)
    "shoot_glock": ("shoot_glock.wav", 0.36),
    "shoot_sniper": ("shoot_sniper.wav", 0.48),
    "ability_dark_mode": ("ability_dark_mode.wav", 0.50),
    "crate_break": ("crate_break.wav", 0.44),
    "barrel_explode": ("barrel_explode.wav", 0.60),
    "boss_pistol": ("boss_pistol.wav", 0.52),
    "boss_missile": ("boss_missile.wav", 0.48),
    "boss_groom": ("boss_groom.wav", 0.58),
    "boss_talk": ("boss_talk.wav", 0.26),
    "mask_pickup": ("mask_pickup.wav", 0.65),
    # Cutscene, Boss Intro, Ending & Cheats UI SFX (RPG Pixel SFX Library)
    "sfx_alarm_klaxon": ("sfx_alarm_klaxon.wav", 0.45),
    "sfx_hull_explosion": ("sfx_hull_explosion.wav", 0.58),
    "sfx_plasma_fire": ("sfx_plasma_fire.wav", 0.44),
    "sfx_hero_fall": ("sfx_hero_fall.wav", 0.56),
    "sfx_ghost_awaken": ("sfx_ghost_awaken.wav", 0.54),
    "sfx_pod_powerup": ("sfx_pod_powerup.wav", 0.48),
    "sfx_narrator_blip": ("sfx_narrator_blip.wav", 0.24),
    "sfx_boss_footstep": ("sfx_boss_footstep.wav", 0.62),
    "sfx_dialogue_blip": ("sfx_dialogue_blip.wav", 0.34),
    "sfx_boss_sting": ("sfx_boss_sting.wav", 0.64),
    "sfx_boss_shockwave": ("sfx_boss_shockwave.wav", 0.60),
    "sfx_camera_whoosh": ("sfx_camera_whoosh.wav", 0.52),
    "sfx_ending_victory": ("sfx_ending_victory.wav", 0.58),
    "sfx_cheat_unlock": ("sfx_cheat_unlock.wav", 0.50),
    # GTA-Style Slow-Mo "WASTED" Death Sequence SFX (RPG Pixel SFX Library)
    "sfx_wasted_slowmo": ("sfx_wasted_slowmo.wav", 0.62),
    "sfx_wasted_sting": ("sfx_wasted_sting.wav", 0.72),
}

# ---------------------------------------------------------------------------
# Player, Ghost & Combat Tuning
# ---------------------------------------------------------------------------
GHOST_SPEED = 275.0                  # px/s ethereal float speed in Lobby
PLAYER_SPEED = 245.0                 # Fallback px/s (each character overrides this)
PLAYER_MAX_LIVES = 10                # Fallback max HP (each character overrides this)
MEDKIT_HEAL_AMOUNT = 2               # Crate medkit restores +2 HP
PLAYER_IFRAME_DURATION = 1.0         # Seconds of invulnerability after a hit
PLAYER_BLINK_INTERVAL = 0.1          # Blink cadence during i-frames
AUTO_AIM_RANGE = 440.0               # px lock-on range
PLAYER_HITBOX_SIZE = (28, 30)        # Forgiving hitbox (~60% of 48x48 sprite)

MIN_SPAWN_CLEARANCE = 200.0          # Minimum px from player spawn for enemies
HIT_FLASH_DURATION = 0.08            # Pure white hit-flash duration (seconds)
MAX_ACTIVE_VFX = 90                  # Performance budget cap for transient VFX
HINT_BANNER_DURATION = 3.5           # Seconds to display 1-line mechanic callout
LOW_HP_THRESHOLD = 0.40              # <= 40% HP triggers vignette, pulse & muffled audio

# Interactive Level 1 Pre-Combat Tutorial Steps: (prompt_text, auto_advance_seconds; 0.0 = action-gated)
LEVEL1_TUTORIAL_STEPS = [
    ("Move with WASD / Arrow Keys", 0.0),
    ("Press Space or Left Click to Shoot", 0.0),
    ("Press Q, Right Click, or Scroll to Switch Weapon", 0.0),
    ("Press E or Shift to Activate Ability", 0.0),
    ("Shoot Crates (+2 HP) & Red Barrels (Explode)", 5.0),
    ("Shield Refills Next Level  •  HP Carries Over", 3.0),
]
LEVEL1_TUTORIAL_CLEAR_TEXT = "Sector Clear! Enter the Glowing Portal"

# Environmental Props Tuning
CRATE_MAX_HP = 4
CRATE_HEART_DROP_CHANCE = 0.22
BARREL_MAX_HP = 2
BARREL_EXPLODE_RADIUS = 120.0
BARREL_EXPLODE_DAMAGE = 8
BARREL_CHAIN_FUSE = 0.12

DEFAULT_CHARACTER = "harold"

# ---------------------------------------------------------------------------
# Playable Character Roster (Harold, MJ, Bai, Dale) with Unique Stats
# ---------------------------------------------------------------------------
CHARACTER_CONFIGS = {
    "harold": {
        "name": "HAROLD",
        "title": "Balanced Tactician",
        "accent": (255, 202, 56),    # Amber-gold eyes
        "max_hp": 10,
        "max_shield": 5,
        "speed": 230.0,
        "weapons": ["pistol", "ak47"],
        "weapons_label": "Pistol + AK-47",
        "ability": "npa_call",
        "ability_label": "Reinforcements (3 Squad Allies)",
        "ability_desc": "Summons 3 armed soldiers to fight with you (6.5s / 15s CD)",
        "sprite_key": "harold",
        "lobby_tile": (5, 5),
    },
    "mj": {
        "name": "MJ",
        "title": "Agile Duelist",
        "accent": (56, 242, 255),    # Ice-cyan eyes
        "max_hp": 8,
        "max_shield": 5,
        "speed": 265.0,
        "weapons": ["vandal", "karambit"],
        "weapons_label": "Vandal + Karambit",
        "ability": "jett",
        "ability_label": "Jett (3x Dash + Kunai)",
        "ability_desc": "3x [SHIFT] i-frame wind dashes + piercing kunai (6.5s / 14s CD)",
        "sprite_key": "mj",
        "lobby_tile": (5, 8),
    },
    "bai": {
        "name": "BAI",
        "title": "Heavy Brawler",
        "accent": (255, 118, 42),    # Fiery-orange eyes
        "max_hp": 12,
        "max_shield": 6,
        "speed": 225.0,
        "weapons": ["m16", "hands"],
        "weapons_label": "Bisaya Gun (M16) + Hands",
        "ability": "kanlaon",
        "ability_label": "Kanlaon (Meteor Volcano)",
        "ability_desc": "Rains explosive volcanic meteors on enemies (6.0s / 15s CD)",
        "sprite_key": "bai",
        "lobby_tile": (14, 5),
    },
    "dale": {
        "name": "DALE",
        "title": "Stealth Ops",
        "accent": (210, 118, 255),   # Neon-violet/white eyes
        "max_hp": 8,
        "max_shield": 4,
        "speed": 255.0,
        "weapons": ["glock17", "sniper"],
        "weapons_label": "Glock 17 + Sniper Rifle",
        "ability": "dark_mode",
        "ability_label": "Dark Mode (Stealth +10% DMG)",
        "ability_desc": "True stealth invisibility + 10% damage boost (3.0s / 14s CD)",
        "sprite_key": "dale",
        "lobby_tile": (14, 8),
    },
}

# ---------------------------------------------------------------------------
# Weapon Roster (Two Slots per Character + Scatter Shotgun for NPA Allies)
# ---------------------------------------------------------------------------
WEAPON_CONFIGS = {
    "pistol": {
        "name": "Pistol",
        "type": "ranged",
        "cooldown": 0.22,
        "damage": 1.5,
        "bullet_speed": 560.0,
        "spread_deg": 0.0,
        "proj_kind": "pistol",
        "sfx": "shoot_pistol",
        "sprite_key": "pistol",
    },
    "ak47": {
        "name": "AK-47",
        "type": "ranged",
        "cooldown": 0.11,
        "damage": 1,
        "bullet_speed": 580.0,
        "spread_deg": 7.0,
        "proj_kind": "ak47",
        "sfx": "shoot_ak47",
        "sprite_key": "ak47",
    },
    "vandal": {
        "name": "Vandal",
        "type": "ranged",
        "cooldown": 0.24,
        "damage": 2.5,
        "bullet_speed": 650.0,
        "spread_deg": 1.5,
        "proj_kind": "vandal",
        "sfx": "shoot_vandal",
        "sprite_key": "vandal",
    },
    "karambit": {
        "name": "Karambit",
        "type": "melee",
        "cooldown": 0.26,
        "damage": 2,
        "range": 70.0,
        "arc_deg": 135.0,
        "knockback": 85.0,
        "deflects_bullets": True,
        "vfx": "karambit_slash",
        "sfx": "melee_karambit",
        "sprite_key": "karambit",
    },
    "m16": {
        "name": "Bisaya Gun",
        "type": "burst",
        "cooldown": 0.36,
        "burst_count": 3,
        "burst_interval": 0.06,
        "damage": 1,
        "bullet_speed": 610.0,
        "spread_deg": 2.0,
        "proj_kind": "m16",
        "sfx": "shoot_m16",
        "sprite_key": "m16",
    },
    "hands": {
        "name": "Hands Melee",
        "type": "melee",
        "cooldown": 0.22,
        "damage": 2,
        "range": 60.0,
        "arc_deg": 120.0,
        "knockback": 220.0,
        "deflects_bullets": True,
        "vfx": "hands_punch",
        "sfx": "melee_hands",
        "sprite_key": "hands",
    },
    "shotgun": {
        "name": "Scatter Shotgun",
        "type": "scatter",
        "cooldown": 0.85,
        "pellets": 4,
        "damage": 1,
        "bullet_speed": 470.0,
        "spread_deg": 22.0,
        "proj_kind": "shotgun",
        "sfx": "shoot_ak47",
        "sprite_key": "shotgun",
    },
    "glock17": {
        "name": "Glock 17",
        "type": "ranged",
        "cooldown": 0.18,
        "damage": 1.62,
        "bullet_speed": 640.0,
        "spread_deg": 1.0,
        "proj_kind": "pistol",
        "sfx": "shoot_glock",
        "sprite_key": "glock17",
    },
    "sniper": {
        "name": "Sniper Rifle",
        "type": "ranged",
        "cooldown": 0.75,
        "damage": 8.0,
        "bullet_speed": 920.0,
        "spread_deg": 0.0,
        "pierce": True,
        "max_pierce": 3,
        "recoil": 8.5,
        "proj_kind": "sniper",
        "sfx": "shoot_sniper",
        "sprite_key": "sniper",
    },
}

# ---------------------------------------------------------------------------
# Signature Active Abilities (Triggered via E or Left Shift)
# ---------------------------------------------------------------------------
ABILITY_CONFIGS = {
    "npa_call": {
        "name": "Reinforcements",
        "cooldown": 15.0,
        "duration": 6.5,
        "count": 3,
        "soldier_speed": 145.0,
        "sfx": "ability_npa",
        "accent": (255, 202, 56),
    },
    "jett": {
        "name": "Jett",
        "cooldown": 14.0,
        "duration": 6.5,
        "dash_charges": 3,
        "dash_distance": 160.0,
        "dash_duration": 0.14,
        "dash_lock": 0.25,
        "dash_invuln": 0.20,
        "kunai_damage": 3.0,
        "kunai_cooldown": 0.25,
        "kunai_speed": 820.0,
        "kunai_pierce": 2,
        "sfx": "ability_jett",
        "accent": (56, 242, 255),
    },
    "kanlaon": {
        "name": "Kanlaon",
        "cooldown": 15.0,
        "duration": 6.0,
        "meteor_interval": 0.65,
        "warning_time": 0.45,
        "aoe_radius": 68.0,
        "damage": 3,
        "sfx": "ability_kanlaon",
        "accent": (255, 118, 42),
    },
    "dark_mode": {
        "name": "Dark Mode",
        "cooldown": 14.0,
        "duration": 3.0,
        "dmg_mult": 1.10,
        "sfx": "ability_dark_mode",
        "accent": (210, 118, 255),
    },
}

# ---------------------------------------------------------------------------
# Soul Knight Sanctuary Lobby Layout (20 cols x 12 rows below 64px HUD)
# Legend: # = Wall, . = Sanctuary Floor, R = Auto-Tiled Royal Carpet Runner,
#         T = Brazier, K = Holo-Console, W = Weapon Rack, L = Supply Locker,
#         H = Bookshelf, P = Tech-Plant, 1/2/3 = Wall Banners (Crim/Cyan/Gold),
#         V = Trophy Pedestal (Jared's Mask), G = Ghost Spawn
# ---------------------------------------------------------------------------
LOBBY_GRID = [
    "####################",
    "#T1H.2..RRRR..2.V3T#",
    "#P......RRRR......P#",
    "#W......RRRR......W#",
    "#.......RRRR.......#",
    "#K......RRRR......K#",
    "#.......RRRR.......#",
    "#L......RRRR......L#",
    "#.......RRRR.......#",
    "#T......RGRR......T#",
    "#H..P...RRRR...P..H#",
    "####################",
]

# ---------------------------------------------------------------------------
# Enemy Roster Stats (Buffed Challenge Tuning)
# ---------------------------------------------------------------------------
ENEMY_STATS = {
    "scout": {
        "name": "Jaredian Scout",
        "hp": 5,
        "speed": 115.0,
        "damage": 1,
        "behavior": "chase",
        "hitbox": (28, 30),
        "sprite_key": "scout",
    },
    "trooper": {
        "name": "Jaredian Trooper",
        "hp": 7,
        "speed": 88.0,
        "damage": 1,
        "behavior": "ranged",
        "hitbox": (28, 32),
        "sprite_key": "trooper",
        "preferred_min": 185.0,
        "preferred_max": 295.0,
        "fire_cooldown": 1.35,
        "telegraph_time": 0.28,
        "bullet_speed": 295.0,
    },
    "guard": {
        "name": "Jaredian Guard",
        "hp": 10,
        "speed": 118.0,
        "chase_speed": 162.0,
        "damage": 1,
        "behavior": "patrol",
        "hitbox": (30, 34),
        "sprite_key": "guard",
        "detect_range": 265.0,
        "fire_cooldown": 1.30,
        "burst_count": 2,
        "burst_interval": 0.14,
        "telegraph_time": 0.25,
        "bullet_speed": 310.0,
    },
    "brute": {
        "name": "Jaredian Brute",
        "hp": 16,
        "speed": 82.0,
        "dash_speed": 375.0,
        "damage": 2,  # Charge deals 2 Hearts!
        "behavior": "charger",
        "hitbox": (44, 48),
        "sprite_key": "brute",
        "charge_range": 400.0,
        "telegraph_time": 0.60,
        "dash_duration": 0.55,
        "dash_cooldown": 1.85,
    },
}

# ---------------------------------------------------------------------------
# Jaredian General Boss Stats (3-Phase Overhaul: Human -> Mech -> Overdrive)
# ---------------------------------------------------------------------------
BOSS_STATS = {
    "name": "JAREDIAN GENERAL",
    "max_hp": 220,
    "hitbox_human": (44, 50),
    "hitbox_mech": (68, 74),
    "hitbox": (44, 50),
    # Phase 1: Human Form (Heavy aimed Pistol dealing 2 Hearts!)
    "p1_speed": 135.0,
    "p1_cooldown": 1.45,
    "p1_telegraph": 0.45,
    "p1_pistol_damage": 2,
    "p1_bullet_speed": 395.0,
    # Phase 2: Battle Mech (Dual Homing Missiles + Multi-Pulse Orb Barrage + Aerial + Minions)
    "p2_speed": 150.0,
    "p2_cooldown": 1.32,
    "p2_missile_damage": 2,
    "p2_missile_speed": 265.0,
    "p2_missile_turn_rate": 1.35,
    "p2_missile_life": 1.65,
    "p2_bullet_speed": 295.0,
    "p2_orb_pulses": 3,
    "p2_orb_interval": 0.35,
    "p2_orb_count": 13,
    # Phase 3: Overdrive Mech (+35% move speed, +40% attack speed, relentless 4-pulse orb barrages)
    "p3_speed": 202.0,
    "p3_cooldown_base": 0.88,
    "p3_cooldown_min": 0.50,
    "p3_bullet_speed": 330.0,
    "p3_orb_pulses": 4,
    "p3_orb_interval": 0.28,
    "p3_orb_count": 15,
    # Aerial Sky-Drop Missile Barrage (Phases 2 & 3)
    "aerial_barrage_count_p2": 3,
    "aerial_barrage_count_p3": 5,
    "aerial_delay": 0.50,
    "aerial_telegraph": 0.75,
    "aerial_aoe_radius": 64.0,
    "aerial_damage": 2,
    # Boss Minion Reinforcements Cap & per-summon counts (min, max)
    "boss_max_minions": 3,
    "p2_summon_range": (1, 2),
    "p3_summon_range": (2, 2),
    # Recovery pause after every orb barrage so the player can reposition & counterattack
    "orb_recovery": 1.7,
    # Mech Dash
    "dash_speed": 415.0,
    "dash_telegraph": 0.60,
    "dash_duration": 0.55,
    "dash_recovery": 0.55,
    # Signature Boss Ability: "Groom"
    "groom_cooldown": 18.0,
    "groom_max_casts": 3,
    "groom_heal": 25,
    "groom_duration": 15.0,
    "groom_speed_mult": 1.35,
    "groom_bonus_dmg": 1,
}

# ---------------------------------------------------------------------------
# Data-Driven Extended Scrolling Campaign Levels (Levels 1-5)
# Legend: # Wall, . Floor, C Pillar/Indestructible Cover, M Animated Machinery,
#         B Destructible Crate, X Explosive Barrel, ^ Spikes, P Player Spawn,
#         S Enemy Spawn, E Exit Portal
# ---------------------------------------------------------------------------
LEVEL_CONFIGS = {
    1: {
        "name": "Outpost Entry",
        "subtitle": "Breach the Outer Sector",
        "mechanic_tag": "SCROLLING",
        "mechanic_hint": "Move: WASD | Fire: SPACE/LMB | Swap: Q/RMB | Ability: E/SHIFT | Shoot Red Barrels!",
        "tile_theme": "outpost",
        "enemy_damage_mult": 1.0,
        "map_grid": [
            "##########################",
            "#........................#",
            "#..P......B....M.........#",
            "#.........B.......S......#",
            "#.....M......X...........#",
            "#.................B..S...#",
            "#..B........M............#",
            "#.......B.......X........#",
            "#............S...........#",
            "#.....X..........M...B...#",
            "#...........B............#",
            "#......S.........S.......#",
            "#..............X.....E...#",
            "#.........M..............#",
            "#........................#",
            "##########################",
        ],
        "waves": [
            [{"type": "scout", "count": 6}],
            [{"type": "scout", "count": 7}],
        ],
        "trap_cycle": None,
    },
    2: {
        "name": "Barricade Hall",
        "subtitle": "Flank Through Supply Bays",
        "mechanic_tag": "DESTRUCTIBLES",
        "mechanic_hint": "TIP: Crates drop Hearts when broken — Red Barrels chain-explode!",
        "tile_theme": "barricade",
        "enemy_damage_mult": 1.1,
        "map_grid": [
            "############################",
            "#..........................#",
            "#..P....B....M........S....#",
            "#.......B.......CC.........#",
            "#....M.....X........B......#",
            "#.............S.....B..M...#",
            "#...CC....B......X.........#",
            "#.........B................#",
            "#.............M.....CC.....#",
            "#....X.....S...............#",
            "#...............B.....S....#",
            "#...M....CC.....B..X.......#",
            "#..........................#",
            "#.......B......S...........#",
            "#..............M......E....#",
            "#....S.........B...........#",
            "#..........................#",
            "############################",
        ],
        "waves": [
            [{"type": "scout", "count": 3}, {"type": "trooper", "count": 3}],
            [{"type": "scout", "count": 3}, {"type": "trooper", "count": 3}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 3}],
        ],
        "trap_cycle": None,
    },
    3: {
        "name": "Patrol Corridor",
        "subtitle": "Outmaneuver Jaredian Guards",
        "mechanic_tag": "PATROLS",
        "mechanic_hint": "WARNING: Guards fire 2-round bursts and pursue aggressively!",
        "tile_theme": "corridor",
        "enemy_damage_mult": 1.2,
        "map_grid": [
            "##############################",
            "#............................#",
            "#..P.......M........S........#",
            "#.....CCC......B..X....CCC...#",
            "#..............B.............#",
            "#...B.....S..........M....S..#",
            "#...B.......X................#",
            "#.....CCC......M.......CCC...#",
            "#...................B........#",
            "#........M.....S....B..X.....#",
            "#....X.......................#",
            "#.....CCC....B......CCC......#",
            "#............B....S..........#",
            "#.......S...........M.....E..#",
            "#.............X..............#",
            "#....M..............B........#",
            "#............................#",
            "##############################",
        ],
        "waves": [
            [{"type": "trooper", "count": 4}, {"type": "guard", "count": 3}],
            [{"type": "trooper", "count": 3}, {"type": "guard", "count": 4}],
            [{"type": "trooper", "count": 4}, {"type": "guard", "count": 4}],
        ],
        "trap_cycle": None,
    },
    4: {
        "name": "Hazard Vault",
        "subtitle": "Navigate Traps & Reactor Core",
        "mechanic_tag": "TRAPS",
        "mechanic_hint": "DANGER: Timed floor spikes & explosive reactor barrels ahead!",
        "tile_theme": "vault",
        "enemy_damage_mult": 1.35,
        "map_grid": [
            "################################",
            "#..............................#",
            "#..P......B.......M.......S....#",
            "#......C..^^..C.......C..^^..C.#",
            "#.............B...X............#",
            "#....M...^^.......S....^^..M...#",
            "#......................B.......#",
            "#......C..^^..C...X....C..^^...#",
            "#...........S..................#",
            "#....B........M........S....B..#",
            "#....B...X.............X....B..#",
            "#......C..^^..C........C..^^...#",
            "#................S.............#",
            "#....M......B........M.........#",
            "#...........B....^^......S.....#",
            "#......C.........^^...C........#",
            "#.............X...........E....#",
            "#.........S.........B..........#",
            "#..............................#",
            "################################",
        ],
        "waves": [
            [{"type": "scout", "count": 3}, {"type": "trooper", "count": 2}, {"type": "guard", "count": 2}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 3}, {"type": "guard", "count": 2}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 2}, {"type": "guard", "count": 2}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 2}, {"type": "guard", "count": 2}],
        ],
        "trap_cycle": {"safe": 2.0, "telegraph": 0.6, "active": 1.2},
    },
    5: {
        "name": "Command Gate",
        "subtitle": "Survive the Brute Gauntlet",
        "mechanic_tag": "GAUNTLET",
        "mechanic_hint": "FINAL GATE: Brute charges deal 2 Hearts — clear to face the General!",
        "tile_theme": "command",
        "enemy_damage_mult": 1.5,
        "map_grid": [
            "##################################",
            "#................................#",
            "#..P......B.......M.........S....#",
            "#.....C......X........C..........#",
            "#........^^.....S........^^..B...#",
            "#....M.......B........M......B...#",
            "#............B..X................#",
            "#.....C......^^.......C.....S....#",
            "#.................S..............#",
            "#....B....M.............X...M....#",
            "#....B.........^^................#",
            "#.....C........^^.....C.....B....#",
            "#...........S...............B....#",
            "#....M......X.........M..........#",
            "#...............^^.........S.....#",
            "#.....C....B..........C..........#",
            "#..........B....X...........E....#",
            "#.......S...........S............#",
            "#................................#",
            "##################################",
        ],
        "waves": [
            [{"type": "scout", "count": 3}, {"type": "trooper", "count": 3}, {"type": "brute", "count": 2}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 3}, {"type": "guard", "count": 2}, {"type": "brute", "count": 1}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 2}, {"type": "guard", "count": 2}, {"type": "brute", "count": 2}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 2}, {"type": "guard", "count": 2}, {"type": "brute", "count": 2}],
        ],
        "trap_cycle": {"safe": 2.2, "telegraph": 0.6, "active": 1.1},
    },
}

# Extended 24x16 Symmetrical Command Chamber for the Jaredian General Boss Fight
BOSS_ARENA_GRID = [
    "########################",
    "#......................#",
    "#..M................M..#",
    "#......................#",
    "#....C.....B..B.....C..#",
    "#.......X........X.....#",
    "#......................#",
    "#..B.......M..M.....B..#",
    "#......................#",
    "#.......X........X.....#",
    "#....C.....B..B.....C..#",
    "#......................#",
    "#..M.......P........M..#",
    "#......................#",
    "#......................#",
    "########################",
]

# ---------------------------------------------------------------------------
# Single Source of Truth for In-Game Credits Page & Post-Boss Scrolling Credits
# ---------------------------------------------------------------------------
CREDITS_TITLE = "RISE AND SHOOT"
CREDITS_GROUP = "MAJOHAVIDA"
CREDITS_CLOSING = "Thank you for playing Rise and Shoot!"

CREDITS_SECTIONS = [
    ("DEVELOPMENT TEAM — MAJOHAVIDA", COLOR_AMBER, [
        "Harold Kent Sansait — Lead Programmer",
        "Vinz Avila — Level Designer",
        "Mark Joseph Songcog — Artist & Asset Manager",
        "Dale Clarence Mago — QA & Documentation Lead",
    ]),
    ("BACKGROUND MUSIC (BGM)", COLOR_CYAN, [
        "8bit Bossa — Joth (CC0)",
        "Dark Ambience Loop — Iwan Gabovitch (CC-BY 3.0)",
        "Battle in the Winter — jobromedia (CC-BY 3.0)",
        "Blackmoor Colossus (Loop & No Vocals) — Matthew Pablo (CC-BY 3.0)",
    ]),
    ("SOUND EFFECTS (SFX)", COLOR_LIME, [
        "RPG Pixel SFX Pack (51 cues) — Helton Yan (CC-BY 4.0)",
    ]),
    ("SPRITES, CUTSCENES, TILES & VFX", COLOR_VIOLET, [
        "16-bit Pixel Art, Cutscenes & VFX — Custom Art via tools/generate_assets.py (CC0)",
        "OpenGameArt & Custom Sci-Fi Dungeon Aesthetic",
    ]),
    ("SPECIAL THANKS", COLOR_AMBER, [
        "Built with Python & Pygame",
        "Dedicated to our players, testers & instructors",
    ]),
]

# ---------------------------------------------------------------------------
# Single Source of Truth for Duration-Matched Cutscene Timing & Grid Sheets
# ---------------------------------------------------------------------------
CUTSCENE_FPS = 8
CUTSCENE_TYPE_SPEED = 42.0  # Typewriter cadence (chars/sec)
CUTSCENE_GRID_COLS = 10
CUTSCENE_FRAME_SIZE = (240, 116)
CUTSCENE_HERO_FALL_FRAME_SIZE = (96, 96)


def compute_cutscene_timing(
    caption: str,
    hold_after_text: float,
    chars_per_sec: float = CUTSCENE_TYPE_SPEED,
    fps: int = CUTSCENE_FPS,
    cols: int = CUTSCENE_GRID_COLS,
) -> dict:
    """Compute exact scene duration, frame count (>=24), and 10-column grid rows."""
    duration = (len(caption) / float(chars_per_sec)) + float(hold_after_text)
    num_frames = max(24, int(round(duration * float(fps))))
    rows = int(math.ceil(num_frames / float(cols)))
    return {
        "duration": duration,
        "fps": fps,
        "num_frames": num_frames,
        "cols": cols,
        "rows": rows,
    }


def _make_cutscene_beat(
    sheet_key: str,
    filename: str,
    tag: str,
    caption: str,
    hold_after_text: float,
    accent: tuple[int, int, int],
    *,
    kind: str = "",
    vessel: str = "",
    frame_size: tuple[int, int] = CUTSCENE_FRAME_SIZE,
    alpha: bool = False,
) -> dict:
    timing = compute_cutscene_timing(caption, hold_after_text)
    beat = {
        "sheet_key": sheet_key,
        "filename": filename,
        "frame_w": frame_size[0],
        "frame_h": frame_size[1],
        "alpha": alpha,
        "tag": tag,
        "caption": caption,
        "hold_after_text": float(hold_after_text),
        "accent": accent,
        **timing,
    }
    if kind:
        beat["kind"] = kind
    if vessel:
        beat["vessel"] = vessel
    return beat


INTRO_CUTSCENE_SCENES = [
    _make_cutscene_beat(
        "space",
        "cutscene_space_sheet.png",
        "LOG 01 // SANCTUARY DREADNOUGHT — DEEP SPACE",
        (
            "Aboard the Sanctuary Dreadnought — our home, our bastion — "
            "four combat vessels slumbered in the bay."
        ),
        3.2,
        COLOR_CYAN,
        kind="space",
    ),
    _make_cutscene_beat(
        "breach",
        "cutscene_breach_sheet.png",
        "LOG 02 // HULL BREACH — ALL SECTORS",
        (
            "The Jaredians breached every sector of the ship — "
            "led by the ruthless Jaredian General."
        ),
        3.2,
        COLOR_CRIMSON,
        kind="breach",
    ),
    _make_cutscene_beat(
        "hero_fall",
        "hero_fall_to_ghost_sheet.png",
        "LOG 03 // BRIDGE DECK — SPECTRAL AWAKENING",
        (
            "Struck down defending the bridge, your mortal body fell... "
            "yet your spirit refused to fade."
        ),
        3.2,
        COLOR_CYAN,
        kind="hero_fall",
        frame_size=CUTSCENE_HERO_FALL_FRAME_SIZE,
        alpha=True,
    ),
    _make_cutscene_beat(
        "vessel_harold",
        "vessel_closeup_harold_sheet.png",
        "CRYO-BAY POD 01 // DORMANT VESSEL: HAROLD",
        (
            "UNIT-01 HAROLD — Balanced Tactician. Armed with Pistol & AK-47, "
            "deploying armed reinforcement squads."
        ),
        2.9,
        CHARACTER_CONFIGS["harold"]["accent"],
        kind="vessel",
        vessel="harold",
    ),
    _make_cutscene_beat(
        "vessel_mj",
        "vessel_closeup_mj_sheet.png",
        "CRYO-BAY POD 02 // DORMANT VESSEL: MJ",
        (
            "UNIT-02 MJ — Agile Duelist. Wielding Vandal & Karambit, "
            "dashing on wind currents with piercing cyan kunai."
        ),
        2.9,
        CHARACTER_CONFIGS["mj"]["accent"],
        kind="vessel",
        vessel="mj",
    ),
    _make_cutscene_beat(
        "vessel_bai",
        "vessel_closeup_bai_sheet.png",
        "CRYO-BAY POD 03 // DORMANT VESSEL: BAI",
        (
            "UNIT-03 BAI — Heavy Brawler. Carrying the Bisaya Gun (M16) "
            "and summoning Mt. Kanlaon's volcanic meteor fury."
        ),
        2.9,
        CHARACTER_CONFIGS["bai"]["accent"],
        kind="vessel",
        vessel="bai",
    ),
    _make_cutscene_beat(
        "vessel_dale",
        "vessel_closeup_dale_sheet.png",
        "CRYO-BAY POD 04 // DORMANT VESSEL: DALE",
        (
            "UNIT-04 DALE — Stealth Ops. Precision Glock 17 & Sniper Rifle, "
            "vanishing into Dark Mode shadow wisps."
        ),
        2.9,
        CHARACTER_CONFIGS["dale"]["accent"],
        kind="vessel",
        vessel="dale",
    ),
    _make_cutscene_beat(
        "lobby",
        "cutscene_lobby_sheet.png",
        "LOG 05 // SANCTUARY LOBBY — VESSELS AWAKENING",
        (
            "Bound to your invaded ship as a Ghost, one chance remains: "
            "possess a vessel in the Sanctuary Lobby, reclaim all five sectors, and end the General."
        ),
        3.4,
        COLOR_AMBER,
        kind="lobby",
    ),
]

ENDING_CUTSCENE_SCRIPTS = {
    "harold": [
        _make_cutscene_beat(
            "ending_harold_1",
            "ending_harold_1_sheet.png",
            "EPILOGUE 01 // HAROLD — COMMAND BRIDGE RECLAIMED",
            (
                "With Jared's Mask secured, Harold rallies the reinforcement squads "
                "on the reclaimed bridge as red alerts shift back to serene golden-cyan power."
            ),
            3.2,
            CHARACTER_CONFIGS["harold"]["accent"],
            vessel="harold",
        ),
        _make_cutscene_beat(
            "ending_harold_2",
            "ending_harold_2_sheet.png",
            "EPILOGUE 02 // HAROLD — SPIRIT AT PEACE",
            (
                "As the Sanctuary Dreadnought stabilizes among the stars, your cyan Ghost "
                "emerges in one final salute — dissolving peacefully into golden light."
            ),
            3.4,
            COLOR_CYAN,
            vessel="harold",
        ),
    ],
    "mj": [
        _make_cutscene_beat(
            "ending_mj_1",
            "ending_mj_1_sheet.png",
            "EPILOGUE 01 // MJ — OBSERVATION DECK",
            (
                "MJ dashes onto the reclaimed observation deck in a blur of cyan wind, "
                "spinning glowing kunai as the shattered Jaredian fleet retreats into deep space."
            ),
            3.2,
            CHARACTER_CONFIGS["mj"]["accent"],
            vessel="mj",
        ),
        _make_cutscene_beat(
            "ending_mj_2",
            "ending_mj_2_sheet.png",
            "EPILOGUE 02 // MJ — FULL ION OVERDRIVE",
            (
                "Holding Jared's Mask high as the starship's ion thrusters roar back to full speed, "
                "wind sparks swirl around MJ while the Ghost fades peacefully into the starlight."
            ),
            3.4,
            COLOR_CYAN,
            vessel="mj",
        ),
    ],
    "bai": [
        _make_cutscene_beat(
            "ending_bai_1",
            "ending_bai_1_sheet.png",
            "EPILOGUE 01 // BAI — THRONE CHAMBER TRIUMPH",
            (
                "Amid cooling Kanlaon volcanic embers, Bai slings the Bisaya Gun over his shoulder "
                "and hoists Jared's Mask high in triumph as fiery sparks ascend."
            ),
            3.2,
            CHARACTER_CONFIGS["bai"]["accent"],
            vessel="bai",
        ),
        _make_cutscene_beat(
            "ending_bai_2",
            "ending_bai_2_sheet.png",
            "EPILOGUE 02 // BAI — SANCTUARY RESTORED",
            (
                "Warm amber-gold light floods the healed Sanctuary Lobby; the Ghost gives Bai "
                "one grateful nod before ascending into glowing golden embers."
            ),
            3.4,
            COLOR_AMBER,
            vessel="bai",
        ),
    ],
    "dale": [
        _make_cutscene_beat(
            "ending_dale_1",
            "ending_dale_1_sheet.png",
            "EPILOGUE 01 // DALE — PURGING THE CORE",
            (
                "Enveloped in swirling violet Dark Mode tendrils, Dale lifts Jared's Mask above "
                "the reactor core, pulling the last crimson Jaredian corruption from the hull."
            ),
            3.2,
            CHARACTER_CONFIGS["dale"]["accent"],
            vessel="dale",
        ),
        _make_cutscene_beat(
            "ending_dale_2",
            "ending_dale_2_sheet.png",
            "EPILOGUE 02 // DALE — QUIET STARLIGHT",
            (
                "Calm starlight floods the quiet Sanctuary bridge as violet wisps settle "
                "into peaceful cyan stars and the Ghost finally finds eternal rest."
            ),
            3.4,
            COLOR_CYAN,
            vessel="dale",
        ),
    ],
}

# Flat lookup registry shared by tools/generate_assets.py, core/assets.py & scenes
CUTSCENE_SHEETS: dict[str, dict] = {}
for _beat in INTRO_CUTSCENE_SCENES:
    CUTSCENE_SHEETS[_beat["sheet_key"]] = {
        "filename": _beat["filename"],
        "frame_w": _beat["frame_w"],
        "frame_h": _beat["frame_h"],
        "num_frames": _beat["num_frames"],
        "cols": _beat["cols"],
        "rows": _beat["rows"],
        "duration": _beat["duration"],
        "fps": _beat["fps"],
        "alpha": _beat["alpha"],
    }
for _cid, _beats in ENDING_CUTSCENE_SCRIPTS.items():
    for _beat in _beats:
        CUTSCENE_SHEETS[_beat["sheet_key"]] = {
            "filename": _beat["filename"],
            "frame_w": _beat["frame_w"],
            "frame_h": _beat["frame_h"],
            "num_frames": _beat["num_frames"],
            "cols": _beat["cols"],
            "rows": _beat["rows"],
            "duration": _beat["duration"],
            "fps": _beat["fps"],
            "alpha": _beat["alpha"],
        }


"""
Central configuration, palette tokens, character/weapon/ability rosters,
combat tuning, Lobby sanctuary layout, and data-driven LEVEL_CONFIGS (Levels 1-5)
+ Boss Arena layout for Rise and Shoot.

No game loop or rendering code belongs here.
"""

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
}

# ---------------------------------------------------------------------------
# Player, Ghost & Combat Tuning
# ---------------------------------------------------------------------------
GHOST_SPEED = 275.0                  # px/s ethereal float speed in Lobby
PLAYER_SPEED = 240.0                 # px/s (diagonal normalized via math.hypot)
PLAYER_MAX_LIVES = 5
PLAYER_IFRAME_DURATION = 1.0         # Seconds of invulnerability after a hit
PLAYER_BLINK_INTERVAL = 0.1          # Blink cadence during i-frames
PLAYER_FIRE_COOLDOWN = 0.22          # Fallback fire cooldown
PLAYER_BULLET_SPEED = 540.0          # Fallback bullet speed
AUTO_AIM_RANGE = 420.0               # px lock-on range
PLAYER_HITBOX_SIZE = (28, 30)        # Forgiving hitbox (~60% of 48x48 sprite)

MIN_SPAWN_CLEARANCE = 180.0          # Minimum px from player spawn for enemies
HIT_FLASH_DURATION = 0.08            # Pure white hit-flash duration (seconds)
MAX_ACTIVE_VFX = 80                  # Performance budget cap for transient VFX
HINT_BANNER_DURATION = 3.5           # Seconds to display 1-line mechanic callout

DEFAULT_CHARACTER = "harold"

# ---------------------------------------------------------------------------
# Playable Character Roster (Harold, MJ, Bai)
# ---------------------------------------------------------------------------
CHARACTER_CONFIGS = {
    "harold": {
        "name": "HAROLD",
        "title": "Tactical Commander",
        "accent": (255, 202, 56),    # Amber-gold eyes
        "weapons": ["pistol", "ak47"],
        "weapons_label": "Pistol + AK-47",
        "ability": "npa_call",
        "ability_label": "NPA Call (3 Squad Allies)",
        "sprite_key": "harold",
        "lobby_tile": (5, 7),
    },
    "mj": {
        "name": "MJ",
        "title": "Radiant Duelist",
        "accent": (56, 242, 255),    # Ice-cyan eyes
        "weapons": ["vandal", "karambit"],
        "weapons_label": "Vandal + Karambit",
        "ability": "jett",
        "ability_label": "Jett (Blade Storm Dash)",
        "sprite_key": "mj",
        "lobby_tile": (10, 8),
    },
    "bai": {
        "name": "BAI",
        "title": "Volcanic Brawler",
        "accent": (255, 118, 42),    # Fiery-orange eyes
        "weapons": ["m16", "hands"],
        "weapons_label": "Bisaya Gun (M16) + Hands",
        "ability": "kanlaon",
        "ability_label": "Kanlaon (Meteor Volcano)",
        "sprite_key": "bai",
        "lobby_tile": (14, 7),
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
        "damage": 1,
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
        "damage": 2,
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
        "cooldown": 0.42,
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
}

# ---------------------------------------------------------------------------
# Signature Active Abilities (Triggered via E or Left Shift)
# ---------------------------------------------------------------------------
ABILITY_CONFIGS = {
    "npa_call": {
        "name": "NPA Call",
        "cooldown": 12.0,
        "duration": 9.0,
        "count": 3,
        "soldier_speed": 145.0,
        "sfx": "ability_npa",
        "accent": (255, 202, 56),
    },
    "jett": {
        "name": "Jett",
        "cooldown": 11.0,
        "duration": 7.5,
        "dash_speed": 520.0,
        "kunai_damage": 2,
        "kunai_speed": 680.0,
        "sfx": "ability_jett",
        "accent": (56, 242, 255),
    },
    "kanlaon": {
        "name": "Kanlaon",
        "cooldown": 13.0,
        "duration": 7.5,
        "meteor_interval": 0.55,
        "warning_time": 0.45,
        "aoe_radius": 68.0,
        "damage": 3,
        "sfx": "ability_kanlaon",
        "accent": (255, 118, 42),
    },
}

# ---------------------------------------------------------------------------
# Soul Knight Sanctuary Lobby Layout (20 cols x 12 rows below 64px HUD)
# Legend: # = Wall, . = Sanctuary Floor, R = Rug Center, r = Rug Border,
#         T = Flickering Torch, K = Tactical Console, G = Ghost Spawn
# ---------------------------------------------------------------------------
LOBBY_GRID = [
    "####################",
    "#..T....rrrr....T..#",
    "#.......RRRR.......#",
    "#..K....RRRR....K..#",
    "#.......RRRR.......#",
    "#....rrrRRRRrrr....#",
    "#....RRRRRRRRRR....#",
    "#....RRRRRRRRRR....#",
    "#....RRRRRRRRRR....#",
    "#..T.rrrGrrr.T.....#",
    "#..................#",
    "####################",
]

# ---------------------------------------------------------------------------
# Enemy Roster Stats (Enemy Roster.md)
# ---------------------------------------------------------------------------
ENEMY_STATS = {
    "scout": {
        "name": "Jaredian Scout",
        "hp": 2,
        "speed": 95.0,
        "behavior": "chase",
        "hitbox": (28, 30),
        "sprite_key": "scout",
    },
    "trooper": {
        "name": "Jaredian Trooper",
        "hp": 3,
        "speed": 80.0,
        "behavior": "ranged",
        "hitbox": (28, 32),
        "sprite_key": "trooper",
        "preferred_min": 185.0,
        "preferred_max": 290.0,
        "fire_cooldown": 1.65,
        "telegraph_time": 0.32,
        "bullet_speed": 265.0,
    },
    "guard": {
        "name": "Jaredian Guard",
        "hp": 4,
        "speed": 110.0,
        "chase_speed": 145.0,
        "behavior": "patrol",
        "hitbox": (30, 34),
        "sprite_key": "guard",
        "detect_range": 220.0,
        "fire_cooldown": 1.45,
        "telegraph_time": 0.28,
        "bullet_speed": 285.0,
    },
    "brute": {
        "name": "Jaredian Brute",
        "hp": 7,
        "speed": 75.0,
        "dash_speed": 340.0,
        "behavior": "charger",
        "hitbox": (44, 48),
        "sprite_key": "brute",
        "charge_range": 360.0,
        "telegraph_time": 0.65,
        "dash_duration": 0.55,
        "dash_cooldown": 2.1,
    },
}

# ---------------------------------------------------------------------------
# Jaredian General Boss Stats (Boss Fight Design.md)
# ---------------------------------------------------------------------------
BOSS_STATS = {
    "name": "JAREDIAN GENERAL",
    "max_hp": 60,
    "hitbox": (64, 70),
    "p1_speed": 105.0,
    "p2_speed": 145.0,
    "p3_speed": 170.0,
    "p1_cooldown": 1.8,
    "p2_cooldown": 1.35,
    "p3_cooldown": 1.0,
    "p1_bullet_speed": 245.0,
    "p2_bullet_speed": 285.0,
    "p3_bullet_speed": 315.0,
    "dash_speed": 390.0,
    "dash_telegraph": 0.65,
    "dash_duration": 0.55,
    "dash_recovery": 0.70,
}

# ---------------------------------------------------------------------------
# Data-Driven Campaign Levels (Levels 1-5)
# Every map_grid is strictly 20 columns x 12 rows.
# ---------------------------------------------------------------------------
LEVEL_CONFIGS = {
    1: {
        "name": "Outpost Entry",
        "subtitle": "Clear the Jaredian Scouts",
        "mechanic_tag": "AUTO-AIM",
        "mechanic_hint": "Move: WASD  |  Fire: SPACE/LMB  |  Switch Weapon: Q/RMB  |  Ability: E/SHIFT",
        "tile_theme": "outpost",
        "map_grid": [
            "####################",
            "#..................#",
            "#..P...............#",
            "#..................#",
            "#............S.....#",
            "#..................#",
            "#........S......S..#",
            "#..................#",
            "#.............S....#",
            "#..........E.......#",
            "#..................#",
            "####################",
        ],
        "waves": [
            [{"type": "scout", "count": 4}],
        ],
        "trap_cycle": None,
    },
    2: {
        "name": "Barricade Hall",
        "subtitle": "Use Cover Against Troopers",
        "mechanic_tag": "COVER",
        "mechanic_hint": "NEW: Crates block enemy fire — peek and shoot from cover!",
        "tile_theme": "barricade",
        "map_grid": [
            "####################",
            "#..................#",
            "#..P...............#",
            "#.....CC....CC.....#",
            "#...............S..#",
            "#..........S.......#",
            "#.....CC....CC.....#",
            "#...............S..#",
            "#...........S......#",
            "#................E.#",
            "#..................#",
            "####################",
        ],
        "waves": [
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 2}],
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 3}],
        ],
        "trap_cycle": None,
    },
    3: {
        "name": "Patrol Corridor",
        "subtitle": "Outmaneuver Jaredian Guards",
        "mechanic_tag": "PATROLS",
        "mechanic_hint": "NEW: Jaredian Guards patrol lanes and aggro at close range!",
        "tile_theme": "corridor",
        "map_grid": [
            "####################",
            "#..................#",
            "#..P.......S.......#",
            "#...CCC......CCC...#",
            "#..................#",
            "#..........S....S..#",
            "#..................#",
            "#...CCC......CCC...#",
            "#.........S........#",
            "#................E.#",
            "#..................#",
            "####################",
        ],
        "waves": [
            [{"type": "guard", "count": 2}, {"type": "trooper", "count": 2}],
            [{"type": "guard", "count": 3}, {"type": "trooper", "count": 2}],
        ],
        "trap_cycle": None,
    },
    4: {
        "name": "Hazard Vault",
        "subtitle": "Watch the Timed Floor Spikes",
        "mechanic_tag": "TRAPS",
        "mechanic_hint": "NEW: Amber warning means floor spikes are about to trigger!",
        "tile_theme": "vault",
        "map_grid": [
            "####################",
            "#..................#",
            "#..P...............#",
            "#.....C..^^..C.....#",
            "#..........S....S..#",
            "#.....^^....^^.....#",
            "#..................#",
            "#.....C..^^..C.....#",
            "#..........S....S..#",
            "#................E.#",
            "#..................#",
            "####################",
        ],
        "waves": [
            [{"type": "trooper", "count": 3}, {"type": "guard", "count": 2}],
            [{"type": "trooper", "count": 2}, {"type": "guard", "count": 3}],
        ],
        "trap_cycle": {"safe": 2.0, "telegraph": 0.6, "active": 1.2},
    },
    5: {
        "name": "Command Gate",
        "subtitle": "Survive the Brute Gauntlet",
        "mechanic_tag": "GAUNTLET",
        "mechanic_hint": "FINAL GATE: Watch for Brute charge lines — clear to unlock the General!",
        "tile_theme": "command",
        "map_grid": [
            "####################",
            "#..................#",
            "#..P...............#",
            "#.....C......C.....#",
            "#........^^.....S..#",
            "#............S.....#",
            "#........^^........#",
            "#.....C......C.....#",
            "#...........S...S..#",
            "#................E.#",
            "#..................#",
            "####################",
        ],
        "waves": [
            [{"type": "scout", "count": 2}, {"type": "trooper", "count": 2}, {"type": "brute", "count": 1}],
            [{"type": "guard", "count": 2}, {"type": "trooper", "count": 2}, {"type": "brute", "count": 1}],
            [{"type": "scout", "count": 2}, {"type": "guard", "count": 2}, {"type": "brute", "count": 2}],
        ],
        "trap_cycle": {"safe": 2.2, "telegraph": 0.6, "active": 1.1},
    },
}

# Symmetrical 20x12 Command Chamber for the Jaredian General Boss Fight
BOSS_ARENA_GRID = [
    "####################",
    "#..................#",
    "#..................#",
    "#...C..........C...#",
    "#..................#",
    "#..................#",
    "#..................#",
    "#...C..........C...#",
    "#..................#",
    "#.........P........#",
    "#..................#",
    "####################",
]

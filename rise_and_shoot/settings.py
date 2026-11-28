"""
Central configuration, palette tokens, combat tuning, and data-driven
LEVEL_CONFIGS (Levels 1-5) + Boss Arena layout for Rise and Shoot.

No game loop or rendering code belongs here.
"""

# ---------------------------------------------------------------------------
# Display, Grid & Loop Constants
# ---------------------------------------------------------------------------
TITLE = "Rise and Shoot"
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
HUD_HEIGHT = 64  # Reserved top bar so UI never overlaps playfield tiles

TILE_NATIVE_SIZE = 16
PIXEL_SCALE = 3
TILE_SIZE = TILE_NATIVE_SIZE * PIXEL_SCALE  # 48x48 display tile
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
# Canonical SFX Volumes (SFX Library.md)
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
}

# ---------------------------------------------------------------------------
# Player & Combat Tuning
# ---------------------------------------------------------------------------
PLAYER_SPEED = 240.0                 # px/s (diagonal normalized via math.hypot)
PLAYER_MAX_LIVES = 5
PLAYER_IFRAME_DURATION = 1.0         # Seconds of invulnerability after a hit
PLAYER_BLINK_INTERVAL = 0.1          # Blink cadence during i-frames
PLAYER_FIRE_COOLDOWN = 0.22          # Seconds between auto-aim blaster bolts
PLAYER_BULLET_SPEED = 540.0          # px/s
AUTO_AIM_RANGE = 420.0               # px lock-on range
PLAYER_HITBOX_SIZE = (28, 30)        # Forgiving hitbox (~60% of 48x48 sprite)

MIN_SPAWN_CLEARANCE = 180.0          # Minimum px from player spawn for enemies
HIT_FLASH_DURATION = 0.08            # Pure white hit-flash duration (seconds)
MAX_ACTIVE_VFX = 60                  # Performance budget cap for transient VFX
HINT_BANNER_DURATION = 3.5           # Seconds to display 1-line mechanic callout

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
# Legend:
#   # = Perimeter Wall (solid)
#   . = Walkable Floor
#   C = Crate / Pillar Cover (solid, blocks bullets)
#   ^ = Timed Floor Spike Trap (Safe -> Telegraph -> Active)
#   P = Player Spawn
#   E = Exit Portal (opens when all waves are cleared)
#   S = Enemy Spawn Point (>= 180px from P)
# ---------------------------------------------------------------------------
LEVEL_CONFIGS = {
    1: {
        "name": "Outpost Entry",
        "subtitle": "Clear the Jaredian Scouts",
        "mechanic_tag": "AUTO-AIM",
        "mechanic_hint": "Move: WASD/Arrows  |  Auto-Aim: SPACE or Mouse Click  |  Clear the Scouts!",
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


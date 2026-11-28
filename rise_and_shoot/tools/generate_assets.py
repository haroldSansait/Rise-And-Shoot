"""
Offline Pixel-Art Asset Baker for Rise and Shoot.

Generates all character sprite sheets, dungeon tileset, projectile & VFX sheets,
and a 4x-scaled visual verification contact sheet (`preview_all_assets.png`).

STRICT RULE: This is an offline development tool. It is NEVER imported by
runtime game modules (`main.py`, `level.py`, etc.).

Usage:
    python rise_and_shoot/tools/generate_assets.py
"""

import math
import os
import random
import pygame

# ---------------------------------------------------------------------------
# Canonical Color Palette Tokens (from Art Direction.md)
# ---------------------------------------------------------------------------
TRANSPARENT = (0, 0, 0, 0)

# Core tokens
OUTLINE = (20, 24, 36, 255)          # #141824 Deep Void / 1px Outline
FLOOR_BASE = (37, 42, 58, 255)       # #252A3A Dungeon Floor Base
FLOOR_DARK = (29, 33, 47, 255)       # Deep floor seam / recess
FLOOR_ACCENT = (49, 56, 77, 255)     # #31384D Dungeon Floor Accent
FLOOR_HI = (60, 69, 94, 255)         # Subtle bevel highlight

WALL_TOP = (74, 85, 114, 255)        # #4A5572 Wall / Cover Top
WALL_TOP_HI = (98, 112, 148, 255)    # Top bevel highlight
WALL_FRONT = (52, 60, 84, 255)       # #343C54 Wall / Cover Front
WALL_FRONT_DK = (36, 42, 60, 255)    # Front shadow / drop shadow

# Hero palette
HERO_MAIN = (46, 124, 246, 255)      # #2E7CF6 Hero Armor Primary
HERO_LIGHT = (96, 165, 255, 255)     # Hero specular armor
HERO_DARK = (28, 76, 170, 255)       # Hero armor shadow
HERO_VISOR = (56, 242, 255, 255)     # #38F2FF Hero Visor / Blaster
HERO_SCARF = (255, 209, 102, 255)    # Warm gold hero scarf accent
HERO_SCARF_DK = (204, 148, 48, 255)  # Scarf shadow

# Jaredian base armor
JAR_MAIN = (90, 94, 112, 255)        # #5A5E70 Jaredian Armor Base
JAR_LIGHT = (122, 128, 150, 255)     # Steel highlight
JAR_DARK = (56, 60, 76, 255)         # Steel shadow
JAR_GUN = (44, 48, 62, 255)          # Weapon dark gunmetal

# Tier accents
SCOUT_ACC = (124, 255, 91, 255)      # #7CFF5B Scout Accent
SCOUT_DK = (62, 168, 52, 255)
TROOPER_ACC = (255, 59, 92, 255)     # #FF3B5C Trooper / Enemy Bullet
TROOPER_DK = (176, 30, 58, 255)
GUARD_ACC = (255, 176, 32, 255)      # #FFB020 Guard / Hazard Warning
GUARD_DK = (184, 112, 16, 255)
BRUTE_ACC = (184, 50, 255, 255)      # #B832FF Brute / Boss P2 Enrage
BRUTE_DK = (112, 24, 170, 255)

WHITE = (255, 255, 255, 255)         # #FFFFFF Hit Flash / Core Glow
SILVER = (196, 206, 224, 255)        # Metallic spike / blade gleam


# ---------------------------------------------------------------------------
# Low-level Pixel Drawing Helpers
# ---------------------------------------------------------------------------
def new_surface(w: int, h: int) -> pygame.Surface:
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill(TRANSPARENT)
    return surf


def px(surf: pygame.Surface, x: int, y: int, color: tuple) -> None:
    if 0 <= x < surf.get_width() and 0 <= y < surf.get_height():
        surf.set_at((x, y), color)


def rect_px(surf: pygame.Surface, x: int, y: int, w: int, h: int, color: tuple) -> None:
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(surf, xx, yy, color)


def add_outline(surf: pygame.Surface, color: tuple = OUTLINE) -> pygame.Surface:
    """Apply a crisp 1px cardinal outline around all non-transparent pixels."""
    w, h = surf.get_size()
    out = surf.copy()
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y)).a == 0:
                # Check 4-neighbors
                has_neighbor = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and surf.get_at((nx, ny)).a > 0:
                        has_neighbor = True
                        break
                if has_neighbor:
                    out.set_at((x, y), color)
    return out


def make_dissolve_frame(base: pygame.Surface, stage: int, accent: tuple) -> pygame.Surface:
    """Create hit/death row frames cleanly derived from the character silhouette.

    stage 0: knockback flash (shifted left 1px, bright impact flash)
    stage 1: stagger / tilt down-left with bright sparks
    stage 2: collapsing / dissolving into pixel chunks
    stage 3: vaporized glowing energy sparks
    """
    w, h = base.get_size()
    surf = new_surface(w, h)
    rng = random.Random(stage * 97 + w * 13 + accent[0])

    if stage == 0:
        # Knockback 1px left + bright white-tinted flash on upper half
        for y in range(h):
            for x in range(w):
                c = base.get_at((x, y))
                if c.a > 0:
                    nx = max(0, x - 1)
                    if (c.r, c.g, c.b) == OUTLINE[:3]:
                        px(surf, nx, y, OUTLINE)
                    else:
                        # Blend toward white for punchy hit frame
                        blended = (
                            min(255, c.r + 120),
                            min(255, c.g + 120),
                            min(255, c.b + 120),
                            255,
                        )
                        px(surf, nx, y, blended)
        return surf

    if stage == 1:
        # Stagger back & slightly down, skewed left at top
        for y in range(h):
            skew = -1 if y < h // 2 else 0
            for x in range(w):
                c = base.get_at((x, y))
                if c.a > 0:
                    nx = x + skew
                    ny = min(h - 1, y + 1)
                    px(surf, nx, ny, c)
        # Add 2 crisp spark pixels near impact
        px(surf, w - 3, h // 3, WHITE)
        px(surf, w - 2, h // 3 + 1, accent)
        return surf

    if stage == 2:
        # Collapsing lower-half silhouette breaking into bright embers
        for y in range(h):
            for x in range(w):
                c = base.get_at((x, y))
                if c.a > 0:
                    # Squash vertically toward feet and scatter top pixels
                    ny = h - 1 - (h - 1 - y) // 2
                    if y < h // 3 and rng.random() < 0.65:
                        continue
                    if rng.random() < 0.25:
                        px(surf, x, max(0, ny - 1), accent)
                    else:
                        px(surf, x, ny, c)
        return surf

    # stage 3: Vaporized burst sparks (centered around mid-body)
    cx, cy = w // 2, h // 2 + 1
    offsets = [
        (-4, -3, accent), (4, -2, accent), (-3, 3, WHITE), (3, 2, accent),
        (0, -4, WHITE), (-5, 0, JAR_LIGHT), (5, 1, accent), (1, 4, JAR_DARK),
        (-2, -1, WHITE), (2, -3, WHITE),
    ]
    scale_f = max(1, w // 16)
    for ox, oy, col in offsets:
        sx = cx + ox * scale_f
        sy = cy + oy * scale_f
        px(surf, sx, sy, col)
        if scale_f > 1:
            px(surf, sx + 1, sy, col)
    return surf


# ---------------------------------------------------------------------------
# 1. Standard 16x16 Humanoid Character Builder (Hero, Scout, Trooper, Guard)
# ---------------------------------------------------------------------------
def draw_humanoid_16(kind: str, row: int, col: int) -> pygame.Surface:
    """Draw a 16x16 right-facing humanoid frame with feet aligned at y=14 (+1px outline -> y=15)."""
    # Row 3 uses derived hit/death from idle frame 0
    if row == 3:
        base = draw_humanoid_16(kind, 0, 0)
        accent_map = {
            "hero": HERO_VISOR,
            "scout": SCOUT_ACC,
            "trooper": TROOPER_ACC,
            "guard": GUARD_ACC,
        }
        return make_dissolve_frame(base, col, accent_map[kind])

    surf = new_surface(16, 16)

    # Vertical bob & leg stance offsets (feet bottom interior stays on y=14 when planted)
    body_dy = 0
    left_foot_x, right_foot_x = 5, 9
    left_foot_y, right_foot_y = 13, 13
    visor_glint = False
    weapon_dx = 0
    muzzle_flash = False
    charge_glow = False

    if row == 0:  # IDLE
        if col == 1:
            body_dy = 1
        elif col == 2:
            visor_glint = True
        elif col == 3:
            weapon_dx = 1
    elif row == 1:  # WALK
        if col == 0:
            left_foot_x, right_foot_x = 4, 10
            left_foot_y, right_foot_y = 13, 12
        elif col == 1:
            body_dy = -1
            left_foot_x, right_foot_x = 6, 8
        elif col == 2:
            left_foot_x, right_foot_x = 10, 4
            left_foot_y, right_foot_y = 13, 12
        elif col == 3:
            body_dy = -1
            left_foot_x, right_foot_x = 6, 8
    elif row == 2:  # ATTACK
        if col == 0:
            charge_glow = True
            weapon_dx = -1
        elif col == 1:
            weapon_dx = -1
            muzzle_flash = True
            body_dy = 1
        elif col == 2:
            weapon_dx = 1
        elif col == 3:
            weapon_dx = 0

    # Ensure feet baseline stays anchored on y=14 (with outline on y=15)
    # Draw legs first (x around 5..10, y=12..14)
    if kind == "hero":
        leg_col = HERO_DARK
        boot_col = HERO_MAIN
        armor_main = HERO_MAIN
        armor_light = HERO_LIGHT
        armor_dark = HERO_DARK
        visor_col = HERO_VISOR
    elif kind == "scout":
        leg_col = JAR_DARK
        boot_col = JAR_MAIN
        armor_main = JAR_MAIN
        armor_light = JAR_LIGHT
        armor_dark = JAR_DARK
        visor_col = SCOUT_ACC
    elif kind == "trooper":
        leg_col = JAR_DARK
        boot_col = TROOPER_DK
        armor_main = JAR_MAIN
        armor_light = JAR_LIGHT
        armor_dark = JAR_DARK
        visor_col = TROOPER_ACC
    else:  # guard
        leg_col = JAR_DARK
        boot_col = GUARD_DK
        armor_main = JAR_MAIN
        armor_light = JAR_LIGHT
        armor_dark = JAR_DARK
        visor_col = GUARD_ACC

    # Legs (2px wide boots anchored down to y=14)
    rect_px(surf, left_foot_x, left_foot_y, 2, 2, leg_col)
    px(surf, left_foot_x + 1, left_foot_y + 1, boot_col)
    rect_px(surf, right_foot_x, right_foot_y, 2, 2, leg_col)
    px(surf, right_foot_x + 1, right_foot_y + 1, boot_col)
    # Keep at least one boot touching y=14 on passing frames so midbottom stays grounded
    if body_dy == -1:
        px(surf, 6, 14, leg_col)
        px(surf, 8, 14, boot_col)

    # Flowing cape / scarf behind character (left side)
    if kind == "hero":
        scarf_shift = 1 if (row == 1 and col in (0, 2)) else 0
        rect_px(surf, 2 - scarf_shift, 7 + body_dy, 3, 2, HERO_SCARF)
        px(surf, 2 - scarf_shift, 9 + body_dy, HERO_SCARF_DK)
        px(surf, 3, 8 + body_dy, HERO_SCARF_DK)

    # Torso (x=5..10, y=8..12)
    ty = 8 + body_dy
    rect_px(surf, 5, ty, 6, 5, armor_main)
    rect_px(surf, 5, ty + 3, 6, 2, armor_dark)
    px(surf, 6, ty, armor_light)
    px(surf, 7, ty, armor_light)

    # Distinct chest / shoulder details per class
    if kind == "hero":
        # Glowing cyan core emblem + scarf collar
        rect_px(surf, 5, ty, 6, 1, HERO_SCARF)
        px(surf, 8, ty + 2, HERO_VISOR)
        px(surf, 9, ty + 2, WHITE if visor_glint else HERO_VISOR)
    elif kind == "scout":
        # Lean forward shoulder pads + lime diagonal chest stripe
        px(surf, 5, ty, SCOUT_ACC)
        px(surf, 7, ty + 1, SCOUT_ACC)
        px(surf, 8, ty + 2, SCOUT_DK)
    elif kind == "trooper":
        # Prominent crimson shoulder pauldrons
        rect_px(surf, 4, ty, 2, 2, TROOPER_ACC)
        rect_px(surf, 9, ty, 2, 2, TROOPER_ACC)
        px(surf, 7, ty + 2, TROOPER_DK)
    elif kind == "guard":
        # Heavy amber belt & shoulder trim
        rect_px(surf, 4, ty, 2, 2, GUARD_ACC)
        rect_px(surf, 5, ty + 3, 6, 1, GUARD_ACC)

    # Head / Helmet (x=4..11, y=2..7)
    hy = 2 + body_dy
    if kind == "hero":
        # Rounded sci-fi knight helmet
        rect_px(surf, 5, hy, 6, 6, armor_main)
        rect_px(surf, 6, hy, 4, 1, armor_light)
        px(surf, 5, hy + 5, armor_dark)
        # Wide glowing cyan visor facing right
        rect_px(surf, 7, hy + 2, 4, 2, visor_col)
        px(surf, 10, hy + 2, WHITE if visor_glint else visor_col)
        px(surf, 8, hy + 2, WHITE)
    elif kind == "scout":
        # Sleek hunched angular invader head with antennae nubs
        hy_s = hy + 1  # slightly shorter/leaner
        rect_px(surf, 5, hy_s, 6, 5, armor_main)
        px(surf, 5, hy_s - 1, SCOUT_DK)
        px(surf, 6, hy_s, armor_light)
        # Sharp lime visor slit
        rect_px(surf, 8, hy_s + 2, 3, 1, SCOUT_ACC)
        if visor_glint:
            px(surf, 10, hy_s + 2, WHITE)
    elif kind == "trooper":
        # Angular trooper helm with crimson stripe on top
        rect_px(surf, 5, hy, 6, 6, armor_main)
        rect_px(surf, 6, hy, 4, 1, TROOPER_ACC)
        rect_px(surf, 7, hy + 2, 4, 2, JAR_DARK)
        rect_px(surf, 8, hy + 2, 3, 1, TROOPER_ACC)
        if visor_glint:
            px(surf, 10, hy + 2, WHITE)
    elif kind == "guard":
        # Tall crested helmet (reaches y=1)
        hy_g = max(1, hy)
        rect_px(surf, 6, hy_g - 1 if hy_g > 1 else 1, 3, 1, GUARD_ACC)  # crest
        rect_px(surf, 5, hy_g, 6, 6, armor_main)
        px(surf, 6, hy_g, armor_light)
        # Amber T-visor
        rect_px(surf, 7, hy_g + 2, 4, 1, GUARD_ACC)
        px(surf, 9, hy_g + 3, GUARD_ACC)
        if visor_glint:
            px(surf, 10, hy_g + 2, WHITE)

    # Weapons / Right-facing Equipment
    wy = ty + 2
    if kind == "hero":
        # Pulse Blaster with cyan barrel
        gx = 10 + weapon_dx
        rect_px(surf, gx, wy, 4, 2, JAR_GUN)
        rect_px(surf, gx + 1, wy, 3, 1, HERO_VISOR)
        if charge_glow:
            px(surf, gx + 4, wy, HERO_VISOR)
        if muzzle_flash:
            px(surf, gx + 4, wy, WHITE)
            px(surf, gx + 4, wy - 1, HERO_VISOR)
            px(surf, gx + 4, wy + 1, HERO_VISOR)
    elif kind == "scout":
        # Energy melee claws / baton
        gx = 10 + weapon_dx
        slash_dy = -1 if (row == 2 and col in (0, 1)) else 0
        rect_px(surf, gx, wy + slash_dy, 3, 1, JAR_GUN)
        px(surf, gx + 2, wy + slash_dy, SCOUT_ACC)
        px(surf, gx + 3, wy + slash_dy + (1 if row == 2 and col == 1 else 0), WHITE if muzzle_flash else SCOUT_ACC)
    elif kind == "trooper":
        # Longer crimson plasma rifle
        gx = 9 + weapon_dx
        rect_px(surf, gx, wy, 5, 2, JAR_GUN)
        rect_px(surf, gx + 2, wy, 3, 1, TROOPER_ACC)
        if charge_glow:
            px(surf, gx + 5, wy, TROOPER_ACC)
        if muzzle_flash:
            px(surf, gx + 5, wy, WHITE)
            px(surf, gx + 5, wy - 1, TROOPER_ACC)
    elif kind == "guard":
        # Heavy front energy shield on right side (x=11..13)
        sx = 11 + (1 if (row == 2 and col in (1, 2)) else 0)
        rect_px(surf, sx, ty, 2, 5, JAR_DARK)
        rect_px(surf, sx + 1, ty, 1, 5, GUARD_ACC)
        px(surf, sx + 1, ty + 2, WHITE if (muzzle_flash or charge_glow) else GUARD_ACC)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 2. Heavy 24x24 Jaredian Brute Builder
# ---------------------------------------------------------------------------
def draw_brute_24(row: int, col: int) -> pygame.Surface:
    """Draw a 24x24 bulky heavy charger Jaredian Brute (feet anchored y=22 + outline y=23)."""
    if row == 3:
        base = draw_brute_24(0, 0)
        return make_dissolve_frame(base, col, BRUTE_ACC)

    surf = new_surface(24, 24)

    body_dy = 0
    l_leg_x, r_leg_x = 6, 14
    l_leg_y, r_leg_y = 18, 18
    arm_dx = 0
    glint = False
    enraged_glow = False

    if row == 0:
        if col == 1:
            body_dy = 1
        elif col == 2:
            glint = True
        elif col == 3:
            arm_dx = 1
    elif row == 1:
        if col == 0:
            l_leg_x, r_leg_x = 5, 15
            r_leg_y = 17
        elif col == 1:
            body_dy = -1
            l_leg_x, r_leg_x = 7, 13
        elif col == 2:
            l_leg_x, r_leg_x = 15, 5
            r_leg_y = 17
        elif col == 3:
            body_dy = -1
            l_leg_x, r_leg_x = 7, 13
    elif row == 2:  # Charge telegraph / slam
        enraged_glow = True
        if col == 0:
            body_dy = 1
            arm_dx = -1
        elif col == 1:
            body_dy = 1
            arm_dx = 2
        elif col == 2:
            arm_dx = 2
        elif col == 3:
            arm_dx = 0

    # Thick armored legs (down to y=22)
    rect_px(surf, l_leg_x, l_leg_y, 4, 5, JAR_DARK)
    rect_px(surf, l_leg_x + 1, l_leg_y + 3, 3, 2, BRUTE_DK)
    rect_px(surf, r_leg_x, r_leg_y, 4, 5, JAR_DARK)
    rect_px(surf, r_leg_x + 1, r_leg_y + 3, 3, 2, BRUTE_DK)
    if body_dy == -1:
        rect_px(surf, 8, 21, 3, 2, JAR_DARK)
        rect_px(surf, 13, 21, 3, 2, JAR_DARK)

    # Massive broad armored torso (x=4..19, y=9..18)
    ty = 9 + body_dy
    rect_px(surf, 5, ty, 14, 10, JAR_MAIN)
    rect_px(surf, 5, ty + 6, 14, 4, JAR_DARK)
    rect_px(surf, 6, ty, 12, 2, JAR_LIGHT)

    # Huge spiked violet/crimson shoulder pauldrons
    rect_px(surf, 3, ty - 1, 5, 5, BRUTE_DK)
    rect_px(surf, 3, ty - 1, 4, 2, BRUTE_ACC)
    px(surf, 4, ty - 2, SILVER)  # Shoulder spike
    rect_px(surf, 15, ty - 1, 5, 5, BRUTE_DK)
    rect_px(surf, 16, ty - 1, 4, 2, BRUTE_ACC)
    px(surf, 18, ty - 2, SILVER)

    # Glowing chest reactor core
    core_col = GUARD_ACC if enraged_glow else TROOPER_ACC
    rect_px(surf, 10, ty + 3, 5, 3, JAR_GUN)
    rect_px(surf, 11, ty + 4, 3, 1, core_col)
    if enraged_glow or glint:
        px(surf, 12, ty + 4, WHITE)

    # Heavy recessed bull-helmet head (x=8..17, y=3..9)
    hy = 3 + body_dy
    rect_px(surf, 8, hy, 9, 6, JAR_MAIN)
    rect_px(surf, 9, hy, 7, 1, JAR_LIGHT)
    # Horns
    px(surf, 7, hy - 1, SILVER)
    px(surf, 8, hy, SILVER)
    px(surf, 17, hy - 1, SILVER)
    px(surf, 16, hy, SILVER)
    # Glowing brute visor
    rect_px(surf, 11, hy + 2, 6, 2, JAR_GUN)
    rect_px(surf, 12, hy + 2, 5, 1, GUARD_ACC if enraged_glow else BRUTE_ACC)
    if glint or enraged_glow:
        px(surf, 16, hy + 2, WHITE)

    # Heavy battering gauntlet arm on right side
    gx = 17 + arm_dx
    rect_px(surf, gx, ty + 4, 4, 5, JAR_DARK)
    rect_px(surf, gx + 1, ty + 4, 3, 2, BRUTE_ACC)
    if enraged_glow and col in (1, 2):
        rect_px(surf, gx + 4, ty + 5, 1, 3, GUARD_ACC)
        px(surf, gx + 4, ty + 6, WHITE)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 3. 32x32 Jaredian General Boss Builder (Phase 1 Crimson & Phase 2 Enraged)
# ---------------------------------------------------------------------------
def draw_general_32(phase: int, row: int, col: int) -> pygame.Surface:
    """Draw 32x32 Jaredian General boss sprite (feet anchored y=30 + outline y=31)."""
    p2 = (phase == 2)
    trim = BRUTE_ACC if p2 else TROOPER_ACC
    trim_dk = BRUTE_DK if p2 else TROOPER_DK
    energy = GUARD_ACC if p2 else TROOPER_ACC
    cape_main = BRUTE_DK if p2 else TROOPER_DK
    cape_hi = BRUTE_ACC if p2 else TROOPER_ACC
    armor = (68, 62, 92, 255) if p2 else JAR_MAIN
    armor_lt = (118, 108, 152, 255) if p2 else JAR_LIGHT
    armor_dk = (42, 36, 62, 255) if p2 else JAR_DARK

    if row == 3:
        base = draw_general_32(phase, 0, 0)
        return make_dissolve_frame(base, col, energy)

    surf = new_surface(32, 32)

    body_dy = 0
    l_leg_x, r_leg_x = 10, 18
    cannon_dx = 0
    fire_flash = False
    charge = False
    glint = False
    cape_wave = 0

    if row == 0:  # IDLE
        if col == 1:
            body_dy = 1
            cape_wave = 1
        elif col == 2:
            glint = True
            cape_wave = -1
        elif col == 3:
            cannon_dx = 1
    elif row == 1:  # WALK / HOVER STRIDE
        cape_wave = 1 if col % 2 == 0 else -1
        if col == 0:
            l_leg_x, r_leg_x = 9, 19
        elif col == 1:
            body_dy = -1
            l_leg_x, r_leg_x = 11, 17
        elif col == 2:
            l_leg_x, r_leg_x = 19, 9
        elif col == 3:
            body_dy = -1
            l_leg_x, r_leg_x = 11, 17
    elif row == 2:  # ATTACK (Dual Cannon Barrage)
        if col == 0:
            charge = True
            cannon_dx = -1
        elif col == 1:
            fire_flash = True
            cannon_dx = -1
            body_dy = 1
        elif col == 2:
            fire_flash = True
            cannon_dx = 1
        elif col == 3:
            cannon_dx = 0

    # Flowing Commander Cape behind boss (x=2..10, y=10..28)
    rect_px(surf, 3, 11 + body_dy, 7, 16, cape_main)
    rect_px(surf, 2 + max(0, cape_wave), 17 + body_dy, 6, 11, cape_main)
    rect_px(surf, 4, 12 + body_dy, 3, 13, cape_hi)
    # Gold/trim bottom edge of cape
    rect_px(surf, 2 + max(0, cape_wave), 26 + body_dy, 6, 2, GUARD_ACC if p2 else SILVER)

    # Heavy Commander Legs (down to y=30)
    rect_px(surf, l_leg_x, 24, 4, 7, armor_dk)
    rect_px(surf, l_leg_x + 1, 26, 3, 5, armor)
    rect_px(surf, l_leg_x + 1, 29, 3, 2, trim)
    rect_px(surf, r_leg_x, 24, 4, 7, armor_dk)
    rect_px(surf, r_leg_x + 1, 26, 3, 5, armor)
    rect_px(surf, r_leg_x + 1, 29, 3, 2, trim)

    # Armored Chestplate (x=9..22, y=11..24)
    ty = 11 + body_dy
    rect_px(surf, 9, ty, 14, 13, armor)
    rect_px(surf, 9, ty + 9, 14, 4, armor_dk)
    rect_px(surf, 10, ty, 12, 2, armor_lt)

    # Ornate Commander Sash & Glowing Energy Core
    rect_px(surf, 9, ty + 9, 14, 2, GUARD_ACC if p2 else trim)
    rect_px(surf, 13, ty + 3, 6, 5, JAR_GUN)
    rect_px(surf, 14, ty + 4, 4, 3, energy)
    rect_px(surf, 15, ty + 5, 2, 1, WHITE)

    # Massive Layered Shoulder Pauldrons
    rect_px(surf, 6, ty - 1, 6, 6, trim_dk)
    rect_px(surf, 6, ty - 1, 5, 3, trim)
    rect_px(surf, 7, ty - 2, 3, 1, GUARD_ACC if p2 else SILVER)
    rect_px(surf, 19, ty - 1, 6, 6, trim_dk)
    rect_px(surf, 20, ty - 1, 5, 3, trim)
    rect_px(surf, 21, ty - 2, 3, 1, GUARD_ACC if p2 else SILVER)

    # Horned Commander Helmet (x=11..21, y=3..11)
    hy = 3 + body_dy
    rect_px(surf, 11, hy + 1, 10, 8, armor)
    rect_px(surf, 12, hy + 1, 8, 2, armor_lt)
    # Twin horns + central crown crest
    rect_px(surf, 9, hy - 1, 2, 3, GUARD_ACC if p2 else SILVER)
    px(surf, 10, hy + 1, trim)
    rect_px(surf, 21, hy - 1, 2, 3, GUARD_ACC if p2 else SILVER)
    px(surf, 21, hy + 1, trim)
    rect_px(surf, 15, hy - 2, 2, 4, energy)
    # Menacing glowing visor
    rect_px(surf, 13, hy + 4, 8, 3, JAR_GUN)
    rect_px(surf, 14, hy + 5, 7, 1, energy)
    if glint or p2:
        rect_px(surf, 18, hy + 5, 2, 1, WHITE)

    # Dual Energy Cannons (Upper shoulder-mount + lower arm cannon facing right)
    cx = 22 + cannon_dx
    # Upper cannon
    rect_px(surf, cx, ty + 1, 7, 3, JAR_GUN)
    rect_px(surf, cx + 1, ty + 1, 5, 1, trim)
    px(surf, cx + 6, ty + 2, energy)
    # Lower arm cannon
    rect_px(surf, cx - 1, ty + 6, 8, 4, JAR_GUN)
    rect_px(surf, cx, ty + 7, 6, 2, armor_dk)
    rect_px(surf, cx + 3, ty + 7, 4, 2, energy)

    if charge:
        px(surf, cx + 7, ty + 2, WHITE)
        px(surf, cx + 7, ty + 7, WHITE)
    if fire_flash:
        rect_px(surf, min(30, cx + 7), ty + 1, 2, 3, energy)
        px(surf, min(30, cx + 7), ty + 2, WHITE)
        rect_px(surf, min(30, cx + 7), ty + 6, 2, 4, energy)
        rect_px(surf, min(30, cx + 7), ty + 7, 1, 2, WHITE)

    # Phase 2 crackling energy aura sparkles around shoulders & crown
    if p2:
        spark_shift = col % 2
        px(surf, 5, ty - 3 + spark_shift, GUARD_ACC)
        px(surf, 24, hy + spark_shift, BRUTE_ACC)
        px(surf, 14 + spark_shift, hy - 3, WHITE)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 4. Dungeon Tileset Builder (16x16 cells, 8x4 grid -> 128x64)
# ---------------------------------------------------------------------------
def build_dungeon_tileset() -> pygame.Surface:
    sheet = new_surface(128, 64)

    def place(col: int, row: int, tile: pygame.Surface) -> None:
        sheet.blit(tile, (col * 16, row * 16))

    # --- ROW 0: Floor Variants & 3/4 Walls ---
    for variant in range(5):
        t = new_surface(16, 16)
        t.fill(FLOOR_BASE)
        # Subtle tile border bevel
        rect_px(t, 0, 0, 16, 1, FLOOR_ACCENT)
        rect_px(t, 0, 0, 1, 16, FLOOR_ACCENT)
        rect_px(t, 0, 15, 16, 1, FLOOR_DARK)
        rect_px(t, 15, 0, 1, 16, FLOOR_DARK)

        rng = random.Random(100 + variant * 31)
        for _ in range(10):
            rx, ry = rng.randint(2, 13), rng.randint(2, 13)
            px(t, rx, ry, FLOOR_ACCENT if rng.random() < 0.5 else FLOOR_DARK)

        if variant == 0:
            # Clean stone/metal plate with corner bolts
            for bx, by in ((2, 2), (13, 2), (2, 13), (13, 13)):
                px(t, bx, by, FLOOR_DARK)
        elif variant == 1:
            # Diagonal hairline crack
            for i in range(5):
                px(t, 4 + i, 5 + i, FLOOR_DARK)
            px(t, 8, 9, FLOOR_ACCENT)
            px(t, 9, 9, FLOOR_DARK)
        elif variant == 2:
            # Recessed metallic grate panel
            rect_px(t, 4, 4, 8, 8, FLOOR_DARK)
            for gy in (5, 7, 9):
                rect_px(t, 5, gy, 6, 1, FLOOR_ACCENT)
        elif variant == 3:
            # Seam split + panel highlight
            rect_px(t, 8, 1, 1, 14, FLOOR_DARK)
            rect_px(t, 9, 2, 1, 12, FLOOR_ACCENT)
            px(t, 4, 4, FLOOR_HI)
        elif variant == 4:
            # Command chamber subtle slate/violet inlaid floor
            rect_px(t, 2, 2, 12, 12, FLOOR_DARK)
            rect_px(t, 3, 3, 10, 10, FLOOR_BASE)
            for bx, by in ((3, 3), (12, 3), (3, 12), (12, 12)):
                px(t, bx, by, FLOOR_HI)
        place(variant, 0, t)

    # Wall tiles (Cols 5, 6, 7 of Row 0) — 3/4 perspective (top 10px cap + bottom 6px front)
    for w_idx in range(3):
        w = new_surface(16, 16)
        # Top cap (y=0..9)
        rect_px(w, 0, 0, 16, 10, WALL_TOP)
        rect_px(w, 0, 0, 16, 1, WALL_TOP_HI)
        rect_px(w, 0, 9, 16, 1, OUTLINE)
        # Front vertical face (y=10..15)
        rect_px(w, 0, 10, 16, 5, WALL_FRONT)
        rect_px(w, 0, 15, 16, 1, OUTLINE)
        # Brick / panel seams
        rect_px(w, 0, 1, 1, 8, WALL_FRONT)
        rect_px(w, 15, 1, 1, 8, WALL_FRONT_DK)
        rect_px(w, 7, 10, 1, 5, WALL_FRONT_DK)
        if w_idx == 1:
            # Accent tech trim on wall front
            rect_px(w, 3, 12, 3, 1, WALL_TOP_HI)
            rect_px(w, 10, 12, 3, 1, WALL_TOP_HI)
            rect_px(w, 4, 4, 8, 2, WALL_FRONT)
        elif w_idx == 2:
            # Heavy reinforced border block
            rect_px(w, 2, 2, 12, 6, WALL_FRONT)
            rect_px(w, 3, 3, 10, 4, WALL_TOP)
        place(5 + w_idx, 0, w)

    # --- ROW 1: Cover Props (Crates, Pillars, Barricade) + UI Icons ---
    # (0, 1) Reinforced Sci-Fi Crate (C)
    crate = new_surface(16, 16)
    rect_px(crate, 1, 1, 14, 14, OUTLINE)
    # Top face (y=2..9)
    rect_px(crate, 2, 2, 12, 8, WALL_TOP)
    rect_px(crate, 2, 2, 12, 1, WALL_TOP_HI)
    # Diagonal X-brace on top
    for i in range(6):
        px(crate, 3 + i, 3 + i, WALL_FRONT)
        px(crate, 12 - i, 3 + i, WALL_FRONT)
    rect_px(crate, 2, 9, 12, 1, OUTLINE)
    # Front vertical face (y=10..13)
    rect_px(crate, 2, 10, 12, 4, WALL_FRONT)
    rect_px(crate, 3, 11, 10, 2, WALL_FRONT_DK)
    # Subtle warning corner studs
    px(crate, 3, 11, GUARD_ACC)
    px(crate, 12, 11, GUARD_ACC)
    place(0, 1, crate)

    # (1, 1) Heavy Tech Pillar (Boss / Fortress Cover)
    pillar = new_surface(16, 16)
    rect_px(pillar, 1, 0, 14, 16, OUTLINE)
    rect_px(pillar, 2, 1, 12, 9, WALL_TOP)
    rect_px(pillar, 3, 2, 10, 7, WALL_TOP_HI)
    rect_px(pillar, 4, 3, 8, 5, WALL_FRONT)
    rect_px(pillar, 6, 4, 4, 3, HERO_VISOR)
    rect_px(pillar, 2, 10, 12, 5, WALL_FRONT)
    rect_px(pillar, 4, 11, 8, 3, WALL_FRONT_DK)
    px(pillar, 3, 12, WALL_TOP_HI)
    px(pillar, 12, 12, WALL_TOP_HI)
    place(1, 1, pillar)

    # (2, 1) Barricade Block
    bar = new_surface(16, 16)
    rect_px(bar, 1, 3, 14, 12, OUTLINE)
    rect_px(bar, 2, 4, 12, 5, WALL_TOP)
    rect_px(bar, 2, 4, 12, 1, WALL_TOP_HI)
    rect_px(bar, 2, 9, 12, 5, WALL_FRONT)
    for sx in (3, 7, 11):
        rect_px(bar, sx, 10, 2, 3, GUARD_ACC)
    place(2, 1, bar)

    # (3, 1) Scuffed Crate Variant
    crate2 = crate.copy()
    px(crate2, 6, 5, FLOOR_DARK)
    px(crate2, 7, 6, FLOOR_DARK)
    px(crate2, 8, 6, WALL_TOP_HI)
    place(3, 1, crate2)

    # (4, 1) UI Pixel Heart Full
    heart_full = new_surface(16, 16)
    heart_pattern = [
        "................",
        "................",
        "...RRR....RRR...",
        "..RWWWR..RRRRR..",
        ".RWWWRRRRRRRRRR.",
        ".RWWWRRRRRRRRRR.",
        ".RRRRRRRRRRRRRR.",
        "..RRRRRRRRRRRR..",
        "...RRRRRRRRRR...",
        "....RRRRRRRR....",
        ".....RRRRRR.....",
        "......RRRR......",
        ".......RR.......",
        "................",
        "................",
        "................",
    ]
    for y, row_str in enumerate(heart_pattern):
        for x, ch in enumerate(row_str):
            if ch == "R":
                px(heart_full, x, y, TROOPER_ACC)
            elif ch == "W":
                px(heart_full, x, y, WHITE)
    place(4, 1, add_outline(heart_full))

    # (5, 1) UI Pixel Heart Empty
    heart_empty = new_surface(16, 16)
    for y, row_str in enumerate(heart_pattern):
        for x, ch in enumerate(row_str):
            if ch in ("R", "W"):
                px(heart_empty, x, y, FLOOR_ACCENT)
    place(5, 1, add_outline(heart_empty))

    # (6, 1) UI Lock Icon
    lock = new_surface(16, 16)
    # Shackle
    rect_px(lock, 5, 2, 6, 2, SILVER)
    rect_px(lock, 5, 4, 2, 3, SILVER)
    rect_px(lock, 9, 4, 2, 3, SILVER)
    # Body
    rect_px(lock, 3, 7, 10, 7, JAR_MAIN)
    rect_px(lock, 4, 8, 8, 5, JAR_LIGHT)
    rect_px(lock, 7, 9, 2, 3, OUTLINE)
    place(6, 1, add_outline(lock))

    # (7, 1) UI Clear Checkmark Badge
    chk = new_surface(16, 16)
    rect_px(chk, 2, 2, 12, 12, HERO_DARK)
    rect_px(chk, 3, 3, 10, 10, HERO_VISOR)
    for cx, cy in ((5, 8), (6, 9), (7, 10), (8, 9), (9, 8), (10, 7), (11, 6)):
        rect_px(chk, cx, cy, 1, 2, WHITE)
    place(7, 1, add_outline(chk))

    # --- ROW 2: Timed Floor Spikes (Safe / Telegraph / Active / Active Shimmer) ---
    spike_positions = [(3, 3), (10, 3), (3, 10), (10, 10)]
    for state in range(4):
        sp = new_surface(16, 16)
        sp.fill(FLOOR_BASE)
        rect_px(sp, 1, 1, 14, 14, FLOOR_DARK)
        rect_px(sp, 2, 2, 12, 12, FLOOR_ACCENT)

        if state == 0:
            # Safe: recessed dark holes
            for sx, sy in spike_positions:
                rect_px(sp, sx, sy, 3, 3, OUTLINE)
                px(sp, sx + 1, sy + 1, FLOOR_DARK)
        elif state == 1:
            # Telegraph: glowing amber warning ring + rising tips
            rect_px(sp, 1, 1, 14, 1, GUARD_ACC)
            rect_px(sp, 1, 14, 14, 1, GUARD_ACC)
            rect_px(sp, 1, 1, 1, 14, GUARD_ACC)
            rect_px(sp, 14, 1, 1, 14, GUARD_ACC)
            for sx, sy in spike_positions:
                rect_px(sp, sx, sy, 3, 3, OUTLINE)
                px(sp, sx + 1, sy + 1, GUARD_ACC)
                px(sp, sx + 1, sy, WHITE)
        else:
            # Active: full gleaming spikes with crimson tips
            rect_px(sp, 1, 1, 14, 1, TROOPER_ACC)
            rect_px(sp, 1, 14, 14, 1, TROOPER_ACC)
            for sx, sy in spike_positions:
                rect_px(sp, sx, sy + 1, 3, 2, OUTLINE)
                rect_px(sp, sx, sy + 1, 3, 1, SILVER)
                px(sp, sx + 1, sy, WHITE if state == 2 else SILVER)
                px(sp, sx + 1, sy - 1 if sy > 0 else 0, TROOPER_ACC)
                if state == 3:
                    px(sp, sx + 2, sy, WHITE)
        place(state, 2, sp)

    # --- ROW 3: Exit Portal (Dormant + 4 Animated Active Vortex Frames) ---
    # (0, 3) Dormant Portal
    dormant = new_surface(16, 16)
    dormant.fill(FLOOR_BASE)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 5.5 <= d <= 7.4:
                px(dormant, x, y, WALL_TOP)
            elif 4.2 <= d < 5.5:
                px(dormant, x, y, OUTLINE)
            elif d < 4.2:
                px(dormant, x, y, FLOOR_DARK)
    # Four unlit rune nodes
    for rx, ry in ((7, 1), (8, 1), (7, 14), (8, 14), (1, 7), (14, 7)):
        px(dormant, rx, ry, WALL_FRONT)
    place(0, 3, dormant)

    # (1..4, 3) Animated Active Cyan/Gold Swirling Portal
    for f in range(4):
        port = new_surface(16, 16)
        port.fill(FLOOR_BASE)
        angle_offset = f * (math.pi / 2.0)
        for y in range(16):
            for x in range(16):
                dx, dy = x - 7.5, y - 7.5
                d = math.hypot(dx, dy)
                ang = math.atan2(dy, dx) + angle_offset
                if 5.8 <= d <= 7.4:
                    # Glowing rune stone rim
                    swirl = math.sin(ang * 4.0)
                    px(port, x, y, GUARD_ACC if swirl > 0.35 else WALL_TOP_HI)
                elif 2.2 <= d < 5.8:
                    # Swirling cyan/blue vortex arms
                    spiral = math.sin(ang * 2.0 + d * 1.1)
                    if spiral > 0.25:
                        px(port, x, y, HERO_VISOR)
                    elif spiral > -0.35:
                        px(port, x, y, HERO_MAIN)
                    else:
                        px(port, x, y, HERO_DARK)
                elif d < 2.2:
                    px(port, x, y, WHITE if (f % 2 == 0 or d < 1.3) else HERO_VISOR)
        place(1 + f, 3, port)

    return sheet


# ---------------------------------------------------------------------------
# 5. Projectiles Sheet (8x8 cells, 4x3 grid -> 32x24)
# ---------------------------------------------------------------------------
def build_projectiles_sheet() -> pygame.Surface:
    sheet = new_surface(32, 24)

    for col in range(4):
        # Row 0: Player Cyan Plasma Bolt (elongated pulsing energy bolt)
        p = new_surface(8, 8)
        pulse = col % 2
        rect_px(p, 1, 2, 6, 4, HERO_MAIN)
        rect_px(p, 2 - pulse, 3, 4 + pulse, 2, HERO_VISOR)
        rect_px(p, 3, 3, 2, 2, WHITE)
        sheet.blit(add_outline(p), (col * 8, 0))

        # Row 1: Enemy Crimson Plasma Orb (unmistakable bright white core!)
        e = new_surface(8, 8)
        r_outer = 2.8 if col % 2 == 0 else 2.5
        for y in range(8):
            for x in range(8):
                d = math.hypot(x - 3.5, y - 3.5)
                if d <= 1.3:
                    px(e, x, y, WHITE)
                elif d <= r_outer:
                    px(e, x, y, TROOPER_ACC)
        sheet.blit(add_outline(e), (col * 8, 8))

        # Row 2: Boss Energized Violet/Gold Orb (spinning arcs)
        b = new_surface(8, 8)
        ang0 = col * (math.pi / 2.0)
        for y in range(8):
            for x in range(8):
                dx, dy = x - 3.5, y - 3.5
                d = math.hypot(dx, dy)
                ang = math.atan2(dy, dx) + ang0
                if d <= 1.4:
                    px(b, x, y, WHITE)
                elif d <= 3.0:
                    px(b, x, y, GUARD_ACC if math.sin(ang * 2.0) > 0.2 else BRUTE_ACC)
        sheet.blit(add_outline(b), (col * 8, 16))

    return sheet


# ---------------------------------------------------------------------------
# 6. One-Shot VFX Effects Sheet (16x16 cells, 4x3 grid -> 64x48)
# ---------------------------------------------------------------------------
def build_effects_sheet() -> pygame.Surface:
    sheet = new_surface(64, 48)

    # Row 0: Muzzle Flash (cyan/white starburst)
    for col in range(4):
        fx = new_surface(16, 16)
        if col == 0:
            rect_px(fx, 6, 6, 4, 4, WHITE)
            for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                rect_px(fx, 7 + ox, 7 + oy, 2, 2, HERO_VISOR)
        elif col == 1:
            rect_px(fx, 5, 5, 6, 6, HERO_VISOR)
            rect_px(fx, 6, 6, 4, 4, WHITE)
            for ox, oy in ((-5, 0), (5, 0), (0, -5), (0, 5), (-3, -3), (3, -3), (-3, 3), (3, 3)):
                px(fx, 7 + ox, 7 + oy, HERO_VISOR)
        elif col == 2:
            for ox, oy in ((-5, -2), (5, 2), (-2, 5), (2, -5), (-4, 4), (4, -4)):
                rect_px(fx, 7 + ox, 7 + oy, 2, 2, HERO_VISOR)
            rect_px(fx, 7, 7, 2, 2, WHITE)
        else:
            for ox, oy in ((-6, -1), (6, 1), (0, -6), (1, 6)):
                px(fx, 7 + ox, 7 + oy, HERO_MAIN)
        sheet.blit(fx, (col * 16, 0))

    # Row 1: Bullet Impact Sparks (amber/white/cyan wall & hit spark)
    for col in range(4):
        fx = new_surface(16, 16)
        radius = 2 + col * 2
        if col == 0:
            rect_px(fx, 6, 6, 4, 4, WHITE)
            rect_px(fx, 5, 7, 6, 2, GUARD_ACC)
            rect_px(fx, 7, 5, 2, 6, GUARD_ACC)
        else:
            for k in range(8):
                ang = k * (math.pi / 4.0) + col * 0.25
                sx = int(round(7.5 + math.cos(ang) * radius))
                sy = int(round(7.5 + math.sin(ang) * radius))
                col_p = WHITE if (col == 1 and k % 2 == 0) else (GUARD_ACC if k % 2 == 0 else HERO_VISOR)
                px(fx, sx, sy, col_p)
                if col == 1:
                    px(fx, sx + 1, sy, col_p)
        sheet.blit(fx, (col * 16, 16))

    # Row 2: Enemy Defeat Burst / Shockwave Ring
    for col in range(4):
        fx = new_surface(16, 16)
        r_in = col * 1.8
        r_out = 2.8 + col * 1.6
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - 7.5, y - 7.5)
                if r_in <= d <= r_out:
                    if col == 0:
                        px(fx, x, y, WHITE if d < 1.8 else GUARD_ACC)
                    elif col == 1:
                        px(fx, x, y, WHITE if d < 3.0 else TROOPER_ACC)
                    elif col == 2:
                        if (x + y) % 2 == 0:
                            px(fx, x, y, GUARD_ACC if d > 5.0 else TROOPER_ACC)
                    else:
                        if (x * 3 + y * 5) % 4 == 0:
                            px(fx, x, y, BRUTE_ACC)
        sheet.blit(fx, (col * 16, 32))

    return sheet


# ---------------------------------------------------------------------------
# 7. Sheet Assemblers & Contact Sheet Preview
# ---------------------------------------------------------------------------
def build_character_sheet(cell_size: int, draw_fn) -> pygame.Surface:
    sheet = new_surface(cell_size * 4, cell_size * 4)
    for row in range(4):
        for col in range(4):
            frame = draw_fn(row, col)
            sheet.blit(frame, (col * cell_size, row * cell_size))
    return sheet


def draw_checkerboard(surf: pygame.Surface, cell: int = 16) -> None:
    c1 = (24, 28, 40)
    c2 = (34, 39, 54)
    w, h = surf.get_size()
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            col = c1 if ((x // cell) + (y // cell)) % 2 == 0 else c2
            pygame.draw.rect(surf, col, (x, y, cell, cell))


def build_preview_contact_sheet(sheets: list[tuple[str, pygame.Surface]], scale: int = 4) -> pygame.Surface:
    """Render every generated sheet at 4x scale onto a dark checkerboard with labels."""
    pygame.font.init()
    font = pygame.font.SysFont("consolas", 18, bold=True)

    pad = 24
    label_h = 26
    cols_layout = 3
    # Compute cell widths and heights for clean grid placement
    scaled_items = []
    for name, s in sheets:
        sw, sh = s.get_width() * scale, s.get_height() * scale
        scaled_items.append((name, pygame.transform.scale(s, (sw, sh))))

    # Arrange in rows of 3, ensuring each column fits both the sprite sheet and its label
    rows_items = [scaled_items[i:i + cols_layout] for i in range(0, len(scaled_items), cols_layout)]
    row_heights = []
    row_widths = []
    for r_items in rows_items:
        max_h = max(img.get_height() for _, img in r_items) + label_h + pad
        total_w = sum(max(img.get_width(), font.size(name)[0]) + pad for name, img in r_items) + pad
        row_heights.append(max_h)
        row_widths.append(total_w)

    canvas_w = max(row_widths)
    canvas_h = sum(row_heights) + pad + 40

    canvas = pygame.Surface((canvas_w, canvas_h))
    draw_checkerboard(canvas, cell=16)

    title_surf = font.render("RISE AND SHOOT — 4x PIXEL-ART ASSET VERIFICATION SHEET", True, HERO_VISOR[:3])
    canvas.blit(title_surf, (pad, 12))

    cy = 48
    for r_idx, r_items in enumerate(rows_items):
        cx = pad
        for name, img in r_items:
            lbl = font.render(name, True, (235, 240, 255))
            canvas.blit(lbl, (cx, cy))
            # Subtle border around each scaled sheet
            border_rect = pygame.Rect(cx - 1, cy + label_h - 1, img.get_width() + 2, img.get_height() + 2)
            pygame.draw.rect(canvas, (80, 92, 124), border_rect, 1)
            canvas.blit(img, (cx, cy + label_h))
            cx += max(img.get_width(), lbl.get_width()) + pad
        cy += row_heights[r_idx]

    return canvas


def main() -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()

    tools_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(tools_dir)
    assets_dir = os.path.join(project_root, "assets")

    sprites_dir = os.path.join(assets_dir, "sprites")
    tiles_dir = os.path.join(assets_dir, "tiles")
    vfx_dir = os.path.join(assets_dir, "vfx")
    sfx_dir = os.path.join(assets_dir, "sfx")

    for d in (sprites_dir, tiles_dir, vfx_dir, sfx_dir):
        os.makedirs(d, exist_ok=True)

    outputs: list[tuple[str, str, pygame.Surface]] = [
        ("hero_sheet.png (16x16, 4x4)", os.path.join(sprites_dir, "hero_sheet.png"),
         build_character_sheet(16, lambda r, c: draw_humanoid_16("hero", r, c))),
        ("jaredian_scout.png (16x16, 4x4)", os.path.join(sprites_dir, "jaredian_scout.png"),
         build_character_sheet(16, lambda r, c: draw_humanoid_16("scout", r, c))),
        ("jaredian_trooper.png (16x16, 4x4)", os.path.join(sprites_dir, "jaredian_trooper.png"),
         build_character_sheet(16, lambda r, c: draw_humanoid_16("trooper", r, c))),
        ("jaredian_guard.png (16x16, 4x4)", os.path.join(sprites_dir, "jaredian_guard.png"),
         build_character_sheet(16, lambda r, c: draw_humanoid_16("guard", r, c))),
        ("jaredian_brute.png (24x24, 4x4)", os.path.join(sprites_dir, "jaredian_brute.png"),
         build_character_sheet(24, draw_brute_24)),
        ("jaredian_general_p1.png (32x32, 4x4)", os.path.join(sprites_dir, "jaredian_general_p1.png"),
         build_character_sheet(32, lambda r, c: draw_general_32(1, r, c))),
        ("jaredian_general_p2.png (32x32, 4x4)", os.path.join(sprites_dir, "jaredian_general_p2.png"),
         build_character_sheet(32, lambda r, c: draw_general_32(2, r, c))),
        ("dungeon_tileset.png (16x16, 8x4)", os.path.join(tiles_dir, "dungeon_tileset.png"),
         build_dungeon_tileset()),
        ("projectiles.png (8x8, 4x3)", os.path.join(vfx_dir, "projectiles.png"),
         build_projectiles_sheet()),
        ("effects.png (16x16, 4x3)", os.path.join(vfx_dir, "effects.png"),
         build_effects_sheet()),
    ]

    for label, path, surf in outputs:
        pygame.image.save(surf, path)
        print(f"Saved {os.path.relpath(path, project_root)} ({surf.get_width()}x{surf.get_height()})")

    preview_path = os.path.join(tools_dir, "preview_all_assets.png")
    preview = build_preview_contact_sheet([(lbl, s) for lbl, _, s in outputs], scale=4)
    pygame.image.save(preview, preview_path)
    print(f"Saved {os.path.relpath(preview_path, project_root)} ({preview.get_width()}x{preview.get_height()})")

    pygame.quit()


if __name__ == "__main__":
    main()

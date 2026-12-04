"""
Offline High-Detail Pixel-Art Asset Baker for Rise and Shoot.

Generates all upgraded character sprite sheets (24x24 standard, 32x32 Brute,
48x48 General), Ghost & Playable Trio (Harold, MJ, Bai) with dormant +
eyes_ignite + combat rows, held weapon sprites (including Scatter Shotgun),
ability summons (NPA Red-Bandana Soldier, Jett, Mt. Kanlaon), dungeon &
lobby tilesets, projectiles, combat & ability VFX, and a zoomed verification
contact sheet (`preview_all_assets.png`).

STRICT RULE: Offline development tool ONLY. NEVER imported by runtime code.

Usage:
    python rise_and_shoot/tools/generate_assets.py
"""

import argparse
import io
import math
import os
import random
import struct
import sys
import pygame

# ---------------------------------------------------------------------------
# Canonical Color Palette Tokens (Art Direction.md + Expanded Roster)
# ---------------------------------------------------------------------------
TRANSPARENT = (0, 0, 0, 0)

# Core tokens
OUTLINE = (20, 24, 36, 255)           # #141824 Deep Void / 1px Outline
FLOOR_BASE = (37, 42, 58, 255)        # #252A3A Dungeon Floor Base
FLOOR_DARK = (27, 31, 45, 255)
FLOOR_ACCENT = (49, 56, 77, 255)      # #31384D Dungeon Floor Accent
FLOOR_HI = (64, 74, 102, 255)

WALL_TOP = (74, 85, 114, 255)         # #4A5572 Wall / Cover Top
WALL_TOP_HI = (104, 118, 156, 255)
WALL_FRONT = (52, 60, 84, 255)        # #343C54 Wall / Cover Front
WALL_FRONT_DK = (34, 40, 58, 255)

# Lobby warm sanctuary tones
LOBBY_FLOOR = (42, 46, 64, 255)
LOBBY_FLOOR_DK = (31, 35, 50, 255)
LOBBY_FLOOR_LT = (56, 62, 86, 255)
RUG_MAIN = (146, 36, 56, 255)
RUG_DARK = (98, 22, 38, 255)
RUG_GOLD = (232, 184, 72, 255)
WOOD_MAIN = (138, 86, 48, 255)
WOOD_DARK = (92, 54, 28, 255)
WOOD_LT = (176, 118, 70, 255)

# Skin tones
SKIN_MAIN = (236, 192, 158, 255)
SKIN_SHADE = (196, 146, 114, 255)
SKIN_HI = (250, 218, 192, 255)
SKIN_JETT = (244, 214, 194, 255)

# Character palettes
# Ghost
GHOST_CORE = (224, 252, 255, 235)
GHOST_BODY = (106, 234, 255, 205)
GHOST_EDGE = (56, 168, 232, 175)
GHOST_TAIL = (48, 134, 214, 125)

# Harold (Dark-olive/charcoal tactical jacket, sharp dark hair, amber-gold eyes)
HAROLD_HAIR = (28, 30, 40, 255)
HAROLD_HAIR_HI = (56, 60, 78, 255)
HAROLD_JACKET = (64, 78, 56, 255)
HAROLD_JACKET_LT = (92, 110, 78, 255)
HAROLD_JACKET_DK = (42, 52, 38, 255)
HAROLD_PANTS = (42, 46, 58, 255)
HAROLD_EYE = (255, 202, 56, 255)      # Glowing amber-gold eyes

# MJ (Sleek dark-navy/cyan streetwear hoodie & vest, stylish hair, ice-cyan eyes)
MJ_HAIR = (32, 36, 58, 255)
MJ_HAIR_HI = (68, 80, 124, 255)
MJ_HOODIE = (36, 56, 98, 255)
MJ_HOODIE_LT = (58, 92, 148, 255)
MJ_HOODIE_DK = (24, 36, 66, 255)
MJ_TRIM = (56, 242, 255, 255)
MJ_PANTS = (34, 38, 52, 255)
MJ_EYE = (72, 248, 255, 255)          # Glowing ice-cyan eyes

# Bai (Rugged crimson/denim casual-tactical vest, headband, spiky hair, fiery-orange eyes)
BAI_HAIR = (34, 26, 28, 255)
BAI_HAIR_HI = (72, 54, 58, 255)
BAI_VEST = (176, 44, 54, 255)
BAI_VEST_LT = (224, 72, 78, 255)
BAI_VEST_DK = (116, 26, 36, 255)
BAI_DENIM = (52, 74, 112, 255)
BAI_DENIM_DK = (34, 48, 76, 255)
BAI_EYE = (255, 116, 32, 255)         # Glowing fiery-orange eyes

# Dale (Sleek stealth-ops matte charcoal/obsidian jacket & hood, dark hair, neon-violet/white eyes)
DALE_HAIR = (24, 22, 34, 255)
DALE_HAIR_HI = (62, 54, 86, 255)
DALE_COAT = (40, 42, 56, 255)
DALE_COAT_LT = (68, 70, 92, 255)
DALE_COAT_DK = (24, 26, 36, 255)
DALE_TRIM = (196, 88, 255, 255)
DALE_PANTS = (28, 30, 42, 255)
DALE_EYE = (210, 118, 255, 255)       # Glowing neon-violet/white eyes

# Jaredian General Human Reference Palette (matched to attached sprite)
JARED_SKIN = (188, 126, 86, 255)
JARED_SKIN_HI = (216, 158, 118, 255)
JARED_SKIN_SH = (142, 88, 56, 255)
JARED_HAIR = (26, 28, 36, 255)
JARED_HAIR_HI = (56, 62, 78, 255)
JARED_JACKET = (82, 90, 98, 255)
JARED_JACKET_LT = (116, 126, 136, 255)
JARED_JACKET_DK = (48, 54, 62, 255)
JARED_SHIRT = (232, 238, 246, 255)
JARED_SHIRT_SH = (182, 192, 208, 255)
JARED_LANYARD = (46, 108, 222, 255)
JARED_LANYARD_LT = (96, 156, 248, 255)
JARED_PANTS = (38, 46, 64, 255)
JARED_PANTS_DK = (24, 30, 44, 255)
JARED_SHOE = (24, 26, 32, 255)

EYE_DORMANT = (36, 40, 54, 255)

# Classic Hero Defender palette
HERO_MAIN = (46, 124, 246, 255)
HERO_LIGHT = (96, 165, 255, 255)
HERO_DARK = (28, 76, 170, 255)
HERO_VISOR = (56, 242, 255, 255)
HERO_SCARF = (255, 209, 102, 255)
HERO_SCARF_DK = (204, 148, 48, 255)

# Jaredian armor & accents
JAR_MAIN = (90, 94, 112, 255)
JAR_LIGHT = (128, 134, 158, 255)
JAR_DARK = (54, 58, 74, 255)
JAR_GUN = (40, 44, 58, 255)

SCOUT_ACC = (124, 255, 91, 255)
SCOUT_DK = (60, 168, 50, 255)
TROOPER_ACC = (255, 59, 92, 255)
TROOPER_DK = (176, 30, 58, 255)
GUARD_ACC = (255, 176, 32, 255)
GUARD_DK = (184, 112, 16, 255)
BRUTE_ACC = (184, 50, 255, 255)
BRUTE_DK = (112, 24, 170, 255)

# Summons & VFX tokens
NPA_RED = (236, 44, 54, 255)
NPA_RED_DK = (158, 22, 32, 255)
NPA_OLIVE = (76, 98, 58, 255)
NPA_OLIVE_LT = (106, 132, 80, 255)
NPA_OLIVE_DK = (48, 64, 38, 255)

JETT_WHITE = (242, 248, 255, 255)
JETT_WHITE_SH = (188, 206, 226, 255)
JETT_BLUE = (46, 132, 228, 255)
JETT_BLUE_DK = (28, 82, 162, 255)
JETT_WIND = (116, 248, 255, 220)

LAVA_WHITE = (255, 250, 206, 255)
LAVA_YELLOW = (255, 214, 58, 255)
LAVA_ORANGE = (255, 112, 32, 255)
LAVA_RED = (212, 42, 36, 255)
ROCK_MAIN = (68, 62, 74, 255)
ROCK_DARK = (42, 38, 48, 255)
ROCK_LT = (98, 90, 108, 255)
ASH_GRAY = (118, 122, 138, 200)

WHITE = (255, 255, 255, 255)
SILVER = (196, 208, 228, 255)
STEEL_DK = (58, 66, 82, 255)
STEEL_MD = (96, 106, 126, 255)
STEEL_LT = (152, 164, 188, 255)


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


def circle_px(surf: pygame.Surface, cx: float, cy: float, r: float, color: tuple) -> None:
    x0 = max(0, int(math.floor(cx - r)))
    x1 = min(surf.get_width() - 1, int(math.ceil(cx + r)))
    y0 = max(0, int(math.floor(cy - r)))
    y1 = min(surf.get_height() - 1, int(math.ceil(cy + r)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if math.hypot(x - cx, y - cy) <= r:
                surf.set_at((x, y), color)


def add_outline(surf: pygame.Surface, color: tuple = OUTLINE, min_alpha: int = 80) -> pygame.Surface:
    """Apply a crisp 1px cardinal outline around all opaque/semi-opaque pixels."""
    w, h = surf.get_size()
    out = surf.copy()
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y)).a < min_alpha:
                has_neighbor = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and surf.get_at((nx, ny)).a >= min_alpha:
                        has_neighbor = True
                        break
                if has_neighbor:
                    out.set_at((x, y), color)
    return out


def make_dissolve_frame(base: pygame.Surface, stage: int, accent: tuple) -> pygame.Surface:
    """Create crisp hit/death frames derived from a character's base silhouette."""
    w, h = base.get_size()
    surf = new_surface(w, h)
    rng = random.Random(stage * 101 + w * 19 + accent[0])

    if stage == 0:
        # Knockback 1px left + bright white-tinted impact flash
        for y in range(h):
            for x in range(w):
                c = base.get_at((x, y))
                if c.a > 0:
                    nx = max(0, x - 1)
                    if (c.r, c.g, c.b) == OUTLINE[:3]:
                        px(surf, nx, y, OUTLINE)
                    else:
                        px(surf, nx, y, (min(255, c.r + 125), min(255, c.g + 125), min(255, c.b + 125), c.a))
        return surf

    if stage == 1:
        # Stagger back & slightly down with spark pixels
        for y in range(h):
            skew = -1 if y < h // 2 else 0
            for x in range(w):
                c = base.get_at((x, y))
                if c.a > 0:
                    px(surf, x + skew, min(h - 1, y + 1), c)
        px(surf, w - 4, h // 3, WHITE)
        px(surf, w - 3, h // 3 + 1, accent)
        return surf

    if stage == 2:
        # Collapsing silhouette breaking into glowing embers
        for y in range(h):
            for x in range(w):
                c = base.get_at((x, y))
                if c.a > 0:
                    ny = h - 1 - (h - 1 - y) // 2
                    if y < h // 3 and rng.random() < 0.60:
                        continue
                    px(surf, x, max(0, ny - 1) if rng.random() < 0.25 else ny, accent if rng.random() < 0.28 else c)
        return surf

    # stage 3: Vaporized burst sparks
    cx, cy = w // 2, h // 2 + 1
    offsets = [
        (-5, -4, accent), (5, -3, accent), (-4, 4, WHITE), (4, 3, accent),
        (0, -5, WHITE), (-6, 0, JAR_LIGHT), (6, 1, accent), (1, 5, JAR_DARK),
        (-2, -1, WHITE), (2, -3, WHITE), (-3, 2, accent), (3, -1, WHITE),
    ]
    scale_f = max(1, w // 24)
    for ox, oy, col in offsets:
        sx = cx + ox * scale_f
        sy = cy + oy * scale_f
        px(surf, sx, sy, col)
        if scale_f > 1:
            px(surf, sx + 1, sy, col)
    return surf


# ---------------------------------------------------------------------------
# 1. Ghost Spirit Sprite Sheet (24x24, 4 cols x 3 rows)
# ---------------------------------------------------------------------------
def draw_ghost_24(row: int, col: int) -> pygame.Surface:
    """Row 0: float_idle, Row 1: float_move, Row 2: possess_dive."""
    surf = new_surface(24, 24)

    if row == 2:
        # Dramatic horizontal spectral dive streak toward the right
        stretch = col
        cy = 12
        # Core diving orb moving right
        cx = 10 + col * 3
        # Trailing ethereal cyan ribbons
        for i in range(10 + stretch * 2):
            tx = cx - i
            spread = max(1, int(3.8 - i * 0.28))
            col_t = GHOST_CORE if i < 3 else (GHOST_BODY if i < 7 else GHOST_TAIL)
            rect_px(surf, tx, cy - spread, 1, spread * 2 + 1, col_t)
        circle_px(surf, cx, cy, 3.6 - col * 0.4, GHOST_CORE)
        px(surf, min(22, cx + 2), cy, WHITE)
        px(surf, min(22, cx + 1), cy - 1, WHITE)
        # Spark trails
        px(surf, max(1, cx - 7), cy - 4, HERO_VISOR)
        px(surf, max(1, cx - 5), cy + 4, WHITE)
        return add_outline(surf, (24, 52, 86, 220), min_alpha=150)

    bob = [0, -1, 0, 1][col]
    lean = 2 if row == 1 else 0
    tail_wave = [-1, 0, 1, 0][col]

    # Ethereal wispy tail at bottom-left
    ty = 17 + bob
    rect_px(surf, 7 - lean + tail_wave, ty, 3, 2, GHOST_TAIL)
    rect_px(surf, 5 - lean + tail_wave, ty + 1, 3, 2, GHOST_TAIL)
    px(surf, 4 - lean, ty + 2, GHOST_TAIL)
    rect_px(surf, 10 - lean, ty, 5, 2, GHOST_EDGE)
    px(surf, 14 - lean - tail_wave, ty + 1, GHOST_TAIL)

    # Floating spectral robe/body
    by = 10 + bob
    rect_px(surf, 7 + lean // 2, by, 10, 7, GHOST_BODY)
    rect_px(surf, 8 + lean // 2, by + 1, 8, 5, GHOST_CORE)
    rect_px(surf, 6 + lean // 2, by + 3, 2, 4, GHOST_EDGE)
    rect_px(surf, 16 + lean // 2, by + 3, 2, 3, GHOST_EDGE)

    # Rounded luminous spirit head
    hy = 4 + bob
    rect_px(surf, 8 + lean, hy, 8, 7, GHOST_CORE)
    rect_px(surf, 9 + lean, hy - 1, 6, 1, GHOST_BODY)
    rect_px(surf, 7 + lean, hy + 1, 1, 5, GHOST_BODY)
    rect_px(surf, 16 + lean, hy + 1, 1, 5, GHOST_BODY)
    # Specular crown glow
    rect_px(surf, 10 + lean, hy, 4, 1, WHITE)

    # Bright glowing cyan/white eyes facing right
    ex = 11 + lean
    ey = hy + 3
    rect_px(surf, ex, ey, 2, 2, OUTLINE)
    rect_px(surf, ex + 3, ey, 2, 2, OUTLINE)
    px(surf, ex + 1, ey, HERO_VISOR if col % 2 == 0 else WHITE)
    px(surf, ex + 4, ey, HERO_VISOR if col % 2 == 0 else WHITE)

    # Floating cyan spirit wisps
    if row == 1:
        px(surf, 3, 9 + bob, HERO_VISOR)
        px(surf, 2, 13 + bob, GHOST_BODY)
        px(surf, 4, 15 + bob, WHITE)
    else:
        px(surf, 5, 6 + (col % 2), HERO_VISOR)
        px(surf, 19, 8 - (col % 2), WHITE)

    return add_outline(surf, (24, 52, 86, 235), min_alpha=155)


# ---------------------------------------------------------------------------
# 2. Playable Trio 24x24 Sheets (Harold, MJ, Bai) — 4 cols x 6 rows
#    Row 0: dormant (unlit eyes)
#    Row 1: eyes_ignite (spectral aura -> eyes snap open glowing!)
#    Row 2: idle (possessed, lit eyes)
#    Row 3: walk (possessed, 4-step run)
#    Row 4: attack (weapon recoil / swing lean)
#    Row 5: cols 0-1 ability cast glow, col 2 hit recoil, col 3 defeat collapse
# ---------------------------------------------------------------------------
def _draw_playable_24_pose(
    char_id: str,
    body_dy: int,
    l_foot: tuple[int, int],
    r_foot: tuple[int, int],
    eyes_lit: bool,
    eye_super_glow: bool = False,
    aura_stage: int = 0,
    attack_lean: int = 0,
    ability_glow: bool = False,
    glint: bool = False,
) -> pygame.Surface:
    surf = new_surface(24, 24)

    if char_id == "harold":
        hair, hair_hi = HAROLD_HAIR, HAROLD_HAIR_HI
        top_main, top_lt, top_dk = HAROLD_JACKET, HAROLD_JACKET_LT, HAROLD_JACKET_DK
        pants, boot = HAROLD_PANTS, (28, 30, 38, 255)
        eye_col = HAROLD_EYE
        accent = GUARD_ACC
    elif char_id == "mj":
        hair, hair_hi = MJ_HAIR, MJ_HAIR_HI
        top_main, top_lt, top_dk = MJ_HOODIE, MJ_HOODIE_LT, MJ_HOODIE_DK
        pants, boot = MJ_PANTS, (24, 28, 42, 255)
        eye_col = MJ_EYE
        accent = MJ_TRIM
    elif char_id == "dale":
        hair, hair_hi = DALE_HAIR, DALE_HAIR_HI
        top_main, top_lt, top_dk = DALE_COAT, DALE_COAT_LT, DALE_COAT_DK
        pants, boot = DALE_PANTS, (18, 20, 28, 255)
        eye_col = DALE_EYE
        accent = DALE_TRIM
    else:  # bai
        hair, hair_hi = BAI_HAIR, BAI_HAIR_HI
        top_main, top_lt, top_dk = BAI_VEST, BAI_VEST_LT, BAI_VEST_DK
        pants, boot = BAI_DENIM, (44, 34, 34, 255)
        eye_col = BAI_EYE
        accent = LAVA_ORANGE

    # Legs & boots (grounded at y=22 so outline sits on y=23)
    lx, ly = l_foot
    rx, ry = r_foot
    rect_px(surf, lx, ly - 3, 3, 4, pants)
    rect_px(surf, lx, ly, 4, 2, boot)
    px(surf, lx + 2, ly, STEEL_MD)
    rect_px(surf, rx, ry - 3, 3, 4, pants)
    rect_px(surf, rx, ry, 4, 2, boot)
    px(surf, rx + 2, ry, STEEL_MD)

    # Torso (x=7..16, y=11..18)
    tx = 7 + attack_lean
    ty = 11 + body_dy
    rect_px(surf, tx, ty, 10, 7, top_main)
    rect_px(surf, tx, ty + 5, 10, 2, top_dk)
    rect_px(surf, tx + 1, ty, 8, 2, top_lt)

    # Character-distinct torso / collar / vest details
    if char_id == "harold":
        # Charcoal tactical inner vest + collar + belt buckle + shoulder tabs
        rect_px(surf, tx + 3, ty + 1, 5, 5, (42, 46, 56, 255))
        rect_px(surf, tx + 4, ty + 1, 3, 1, STEEL_MD)
        rect_px(surf, tx + 4, ty + 3, 3, 1, STEEL_DK)
        rect_px(surf, tx + 1, ty + 5, 8, 1, (32, 34, 42, 255))
        px(surf, tx + 5, ty + 5, GUARD_ACC)  # brass buckle
        px(surf, tx + 2, ty, HAROLD_JACKET_LT)
        px(surf, tx + 7, ty, HAROLD_JACKET_LT)
    elif char_id == "mj":
        # Streetwear hoodie hood rim + cyan zip line & tactical chest strap
        rect_px(surf, tx - 1, ty, 2, 3, MJ_HOODIE_DK)  # hood back drape
        rect_px(surf, tx + 4, ty + 1, 2, 6, MJ_HOODIE_DK)
        rect_px(surf, tx + 5, ty + 1, 1, 5, MJ_TRIM)  # glowing cyan zip trim
        px(surf, tx + 2, ty + 2, MJ_TRIM)
        px(surf, tx + 8, ty + 2, MJ_TRIM)
        px(surf, tx + 5, ty + 2, WHITE)
    elif char_id == "dale":
        # Sleek matte-charcoal stealth-ops jacket + obsidian tactical vest + violet trim
        rect_px(surf, tx - 1, ty - 1, 2, 4, DALE_COAT_DK)  # lowered stealth hood collar
        rect_px(surf, tx + 2, ty + 1, 6, 5, DALE_COAT_DK)  # obsidian tactical rig
        rect_px(surf, tx + 3, ty + 2, 4, 2, DALE_COAT_LT)  # chest plate highlight
        rect_px(surf, tx + 5, ty + 1, 1, 5, DALE_TRIM)     # subtle neon-violet stealth seam
        px(surf, tx + 2, ty + 4, DALE_TRIM)
        px(surf, tx + 7, ty + 4, DALE_TRIM)
        rect_px(surf, tx + 1, ty + 5, 8, 1, (20, 22, 32, 255))
        px(surf, tx + 5, ty + 5, WHITE)
    else:  # bai
        # Rugged open crimson tactical vest over dark charcoal tee + denim belt
        rect_px(surf, tx + 3, ty + 1, 4, 6, (38, 40, 50, 255))  # inner dark shirt
        rect_px(surf, tx + 1, ty + 1, 2, 5, BAI_VEST_LT)
        rect_px(surf, tx + 7, ty + 1, 2, 5, BAI_VEST_LT)
        rect_px(surf, tx + 1, ty + 6, 8, 1, BAI_DENIM_DK)
        px(surf, tx + 5, ty + 6, LAVA_YELLOW)

    # Arms (left back arm + right front arm)
    rect_px(surf, tx - 1, ty + 1, 2, 5, top_dk)
    px(surf, tx - 1, ty + 5, (32, 34, 44, 255) if char_id == "dale" else SKIN_SHADE)
    rect_px(surf, tx + 9, ty + 1, 2, 5, top_main if char_id != "bai" else SKIN_MAIN)
    px(surf, tx + 10, ty + 5, (36, 38, 48, 255) if char_id == "dale" else (SKIN_MAIN if char_id != "bai" else LAVA_ORANGE))

    # Head & Face (x=7..16, y=3..11)
    hx = 7 + attack_lean
    hy = 3 + body_dy
    rect_px(surf, hx + 1, hy + 2, 8, 7, SKIN_MAIN)
    rect_px(surf, hx + 1, hy + 7, 8, 2, SKIN_SHADE)
    rect_px(surf, hx + 7, hy + 3, 2, 3, SKIN_HI)

    # Character-distinct hairstyles
    if char_id == "harold":
        # Sharp dark tactical side-swept hair
        rect_px(surf, hx, hy + 1, 10, 3, hair)
        rect_px(surf, hx + 1, hy, 8, 2, hair)
        rect_px(surf, hx, hy + 3, 2, 4, hair)  # back hair
        rect_px(surf, hx + 2, hy + 1, 4, 1, hair_hi)
        px(surf, hx + 9, hy + 2, hair)  # front fringe
    elif char_id == "mj":
        # Stylish dark-indigo layered hair with swept bangs
        rect_px(surf, hx, hy + 1, 10, 3, hair)
        rect_px(surf, hx + 2, hy, 7, 2, hair)
        rect_px(surf, hx, hy + 3, 3, 4, hair)
        rect_px(surf, hx + 3, hy + 1, 4, 1, hair_hi)
        px(surf, hx + 8, hy + 3, hair)
        px(surf, hx + 9, hy + 3, hair_hi)
    elif char_id == "dale":
        # Stealth-ops dark cowl/hood framing sharp dark hair & lower face mask
        rect_px(surf, hx - 1, hy + 1, 11, 3, DALE_COAT)
        rect_px(surf, hx, hy, 9, 2, DALE_COAT_LT)
        rect_px(surf, hx - 1, hy + 3, 3, 6, DALE_COAT_DK)
        rect_px(surf, hx + 2, hy + 2, 7, 2, hair)
        rect_px(surf, hx + 3, hy + 2, 4, 1, hair_hi)
        # Sleek charcoal tactical half-mask over chin/mouth
        rect_px(surf, hx + 2, hy + 7, 7, 2, DALE_COAT_DK)
        px(surf, hx + 6, hy + 7, DALE_COAT_LT)
    else:  # bai
        # Spiky hair + iconic crimson headband!
        rect_px(surf, hx, hy + 1, 10, 2, hair)
        px(surf, hx + 1, hy, hair)
        px(surf, hx + 3, hy - 1, hair)
        px(surf, hx + 4, hy, hair_hi)
        px(surf, hx + 6, hy - 1, hair)
        px(surf, hx + 8, hy, hair)
        rect_px(surf, hx, hy + 3, 2, 3, hair)
        # Crimson headband + trailing tie on left
        rect_px(surf, hx, hy + 2, 10, 2, BAI_VEST)
        rect_px(surf, hx + 2, hy + 2, 6, 1, BAI_VEST_LT)
        rect_px(surf, hx - 2, hy + 3, 2, 1, BAI_VEST)
        px(surf, hx - 2, hy + 4, BAI_VEST_DK)

    # Eyes (facing right at hx+5 and hx+8, hy+5)
    ey = hy + 5
    if not eyes_lit:
        # Dormant closed/unlit eyes
        rect_px(surf, hx + 4, ey + 1, 2, 1, EYE_DORMANT)
        rect_px(surf, hx + 7, ey + 1, 2, 1, EYE_DORMANT)
    else:
        # Bright glowing neon eyes!
        rect_px(surf, hx + 4, ey, 2, 2, eye_col)
        rect_px(surf, hx + 7, ey, 2, 2, eye_col)
        if glint or eye_super_glow:
            px(surf, hx + 5, ey, WHITE)
            px(surf, hx + 8, ey, WHITE)
        if eye_super_glow:
            # Dramatic horizontal eye-flare glint
            px(surf, hx + 3, ey, eye_col)
            px(surf, hx + 9, ey, eye_col)
            px(surf, hx + 10, ey, WHITE)

    out = add_outline(surf)

    # Post-outline glowing aura effects (possession ignite or ability cast)
    if aura_stage == 1:
        # Spectral cyan wrap entering vessel
        for ox, oy in ((5, 8), (18, 9), (4, 14), (19, 14), (11, 1), (12, 1)):
            px(out, ox, oy, HERO_VISOR)
        px(out, 6, 5, WHITE)
        px(out, 17, 12, WHITE)
    elif aura_stage == 2:
        # Tight energy flare around head & shoulders as eyes ignite!
        for ox, oy in ((4, 6), (19, 6), (3, 11), (20, 11), (11, 0), (12, 0), (6, 2), (17, 2)):
            px(out, ox, oy, eye_col)
        for ox, oy in ((5, 7), (18, 7), (11, 1)):
            px(out, ox, oy, WHITE)
    elif aura_stage == 3:
        # Full neon pulse burst ring
        for ang_i in range(12):
            ang = ang_i * (math.pi / 6.0)
            ax = int(round(12 + math.cos(ang) * 9.5))
            ay = int(round(12 + math.sin(ang) * 9.5))
            px(out, ax, ay, eye_col if ang_i % 2 == 0 else WHITE)

    if ability_glow:
        for ox, oy in ((3, 12), (20, 12), (5, 5), (18, 5), (11, 1), (12, 1), (4, 18), (19, 18)):
            px(out, ox, oy, accent)
        px(out, 12, 2, WHITE)

    return out


def draw_playable_24(char_id: str, row: int, col: int) -> pygame.Surface:
    """Build all 6 animation rows for Harold, MJ, Bai, or Dale."""
    eye_acc = {
        "harold": HAROLD_EYE,
        "mj": MJ_EYE,
        "bai": BAI_EYE,
        "dale": DALE_EYE,
    }.get(char_id, HAROLD_EYE)

    if row == 0:  # DORMANT (eyes closed/dark unlit)
        dy = 1 if col in (1, 2) else 0
        return _draw_playable_24_pose(char_id, dy, (8, 21), (13, 21), eyes_lit=False)

    if row == 1:  # EYES_IGNITE (dramatic 4-frame possession sequence)
        if col == 0:
            return _draw_playable_24_pose(char_id, 0, (8, 21), (13, 21), eyes_lit=False, aura_stage=1)
        if col == 1:
            return _draw_playable_24_pose(char_id, 1, (8, 21), (13, 21), eyes_lit=True, aura_stage=1)
        if col == 2:
            return _draw_playable_24_pose(char_id, -1, (8, 21), (13, 21), eyes_lit=True, eye_super_glow=True, aura_stage=2)
        return _draw_playable_24_pose(char_id, 0, (8, 21), (13, 21), eyes_lit=True, eye_super_glow=True, aura_stage=3)

    if row == 2:  # IDLE (possessed, glowing eyes)
        dy = 1 if col == 1 else 0
        return _draw_playable_24_pose(char_id, dy, (8, 21), (13, 21), eyes_lit=True, glint=(col == 2))

    if row == 3:  # WALK (4-step run cycle)
        if col == 0:
            return _draw_playable_24_pose(char_id, 0, (6, 21), (15, 20), eyes_lit=True)
        if col == 1:
            return _draw_playable_24_pose(char_id, -1, (9, 21), (12, 21), eyes_lit=True)
        if col == 2:
            return _draw_playable_24_pose(char_id, 0, (15, 20), (6, 21), eyes_lit=True, glint=True)
        return _draw_playable_24_pose(char_id, -1, (9, 21), (12, 21), eyes_lit=True)

    if row == 4:  # ATTACK (recoil / swing lean)
        leans = [1, 2, 1, 0]
        dys = [0, 1, 0, 0]
        return _draw_playable_24_pose(
            char_id, dys[col], (7, 21), (14, 21),
            eyes_lit=True, eye_super_glow=(col == 1), attack_lean=leans[col]
        )

    # Row 5: col 0-1 ability cast, col 2 hit recoil, col 3 defeat collapse
    if col in (0, 1):
        return _draw_playable_24_pose(
            char_id, -1 if col == 1 else 0, (8, 21), (13, 21),
            eyes_lit=True, eye_super_glow=True, ability_glow=True, aura_stage=(2 if col == 0 else 3)
        )
    base = _draw_playable_24_pose(char_id, 0, (8, 21), (13, 21), eyes_lit=True)
    return make_dissolve_frame(base, 0 if col == 2 else 2, eye_acc)


# ---------------------------------------------------------------------------
# 3. Upgraded 24x24 Standard Enemies & Classic Hero (4x4 grid)
# ---------------------------------------------------------------------------
def draw_enemy_24(kind: str, row: int, col: int) -> pygame.Surface:
    """High-detail 24x24 humanoid for Hero fallback, Scout, Trooper, and Guard."""
    accent_map = {"hero": HERO_VISOR, "scout": SCOUT_ACC, "trooper": TROOPER_ACC, "guard": GUARD_ACC}
    if row == 3:
        base = draw_enemy_24(kind, 0, 0)
        return make_dissolve_frame(base, col, accent_map[kind])

    surf = new_surface(24, 24)
    body_dy = 0
    lx, ly, rx, ry = 8, 21, 13, 21
    weapon_dx = 0
    muzzle = False
    glint = False

    if row == 0:
        if col == 1:
            body_dy = 1
        elif col == 2:
            glint = True
        elif col == 3:
            weapon_dx = 1
    elif row == 1:
        if col == 0:
            lx, rx, ry = 6, 15, 20
        elif col == 1:
            body_dy = -1
            lx, rx = 9, 12
        elif col == 2:
            lx, rx, ly = 15, 6, 20
        elif col == 3:
            body_dy = -1
            lx, rx = 9, 12
    elif row == 2:
        if col == 0:
            weapon_dx = -1
        elif col == 1:
            weapon_dx = 1
            muzzle = True
            body_dy = 1
        elif col == 2:
            weapon_dx = 2

    if kind == "hero":
        am, alt, adk, vis, trim_dk = HERO_MAIN, HERO_LIGHT, HERO_DARK, HERO_VISOR, HERO_DARK
    elif kind == "scout":
        am, alt, adk, vis, trim_dk = JAR_MAIN, JAR_LIGHT, JAR_DARK, SCOUT_ACC, SCOUT_DK
    elif kind == "trooper":
        am, alt, adk, vis, trim_dk = JAR_MAIN, JAR_LIGHT, JAR_DARK, TROOPER_ACC, TROOPER_DK
    else:
        am, alt, adk, vis, trim_dk = JAR_MAIN, JAR_LIGHT, JAR_DARK, GUARD_ACC, GUARD_DK

    # Legs & armored boots
    rect_px(surf, lx, ly - 3, 3, 4, adk)
    rect_px(surf, lx, ly, 4, 2, trim_dk)
    rect_px(surf, rx, ry - 3, 3, 4, adk)
    rect_px(surf, rx, ry, 4, 2, trim_dk)

    # Torso
    ty = 11 + body_dy
    rect_px(surf, 7, ty, 10, 7, am)
    rect_px(surf, 7, ty + 5, 10, 2, adk)
    rect_px(surf, 8, ty, 8, 2, alt)

    if kind == "hero":
        rect_px(surf, 4, ty + 1, 3, 3, HERO_SCARF)
        rect_px(surf, 7, ty, 10, 1, HERO_SCARF)
        rect_px(surf, 11, ty + 2, 3, 2, HERO_VISOR)
    elif kind == "scout":
        # Sleek diagonal lime stripe + agile backpack
        rect_px(surf, 5, ty + 1, 2, 4, SCOUT_DK)
        for i in range(4):
            px(surf, 8 + i, ty + 1 + i, SCOUT_ACC)
    elif kind == "trooper":
        # Heavy crimson pauldrons + chest plate seam
        rect_px(surf, 5, ty, 3, 4, TROOPER_DK)
        rect_px(surf, 5, ty, 3, 2, TROOPER_ACC)
        rect_px(surf, 14, ty, 3, 4, TROOPER_DK)
        rect_px(surf, 14, ty, 3, 2, TROOPER_ACC)
        rect_px(surf, 10, ty + 2, 3, 2, TROOPER_ACC)
    elif kind == "guard":
        # Heavy amber belt & pauldrons
        rect_px(surf, 5, ty, 3, 4, GUARD_DK)
        rect_px(surf, 5, ty, 3, 2, GUARD_ACC)
        rect_px(surf, 7, ty + 4, 10, 2, GUARD_ACC)

    # Head / Helmet (x=7..16, y=3..11)
    hy = 3 + body_dy
    if kind == "scout":
        hy += 1
        rect_px(surf, 7, hy, 9, 7, am)
        rect_px(surf, 8, hy, 7, 2, alt)
        rect_px(surf, 7, hy - 2, 1, 2, SCOUT_ACC)  # antenna
        rect_px(surf, 11, hy + 3, 5, 2, JAR_GUN)
        rect_px(surf, 12, hy + 3, 4, 1, SCOUT_ACC)
        if glint:
            px(surf, 15, hy + 3, WHITE)
    elif kind == "trooper":
        rect_px(surf, 7, hy, 10, 8, am)
        rect_px(surf, 8, hy, 8, 2, TROOPER_ACC)  # crimson crest stripe
        rect_px(surf, 10, hy + 3, 7, 3, JAR_GUN)
        rect_px(surf, 11, hy + 4, 6, 1, TROOPER_ACC)
        if glint:
            px(surf, 15, hy + 4, WHITE)
    elif kind == "guard":
        rect_px(surf, 9, max(1, hy - 2), 4, 2, GUARD_ACC)  # tall crest
        rect_px(surf, 7, hy, 10, 8, am)
        rect_px(surf, 8, hy, 8, 2, alt)
        rect_px(surf, 10, hy + 3, 7, 2, GUARD_ACC)  # T-visor
        rect_px(surf, 13, hy + 5, 2, 2, GUARD_ACC)
        if glint:
            px(surf, 15, hy + 3, WHITE)
    else:  # hero
        rect_px(surf, 7, hy, 10, 8, am)
        rect_px(surf, 8, hy, 8, 2, alt)
        rect_px(surf, 10, hy + 3, 7, 3, HERO_VISOR)
        rect_px(surf, 12, hy + 3, 3, 1, WHITE)

    # Weapons / Shield
    wy = ty + 3
    if kind == "scout":
        gx = 15 + weapon_dx
        slash_dy = -2 if (row == 2 and col in (0, 1)) else 0
        rect_px(surf, gx, wy + slash_dy, 4, 2, JAR_GUN)
        rect_px(surf, gx + 3, wy + slash_dy, 3, 2, WHITE if muzzle else SCOUT_ACC)
    elif kind == "trooper":
        gx = 13 + weapon_dx
        rect_px(surf, gx, wy, 8, 3, JAR_GUN)
        rect_px(surf, gx + 3, wy, 5, 1, TROOPER_ACC)
        if muzzle:
            rect_px(surf, min(21, gx + 7), wy - 1, 2, 4, TROOPER_ACC)
            px(surf, min(21, gx + 7), wy, WHITE)
    elif kind == "guard":
        sx = 16 + (1 if (row == 2 and col in (1, 2)) else 0)
        rect_px(surf, sx, ty - 1, 4, 9, JAR_DARK)
        rect_px(surf, sx + 2, ty - 1, 2, 9, GUARD_ACC)
        rect_px(surf, sx + 2, ty + 2, 2, 3, WHITE if muzzle else GUARD_ACC)
    else:
        gx = 14 + weapon_dx
        rect_px(surf, gx, wy, 7, 3, JAR_GUN)
        rect_px(surf, gx + 2, wy, 5, 1, HERO_VISOR)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 4. Upgraded 32x32 Jaredian Brute (4x4 grid -> 64x64 @ 2x)
# ---------------------------------------------------------------------------
def draw_brute_32(row: int, col: int) -> pygame.Surface:
    if row == 3:
        base = draw_brute_32(0, 0)
        return make_dissolve_frame(base, col, BRUTE_ACC)

    surf = new_surface(32, 32)
    body_dy = 0
    lx, rx = 8, 19
    ly, ry = 25, 25
    arm_dx = 0
    glint = False
    enraged = (row == 2)

    if row == 0:
        if col == 1:
            body_dy = 1
        elif col == 2:
            glint = True
        elif col == 3:
            arm_dx = 1
    elif row == 1:
        if col == 0:
            lx, rx, ry = 7, 20, 24
        elif col == 1:
            body_dy = -1
            lx, rx = 10, 17
        elif col == 2:
            lx, rx, ly = 20, 7, 24
        elif col == 3:
            body_dy = -1
            lx, rx = 10, 17
    elif row == 2:
        if col == 0:
            body_dy = 1
            arm_dx = -1
        elif col in (1, 2):
            body_dy = 1 if col == 1 else 0
            arm_dx = 2

    # Heavy legs (down to y=30)
    rect_px(surf, lx, ly, 5, 6, JAR_DARK)
    rect_px(surf, lx + 1, ly + 3, 4, 3, BRUTE_DK)
    rect_px(surf, rx, ry, 5, 6, JAR_DARK)
    rect_px(surf, rx + 1, ry + 3, 4, 3, BRUTE_DK)

    # Massive armored torso
    ty = 12 + body_dy
    rect_px(surf, 7, ty, 18, 13, JAR_MAIN)
    rect_px(surf, 7, ty + 8, 18, 5, JAR_DARK)
    rect_px(surf, 8, ty, 16, 3, JAR_LIGHT)

    # Huge spiked violet pauldrons
    rect_px(surf, 4, ty - 2, 7, 7, BRUTE_DK)
    rect_px(surf, 4, ty - 2, 6, 3, BRUTE_ACC)
    rect_px(surf, 5, ty - 4, 2, 2, SILVER)
    rect_px(surf, 20, ty - 2, 7, 7, BRUTE_DK)
    rect_px(surf, 21, ty - 2, 6, 3, BRUTE_ACC)
    rect_px(surf, 24, ty - 4, 2, 2, SILVER)

    # Chest reactor core
    core_col = GUARD_ACC if enraged else TROOPER_ACC
    rect_px(surf, 13, ty + 4, 7, 5, JAR_GUN)
    rect_px(surf, 14, ty + 5, 5, 3, core_col)
    if enraged or glint:
        rect_px(surf, 15, ty + 6, 3, 1, WHITE)

    # Bull-horned helmet
    hy = 4 + body_dy
    rect_px(surf, 10, hy, 12, 8, JAR_MAIN)
    rect_px(surf, 11, hy, 10, 2, JAR_LIGHT)
    rect_px(surf, 8, hy - 2, 2, 3, SILVER)
    rect_px(surf, 22, hy - 2, 2, 3, SILVER)
    rect_px(surf, 14, hy + 3, 8, 3, JAR_GUN)
    rect_px(surf, 15, hy + 4, 7, 1, GUARD_ACC if enraged else BRUTE_ACC)
    if enraged or glint:
        rect_px(surf, 19, hy + 4, 2, 1, WHITE)

    # Battering gauntlet
    gx = 23 + arm_dx
    rect_px(surf, gx, ty + 5, 5, 7, JAR_DARK)
    rect_px(surf, gx + 1, ty + 5, 4, 3, BRUTE_ACC)
    if enraged and col in (1, 2):
        rect_px(surf, min(29, gx + 5), ty + 6, 2, 5, GUARD_ACC)
        px(surf, min(29, gx + 5), ty + 8, WHITE)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 5A. Jaredian General — Phase 1 Human Form (32x32, 4 cols x 5 rows -> 128x160)
#     Matched faithfully to reference sprite: stocky brown-skinned man, short
#     black side-parted hair, dark grey zip-up jacket over white collared shirt,
#     blue lanyard + white ID badge on chest, dark navy pants, black shoes.
#     Row 0: idle | Row 1: walk | Row 2: pistol_shoot | Row 3: command_groom
#     Row 4: hit_mount (cols 0-1 hit recoil, cols 2-3 leap/board mech)
# ---------------------------------------------------------------------------
def draw_jared_human_32(row: int, col: int) -> pygame.Surface:
    if row == 4 and col in (0, 1):
        base = draw_jared_human_32(0, 0)
        return make_dissolve_frame(base, col, TROOPER_ACC)

    surf = new_surface(32, 32)
    body_dy = 0
    lx, rx = 10, 17
    ly, ry = 25, 25
    shooting = (row == 2)
    pointing = (row == 3)
    mounting = (row == 4 and col >= 2)
    yelling = pointing and (col in (1, 2, 3))

    if row == 0:  # Idle breathing
        body_dy = 1 if col in (1, 2) else 0
    elif row == 1:  # Walk 4-frame weighty authoritative stride (with arm & jacket shift)
        if col == 0:
            lx, rx, ly, ry = 7, 19, 25, 24
            body_dy = 0
        elif col == 1:
            body_dy, lx, rx, ly, ry = -1, 11, 16, 25, 25
        elif col == 2:
            lx, rx, ly, ry = 19, 7, 24, 25
            body_dy = 0
        else:
            body_dy, lx, rx, ly, ry = -1, 11, 16, 25, 25
    elif row == 2:  # Pistol shoot stance
        lx, rx = 8, 18
        body_dy = 1 if col == 1 else 0
    elif row == 3:  # Command Groom pointing + aura
        lx, rx = 9, 18
        body_dy = -1 if col in (1, 2) else 0
    elif mounting:  # Leap upward to board mech
        body_dy = -3 if col == 2 else -5
        lx, rx = 11, 17
        ly, ry = 23 + body_dy // 2, 24 + body_dy // 2

    # Dark navy pants & black shoes (grounded at y=30)
    rect_px(surf, lx, ly, 5, 4, JARED_PANTS)
    rect_px(surf, lx, ly + 3, 5, 1, JARED_PANTS_DK)
    rect_px(surf, lx, ly + 4, 5, 2, JARED_SHOE)
    px(surf, lx + 3, ly + 4, STEEL_DK)

    rect_px(surf, rx, ry, 5, 4, JARED_PANTS)
    rect_px(surf, rx, ry + 3, 5, 1, JARED_PANTS_DK)
    rect_px(surf, rx, ry + 4, 5, 2, JARED_SHOE)
    px(surf, rx + 3, ry + 4, STEEL_DK)

    # Stocky torso (x=7..24, y=14..25)
    ty = 14 + body_dy
    # Dark grey zip-up jacket outer body
    rect_px(surf, 7, ty, 17, 11, JARED_JACKET)
    rect_px(surf, 8, ty, 15, 2, JARED_JACKET_LT)
    rect_px(surf, 7, ty + 8, 17, 3, JARED_JACKET_DK)
    # White collared shirt visible down the center
    rect_px(surf, 12, ty + 1, 7, 10, JARED_SHIRT)
    rect_px(surf, 12, ty + 8, 7, 3, JARED_SHIRT_SH)
    # Shirt collar wings
    rect_px(surf, 11, ty, 3, 2, JARED_SHIRT)
    rect_px(surf, 17, ty, 3, 2, JARED_SHIRT)
    # Iconic BLUE LANYARD hanging in a V with WHITE ID BADGE on chest!
    px(surf, 13, ty + 1, JARED_LANYARD)
    px(surf, 14, ty + 2, JARED_LANYARD)
    px(surf, 14, ty + 3, JARED_LANYARD_LT)
    px(surf, 17, ty + 1, JARED_LANYARD)
    px(surf, 16, ty + 2, JARED_LANYARD)
    px(surf, 16, ty + 3, JARED_LANYARD_LT)
    px(surf, 15, ty + 4, JARED_LANYARD)
    # White ID badge with metallic clip
    rect_px(surf, 14, ty + 5, 3, 4, JARED_SHIRT_SH)
    rect_px(surf, 14, ty + 5, 3, 3, WHITE)
    px(surf, 15, ty + 5, STEEL_MD)
    px(surf, 15, ty + 7, JARED_LANYARD)

    # Left back arm (with subtle authoritative walk swing in row 1)
    walk_l_swing = -1 if (row == 1 and col == 0) else (1 if (row == 1 and col == 2) else 0)
    walk_r_swing = -walk_l_swing
    if shooting:
        rect_px(surf, 6, ty + 2, 4, 4, JARED_JACKET_DK)
    elif pointing:
        # Clenched fist at side
        rect_px(surf, 5, ty + 2, 3, 6, JARED_JACKET_DK)
        rect_px(surf, 5, ty + 7, 3, 3, JARED_SKIN)
        px(surf, 6, ty + 7, JARED_SKIN_HI)
    else:
        rect_px(surf, 5 + walk_l_swing, ty + 1, 3, 7, JARED_JACKET_DK)
        rect_px(surf, 5 + walk_l_swing, ty + 8, 3, 2, JARED_SKIN_SH)

    # Head & Face (stocky round jaw, brown skin, short black side-parted hair)
    hx = 10
    hy = 4 + body_dy
    rect_px(surf, hx + 1, hy + 2, 10, 9, JARED_SKIN)
    rect_px(surf, hx + 1, hy + 9, 10, 2, JARED_SKIN_SH)
    rect_px(surf, hx + 2, hy + 3, 3, 3, JARED_SKIN_HI)  # cheek/forehead highlight
    px(surf, hx, hy + 5, JARED_SKIN_SH)  # left ear
    # Short black side-parted hair
    rect_px(surf, hx + 1, hy, 10, 3, JARED_HAIR)
    rect_px(surf, hx, hy + 1, 11, 3, JARED_HAIR)
    rect_px(surf, hx, hy + 3, 2, 3, JARED_HAIR)  # sideburn/back hair
    rect_px(surf, hx + 3, hy + 1, 4, 1, JARED_HAIR_HI)
    px(surf, hx + 9, hy + 2, JARED_HAIR_HI)
    # Furrowed stern eyebrows & intense eyes
    rect_px(surf, hx + 3, hy + 4, 3, 1, JARED_HAIR)
    rect_px(surf, hx + 7, hy + 4, 3, 1, JARED_HAIR)
    px(surf, hx + 4, hy + 5, OUTLINE)
    px(surf, hx + 8, hy + 5, OUTLINE)
    px(surf, hx + 5, hy + 5, WHITE)
    px(surf, hx + 9, hy + 5, WHITE)
    # Broad nose & stern / yelling mouth
    px(surf, hx + 6, hy + 7, JARED_SKIN_SH)
    if yelling:
        rect_px(surf, hx + 5, hy + 8, 4, 2, (110, 28, 34, 255))
        rect_px(surf, hx + 6, hy + 8, 2, 1, WHITE)  # teeth
    else:
        rect_px(surf, hx + 5, hy + 9, 4, 1, JARED_SKIN_SH)

    # Right front arm + Sci-Fi Pistol / Pointing Command Pose
    if shooting:
        # Two-handed grip holding heavy glowing sci-fi pistol
        gx = 17 + (1 if col == 2 else 0)
        gy = ty + 2
        rect_px(surf, 16, gy + 1, 5, 3, JARED_JACKET)
        rect_px(surf, 19, gy + 1, 3, 3, JARED_SKIN)
        # Heavy sci-fi pistol (purple/cyan/steel matching reference!)
        rect_px(surf, gx + 2, gy - 1, 8, 4, STEEL_DK)
        rect_px(surf, gx + 3, gy - 1, 6, 1, STEEL_LT)
        rect_px(surf, gx + 3, gy + 1, 5, 1, HERO_VISOR)
        px(surf, gx + 3, gy, BRUTE_ACC)
        rect_px(surf, gx + 2, gy + 3, 2, 2, STEEL_DK)
        if col in (1, 2):
            # Bright fiery muzzle flash!
            rect_px(surf, min(28, gx + 10), gy - 2, 3, 5, LAVA_ORANGE)
            rect_px(surf, min(29, gx + 10), gy - 1, 2, 3, LAVA_YELLOW)
            px(surf, min(30, gx + 10), gy, WHITE)
    elif pointing:
        # Dramatic extended pointing arm!
        ext = 1 if col in (1, 2) else 0
        rect_px(surf, 20, ty + 1, 6 + ext, 4, JARED_JACKET)
        rect_px(surf, 20, ty + 1, 5 + ext, 1, JARED_JACKET_LT)
        rect_px(surf, 26 + ext, ty + 2, 3, 2, JARED_SKIN)
        px(surf, min(30, 29 + ext), ty + 2, JARED_SKIN_HI)  # pointing finger
    else:
        rect_px(surf, 22 + walk_r_swing, ty + 1, 3, 7, JARED_JACKET)
        rect_px(surf, 22 + walk_r_swing, ty + 8, 3, 2, JARED_SKIN)

    out = add_outline(surf)

    # Magenta-gold aura sparks during Groom cast
    if pointing and col >= 1:
        for ox, oy in ((3, 6), (28, 5), (2, 16), (29, 18), (14, 1), (18, 1)):
            px(out, ox, oy, GUARD_ACC if (ox + col) % 2 == 0 else BRUTE_ACC)
        if col == 2:
            px(out, 15, 2, WHITE)
            px(out, 27, 10, WHITE)

    return out


# ---------------------------------------------------------------------------
# 5B. Upgraded 48x48 Jaredian General Battle Mech (P2 & P3, 4x4 -> 96x96 @ 2x)
#     Open-cockpit / glass-canopy battle mech with JARED'S HUMAN HEAD, HAIR,
#     GREY JACKET COLLAR & BLUE LANYARD clearly visible piloting inside +
#     twin shoulder missile pods!
# ---------------------------------------------------------------------------
def draw_general_48(phase: int, row: int, col: int) -> pygame.Surface:
    p3 = (phase >= 3)
    trim = BRUTE_ACC if p3 else TROOPER_ACC
    trim_dk = BRUTE_DK if p3 else TROOPER_DK
    energy = GUARD_ACC if p3 else TROOPER_ACC
    armor = (74, 58, 96, 255) if p3 else (96, 100, 118, 255)
    armor_lt = (132, 112, 168, 255) if p3 else (142, 148, 172, 255)
    armor_dk = (42, 32, 62, 255) if p3 else (52, 56, 72, 255)

    if row == 3:
        base = draw_general_48(phase, 0, 0)
        return make_dissolve_frame(base, col, energy)

    surf = new_surface(48, 48)
    body_dy = 0
    lx, rx = 14, 28
    cannon_dx = 0
    fire_flash = False
    charge = False

    if row == 0:
        if col == 1:
            body_dy = 1
        elif col == 3:
            cannon_dx = 1
    elif row == 1:
        if col == 0:
            lx, rx = 12, 30
        elif col == 1:
            body_dy, lx, rx = -1, 15, 27
        elif col == 2:
            lx, rx = 30, 12
        elif col == 3:
            body_dy, lx, rx = -1, 15, 27
    elif row == 2:
        if col == 0:
            charge, cannon_dx = True, -1
        elif col == 1:
            fire_flash, cannon_dx, body_dy = True, -1, 1
        elif col == 2:
            fire_flash, cannon_dx = True, 2

    # Heavy Mech Legs (grounded at y=46)
    for leg_x in (lx, rx):
        rect_px(surf, leg_x, 35, 6, 11, armor_dk)
        rect_px(surf, leg_x + 1, 36, 4, 8, armor)
        rect_px(surf, leg_x + 1, 43, 5, 3, trim)
        px(surf, leg_x + 2, 43, GUARD_ACC if p3 else SILVER)

    # Heavy Mech Chassis / Torso
    ty = 17 + body_dy
    rect_px(surf, 12, ty, 24, 18, armor)
    rect_px(surf, 12, ty + 12, 24, 6, armor_dk)
    rect_px(surf, 14, ty, 20, 3, armor_lt)
    rect_px(surf, 12, ty + 12, 24, 3, GUARD_ACC if p3 else trim)

    # Reactor Core on Lower Chest
    rect_px(surf, 19, ty + 5, 10, 7, JAR_GUN)
    rect_px(surf, 21, ty + 6, 6, 5, energy)
    rect_px(surf, 23, ty + 7, 2, 3, WHITE)

    # TWIN SHOULDER MISSILE PODS (Left x=4..12, Right x=35..43)
    for pod_x in (4, 35):
        rect_px(surf, pod_x, ty - 7, 9, 10, armor_dk)
        rect_px(surf, pod_x + 1, ty - 7, 7, 3, trim)
        rect_px(surf, pod_x + 1, ty - 4, 7, 6, JAR_GUN)
        # 4 Missile warhead tips inside each pod!
        for mx in (pod_x + 2, pod_x + 5):
            for my in (ty - 3, ty):
                rect_px(surf, mx, my, 2, 2, LAVA_YELLOW if (fire_flash or p3) else TROOPER_ACC)
                px(surf, mx, my, WHITE if fire_flash else GUARD_ACC)

    # OPEN-COCKPIT / GLASS CANOPY HOUSING (y=4..19, x=14..33)
    hy = 4 + body_dy
    # Armored cockpit back wall & side roll-bars
    rect_px(surf, 14, hy + 1, 20, 14, armor_dk)
    rect_px(surf, 15, hy + 2, 18, 12, (28, 36, 52, 255))  # dark cockpit interior
    rect_px(surf, 14, hy, 20, 2, trim)  # top canopy brow

    # --- JARED PILOTING CLEARLY INSIDE THE COCKPIT! ---
    jx = 19
    jy = hy + 3
    # Jared's grey jacket shoulders, white shirt & blue lanyard visible at cockpit rim
    rect_px(surf, jx - 1, jy + 8, 12, 4, JARED_JACKET)
    rect_px(surf, jx + 2, jy + 8, 6, 4, JARED_SHIRT)
    px(surf, jx + 3, jy + 8, JARED_LANYARD)
    px(surf, jx + 6, jy + 8, JARED_LANYARD)
    rect_px(surf, jx + 4, jy + 9, 2, 2, JARED_LANYARD_LT)
    # Jared's brown-skinned face & stern expression
    rect_px(surf, jx + 1, jy + 2, 8, 6, JARED_SKIN)
    rect_px(surf, jx + 1, jy + 6, 8, 2, JARED_SKIN_SH)
    rect_px(surf, jx + 2, jy + 3, 2, 2, JARED_SKIN_HI)
    # Short black side-parted hair
    rect_px(surf, jx, jy, 10, 3, JARED_HAIR)
    rect_px(surf, jx + 2, jy, 4, 1, JARED_HAIR_HI)
    # Enraged glowing eyes in P3 or stern dark eyes in P2
    rect_px(surf, jx + 2, jy + 4, 2, 1, JARED_HAIR)
    rect_px(surf, jx + 6, jy + 4, 2, 1, JARED_HAIR)
    eye_c = GUARD_ACC if p3 else OUTLINE
    px(surf, jx + 3, jy + 5, eye_c)
    px(surf, jx + 7, jy + 5, eye_c)
    if p3:
        px(surf, jx + 4, jy + 5, WHITE)
        px(surf, jx + 8, jy + 5, WHITE)
        # Shouting enraged mouth in P3
        rect_px(surf, jx + 4, jy + 7, 3, 1, WHITE)
    else:
        rect_px(surf, jx + 4, jy + 7, 3, 1, JARED_SKIN_SH)

    # Translucent cyan/amber glass canopy specular reflection bars on sides
    rect_px(surf, 15, hy + 3, 2, 9, (96, 224, 255, 130))
    rect_px(surf, 31, hy + 3, 2, 9, (96, 224, 255, 130))
    rect_px(surf, 16, hy + 2, 16, 1, (180, 244, 255, 150))
    # Armored chin guard in front of cockpit
    rect_px(surf, 14, hy + 14, 20, 3, armor_lt)
    rect_px(surf, 18, hy + 15, 12, 1, trim)

    # Heavy Right Arm Cannon
    cx = 35 + cannon_dx
    rect_px(surf, cx, ty + 4, 10, 7, JAR_GUN)
    rect_px(surf, cx + 1, ty + 5, 8, 2, trim)
    rect_px(surf, cx + 5, ty + 7, 5, 3, energy)
    if charge:
        rect_px(surf, min(45, cx + 9), ty + 5, 2, 4, WHITE)
    if fire_flash:
        rect_px(surf, min(44, cx + 9), ty + 4, 3, 6, energy)
        rect_px(surf, min(44, cx + 9), ty + 5, 2, 4, WHITE)

    # Overdrive P3 crackling energy vents & violet-gold arcs
    if p3:
        sp = col % 2
        rect_px(surf, 6, ty - 9 + sp, 2, 2, GUARD_ACC)
        rect_px(surf, 39, ty - 9 + (1 - sp), 2, 2, BRUTE_ACC)
        rect_px(surf, 13, hy - 2 + sp, 2, 2, WHITE)
        rect_px(surf, 33, hy - 2 + (1 - sp), 2, 2, GUARD_ACC)
        px(surf, 10, ty + 9, BRUTE_ACC)
        px(surf, 37, ty + 12, GUARD_ACC)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 5C. Jaredian General Intro Cutscene Portrait (64x64, 4x2 -> 256x128)
#     Row 0: talk_idle (animated mouth opening/closing + expressive eyebrows)
#     Row 1: talk_gesture (animated talking mouth + dramatic pointing arm!)
# ---------------------------------------------------------------------------
def draw_jared_cutscene_64(row: int, col: int) -> pygame.Surface:
    surf = new_surface(64, 64)
    gesturing = (row == 1)
    mouth_open = (col in (1, 3))
    mouth_wide = (col == 2 and gesturing)
    brow_raise = -1 if col in (1, 2) else 0

    # Broad shoulders & dark grey zip-up jacket (y=36..62)
    rect_px(surf, 10, 38, 44, 24, JARED_JACKET)
    rect_px(surf, 12, 36, 40, 4, JARED_JACKET_LT)
    rect_px(surf, 10, 54, 44, 8, JARED_JACKET_DK)
    # Jacket lapel folds
    rect_px(surf, 18, 38, 4, 24, JARED_JACKET_DK)
    rect_px(surf, 42, 38, 4, 24, JARED_JACKET_DK)

    # White collared shirt center V
    rect_px(surf, 22, 36, 20, 26, JARED_SHIRT)
    rect_px(surf, 22, 56, 20, 6, JARED_SHIRT_SH)
    # Crisp shirt collar flaps
    rect_px(surf, 19, 34, 8, 5, JARED_SHIRT)
    rect_px(surf, 37, 34, 8, 5, JARED_SHIRT)
    rect_px(surf, 22, 38, 5, 2, JARED_SHIRT_SH)
    rect_px(surf, 37, 38, 5, 2, JARED_SHIRT_SH)

    # Iconic BLUE LANYARD + WHITE ID BADGE on chest!
    for i in range(12):
        px(surf, 24 + i // 2, 37 + i, JARED_LANYARD)
        px(surf, 25 + i // 2, 37 + i, JARED_LANYARD_LT)
        px(surf, 39 - i // 2, 37 + i, JARED_LANYARD)
        px(surf, 38 - i // 2, 37 + i, JARED_LANYARD_LT)
    rect_px(surf, 28, 49, 8, 10, JARED_SHIRT_SH)
    rect_px(surf, 29, 50, 6, 8, WHITE)
    rect_px(surf, 30, 48, 4, 2, STEEL_MD)
    rect_px(surf, 30, 52, 4, 2, JARED_LANYARD)
    rect_px(surf, 30, 55, 4, 1, STEEL_DK)

    # Neck
    rect_px(surf, 26, 32, 12, 6, JARED_SKIN_SH)
    rect_px(surf, 27, 32, 10, 4, JARED_SKIN)

    # Expressive Head & Face (x=18..46, y=8..35)
    rect_px(surf, 20, 12, 24, 22, JARED_SKIN)
    rect_px(surf, 22, 32, 20, 3, JARED_SKIN_SH)  # jaw shadow
    rect_px(surf, 18, 18, 3, 7, JARED_SKIN_SH)   # left ear
    rect_px(surf, 43, 18, 3, 7, JARED_SKIN_SH)   # right ear
    rect_px(surf, 23, 15, 7, 5, JARED_SKIN_HI)   # forehead highlight
    rect_px(surf, 22, 24, 5, 4, JARED_SKIN_HI)   # cheek highlight

    # Short black side-parted hair
    rect_px(surf, 19, 7, 26, 7, JARED_HAIR)
    rect_px(surf, 21, 5, 22, 4, JARED_HAIR)
    rect_px(surf, 18, 11, 4, 8, JARED_HAIR)      # left side hair
    rect_px(surf, 42, 11, 4, 8, JARED_HAIR)      # right side hair
    rect_px(surf, 24, 7, 10, 2, JARED_HAIR_HI)   # sheen highlight
    rect_px(surf, 37, 8, 4, 2, JARED_HAIR_HI)

    # Expressive eyebrows
    rect_px(surf, 23, 17 + brow_raise, 7, 2, JARED_HAIR)
    rect_px(surf, 34, 17 + brow_raise, 7, 2, JARED_HAIR)
    # Eyes (sharp gaze)
    rect_px(surf, 24, 20, 5, 3, WHITE)
    rect_px(surf, 35, 20, 5, 3, WHITE)
    rect_px(surf, 26, 20, 3, 3, OUTLINE)
    rect_px(surf, 36, 20, 3, 3, OUTLINE)
    px(surf, 26, 20, WHITE)
    px(surf, 36, 20, WHITE)

    # Nose
    rect_px(surf, 30, 22, 4, 4, JARED_SKIN_SH)
    rect_px(surf, 31, 22, 2, 3, JARED_SKIN_HI)

    # Animated Talking Mouth
    if mouth_wide:
        rect_px(surf, 27, 28, 10, 5, (112, 26, 36, 255))
        rect_px(surf, 28, 28, 8, 1, WHITE)
        rect_px(surf, 29, 31, 6, 2, (186, 62, 72, 255))
    elif mouth_open:
        rect_px(surf, 28, 28, 8, 4, (112, 26, 36, 255))
        rect_px(surf, 29, 28, 6, 1, WHITE)
    else:
        rect_px(surf, 28, 29, 8, 2, JARED_SKIN_SH)
        rect_px(surf, 29, 29, 6, 1, (92, 46, 36, 255))

    # Dramatic Raising/Pointing Arm on Row 1 (talk_gesture)
    if gesturing:
        arm_dy = [2, 0, -2, -1][col]
        rect_px(surf, 43, 38 + arm_dy, 11, 9, JARED_JACKET)
        rect_px(surf, 44, 38 + arm_dy, 9, 2, JARED_JACKET_LT)
        rect_px(surf, 52, 36 + arm_dy, 7, 7, JARED_SKIN)
        rect_px(surf, 53, 36 + arm_dy, 4, 2, JARED_SKIN_HI)
        # Extended pointing index finger
        rect_px(surf, 57, 36 + arm_dy, 5, 2, JARED_SKIN)
        px(surf, 61, 36 + arm_dy, JARED_SKIN_HI)

    return add_outline(surf)


# ---------------------------------------------------------------------------
# 5D. Jared's Mask Loot Drop & Lobby Trophy (24x24, 4x1 -> 96x24)
#     Sleek glossy black mask with dark-silver eye slits & crimson/gold glint!
# ---------------------------------------------------------------------------
def draw_jareds_mask_24(col: int) -> pygame.Surface:
    surf = new_surface(24, 24)
    bob = [0, -1, 0, 1][col]

    # Subtle pulsing crimson/gold halo behind mask
    for ang_i in range(8):
        ang = ang_i * (math.pi / 4.0) + col * 0.4
        ax = int(round(12 + math.cos(ang) * 9.0))
        ay = int(round(12 + bob + math.sin(ang) * 8.0))
        px(surf, ax, ay, GUARD_ACC if (ang_i + col) % 2 == 0 else TROOPER_ACC)

    # Glossy obsidian-black contoured mask shell
    my = 5 + bob
    rect_px(surf, 6, my + 1, 12, 11, (22, 24, 34, 255))
    rect_px(surf, 7, my, 10, 13, (28, 30, 42, 255))
    rect_px(surf, 8, my + 12, 8, 2, (20, 22, 30, 255))
    # Specular glossy sheen across left forehead & cheek
    rect_px(surf, 8, my + 1, 4, 2, (74, 80, 104, 255))
    px(surf, 8, my + 2, SILVER)
    rect_px(surf, 14, my + 2, 2, 1, (58, 64, 84, 255))
    # Gold/crimson temple trim lines
    px(surf, 7, my + 3, GUARD_ACC)
    px(surf, 16, my + 3, GUARD_ACC)
    rect_px(surf, 11, my + 1, 2, 3, TROOPER_ACC)

    # Dark-silver menacing eye slits with animated glint!
    rect_px(surf, 8, my + 5, 3, 2, SILVER)
    rect_px(surf, 13, my + 5, 3, 2, SILVER)
    if col in (1, 2):
        px(surf, 9 + (col - 1), my + 5, WHITE)
        px(surf, 14 + (col - 1), my + 5, WHITE)
    elif col == 3:
        px(surf, 9, my + 6, TROOPER_ACC)
        px(surf, 14, my + 6, TROOPER_ACC)

    # Subtle sculpted nose & chin vent
    rect_px(surf, 11, my + 7, 2, 3, (46, 50, 66, 255))
    rect_px(surf, 10, my + 11, 4, 1, (62, 68, 88, 255))

    return add_outline(surf, OUTLINE, min_alpha=180)


# ---------------------------------------------------------------------------
# 6. Held Weapon Sprites Sheet (24x12 cells, 2 cols x 9 rows -> 48x108)
#    Rows: 0=pistol, 1=ak47, 2=vandal, 3=karambit, 4=m16, 5=hands, 6=shotgun,
#          7=glock17 (Dale), 8=sniper (Dale)
# ---------------------------------------------------------------------------
def build_weapons_sheet() -> pygame.Surface:
    sheet = new_surface(48, 108)

    for row in range(9):
        for col in range(2):
            firing = (col == 1)
            w = new_surface(24, 12)

            if row == 0:  # Pistol
                rect_px(w, 6, 3, 10, 3, STEEL_MD)
                rect_px(w, 6, 3, 10, 1, STEEL_LT)
                rect_px(w, 7, 6, 3, 4, STEEL_DK)
                rect_px(w, 10, 6, 2, 2, OUTLINE)  # trigger guard
                px(w, 15, 3, HERO_VISOR if firing else SILVER)
                if firing:
                    rect_px(w, 17, 3, 4, 3, LAVA_YELLOW)
                    rect_px(w, 17, 4, 2, 1, WHITE)

            elif row == 1:  # AK-47 (wood stock + handguard + curved banana mag)
                rect_px(w, 1, 5, 5, 3, WOOD_MAIN)
                rect_px(w, 1, 7, 4, 1, WOOD_DARK)
                rect_px(w, 6, 4, 7, 3, STEEL_DK)
                rect_px(w, 6, 4, 7, 1, STEEL_MD)
                rect_px(w, 13, 4, 4, 3, WOOD_MAIN)
                rect_px(w, 13, 4, 4, 1, WOOD_LT)
                rect_px(w, 17, 4, 4, 2, STEEL_MD)  # barrel + gas tube
                px(w, 20, 3, STEEL_LT)  # front sight
                # Iconic curved banana magazine
                rect_px(w, 11, 7, 2, 2, WOOD_DARK)
                rect_px(w, 12, 9, 2, 2, WOOD_MAIN)
                rect_px(w, 7, 7, 2, 3, WOOD_DARK)  # grip
                if firing:
                    rect_px(w, 21, 3, 2, 4, LAVA_ORANGE)
                    px(w, 21, 4, WHITE)

            elif row == 2:  # Vandal (angular matte-black & glowing cyan heavy rifle)
                rect_px(w, 2, 4, 4, 3, (36, 40, 54, 255))
                rect_px(w, 6, 3, 11, 4, (42, 48, 66, 255))
                rect_px(w, 7, 3, 9, 1, STEEL_LT)
                rect_px(w, 8, 5, 7, 1, MJ_TRIM)  # sleek cyan Valorant accent rail
                rect_px(w, 17, 4, 4, 2, STEEL_MD)
                rect_px(w, 11, 7, 2, 3, (32, 36, 48, 255))
                px(w, 12, 8, MJ_TRIM)
                rect_px(w, 7, 7, 2, 3, STEEL_DK)
                if firing:
                    rect_px(w, 21, 3, 2, 4, MJ_TRIM)
                    px(w, 21, 4, WHITE)

            elif row == 3:  # Karambit (curved tactical claw knife with cyan edge glint)
                # Finger ring & handle
                rect_px(w, 5, 6, 3, 3, STEEL_DK)
                px(w, 6, 7, TRANSPARENT)
                rect_px(w, 8, 5, 4, 3, (34, 40, 56, 255))
                # Curved claw blade sweeping forward & down
                rect_px(w, 12, 4, 4, 2, STEEL_LT)
                rect_px(w, 15, 5, 3, 2, MJ_TRIM)
                rect_px(w, 17, 7, 2, 2, WHITE if firing else MJ_TRIM)
                px(w, 14, 3, WHITE)
                if firing:
                    rect_px(w, 18, 4, 3, 6, MJ_TRIM)
                    px(w, 19, 6, WHITE)

            elif row == 4:  # Bisaya Gun (classic M16 with carry handle & triangular front sight)
                rect_px(w, 1, 5, 5, 3, (38, 42, 52, 255))  # stock
                rect_px(w, 6, 4, 7, 3, STEEL_DK)           # receiver
                rect_px(w, 7, 2, 5, 1, STEEL_MD)           # iconic carry handle top
                px(w, 7, 3, STEEL_MD)
                px(w, 11, 3, STEEL_MD)
                rect_px(w, 13, 4, 4, 3, (46, 54, 48, 255)) # ribbed handguard
                rect_px(w, 17, 5, 4, 1, STEEL_LT)          # barrel
                rect_px(w, 18, 3, 1, 2, STEEL_MD)          # triangular front sight
                rect_px(w, 11, 7, 2, 3, STEEL_DK)          # straight magazine
                rect_px(w, 7, 7, 2, 3, STEEL_DK)           # pistol grip
                if firing:
                    rect_px(w, 21, 4, 2, 3, LAVA_YELLOW)
                    px(w, 21, 5, WHITE)

            elif row == 5:  # Hands Melee (wrapped fighter gauntlets/fists + fiery aura)
                # Back fist & front wrapped fist
                rect_px(w, 7, 4, 4, 4, SKIN_MAIN)
                rect_px(w, 6, 5, 2, 3, WHITE)  # wrist wrap
                rect_px(w, 12, 3, 5, 5, BAI_VEST if firing else SKIN_MAIN)
                rect_px(w, 11, 4, 2, 4, WHITE)  # knuckle/wrist tape
                rect_px(w, 14, 4, 3, 3, LAVA_ORANGE if firing else SKIN_HI)
                if firing:
                    rect_px(w, 17, 2, 4, 7, LAVA_ORANGE)
                    rect_px(w, 18, 3, 2, 5, LAVA_YELLOW)
                    px(w, 19, 5, WHITE)

            elif row == 6:  # Scatter Shotgun (for NPA Red-Bandana Soldiers)
                rect_px(w, 1, 5, 5, 3, WOOD_MAIN)
                rect_px(w, 6, 4, 6, 3, STEEL_DK)
                rect_px(w, 12, 4, 9, 2, STEEL_MD)  # wide long barrel
                rect_px(w, 12, 6, 5, 2, WOOD_MAIN) # pump-action wood forend
                rect_px(w, 12, 6, 5, 1, WOOD_LT)
                if firing:
                    rect_px(w, 21, 3, 2, 5, LAVA_ORANGE)
                    px(w, 21, 5, WHITE)

            elif row == 7:  # Glock 17 (compact matte-black boxy tactical handgun with metallic slide highlight)
                rect_px(w, 6, 3, 11, 3, (34, 38, 48, 255))
                rect_px(w, 6, 3, 11, 1, STEEL_LT)          # crisp boxy metallic slide highlight
                rect_px(w, 7, 6, 3, 4, (24, 26, 34, 255))  # polymer grip
                rect_px(w, 10, 6, 3, 2, OUTLINE)           # squared trigger guard
                px(w, 15, 4, DALE_TRIM if firing else SILVER)
                if firing:
                    rect_px(w, 18, 3, 4, 3, DALE_EYE)
                    rect_px(w, 18, 4, 2, 1, WHITE)

            elif row == 8:  # Sniper Rifle (long-barrel precision bolt rifle with top scope & bipod)
                rect_px(w, 1, 5, 5, 3, (30, 32, 44, 255))  # tactical precision stock
                rect_px(w, 6, 4, 8, 3, STEEL_DK)           # bolt receiver
                rect_px(w, 7, 2, 6, 2, (36, 40, 56, 255))  # top optical scope
                rect_px(w, 8, 2, 4, 1, DALE_TRIM)          # scope lens/rail glint
                rect_px(w, 14, 5, 8, 2, STEEL_MD)          # long precision barrel
                rect_px(w, 14, 5, 8, 1, STEEL_LT)
                rect_px(w, 17, 7, 1, 3, STEEL_DK)          # folded/front bipod leg
                rect_px(w, 19, 7, 1, 3, STEEL_DK)
                rect_px(w, 9, 7, 2, 2, (24, 26, 34, 255))  # mag
                if firing:
                    rect_px(w, 21, 3, 3, 5, DALE_TRIM)
                    rect_px(w, 21, 4, 2, 3, WHITE)

            sheet.blit(add_outline(w), (col * 24, row * 12))

    return sheet


# ---------------------------------------------------------------------------
# 7. Ability Summon Sprite Sheets
# ---------------------------------------------------------------------------
def draw_npa_soldier_24(row: int, col: int) -> pygame.Surface:
    """24x24 Allied Red-Bandana Soldier (Row 0: idle, Row 1: walk, Row 2: shoot)."""
    surf = new_surface(24, 24)
    dy = 0
    lx, ly, rx, ry = 8, 21, 13, 21
    lean = 0
    if row == 0 and col == 1:
        dy = 1
    elif row == 1:
        if col == 0:
            lx, rx, ry = 6, 15, 20
        elif col == 1:
            dy, lx, rx = -1, 9, 12
        elif col == 2:
            lx, rx, ly = 15, 6, 20
        else:
            dy, lx, rx = -1, 9, 12
    elif row == 2:
        lean = 1 if col in (1, 2) else 0

    # Combat boots & olive pants
    rect_px(surf, lx, ly - 3, 3, 4, NPA_OLIVE_DK)
    rect_px(surf, lx, ly, 4, 2, (34, 34, 38, 255))
    rect_px(surf, rx, ry - 3, 3, 4, NPA_OLIVE_DK)
    rect_px(surf, rx, ry, 4, 2, (34, 34, 38, 255))

    # Olive fatigues torso + tactical ammo rig
    tx = 7 + lean
    ty = 11 + dy
    rect_px(surf, tx, ty, 10, 7, NPA_OLIVE)
    rect_px(surf, tx + 1, ty, 8, 2, NPA_OLIVE_LT)
    rect_px(surf, tx, ty + 5, 10, 2, NPA_OLIVE_DK)
    rect_px(surf, tx + 2, ty + 2, 6, 3, (56, 52, 42, 255))  # chest rig pouches
    px(surf, tx + 3, ty + 3, GUARD_ACC)
    px(surf, tx + 6, ty + 3, GUARD_ACC)

    # Head + Iconic Bright RED BANDANA with flowing knot tail!
    hx = 7 + lean
    hy = 3 + dy
    rect_px(surf, hx + 1, hy + 2, 8, 7, SKIN_MAIN)
    rect_px(surf, hx + 1, hy + 7, 8, 2, SKIN_SHADE)
    # Dark hair peak
    rect_px(surf, hx + 1, hy, 8, 2, HAROLD_HAIR)
    # Bright Red Bandana across forehead + trailing tails flapping left
    rect_px(surf, hx, hy + 2, 10, 2, NPA_RED)
    rect_px(surf, hx + 2, hy + 2, 6, 1, (255, 94, 98, 255))
    flap = 1 if (col % 2 == 0) else 0
    rect_px(surf, hx - 3, hy + 2 + flap, 3, 2, NPA_RED)
    rect_px(surf, hx - 4, hy + 4 - flap, 2, 1, NPA_RED_DK)
    # Focused eyes
    px(surf, hx + 5, hy + 5, OUTLINE)
    px(surf, hx + 8, hy + 5, OUTLINE)

    return add_outline(surf)


def draw_jett_24(row: int, col: int) -> pygame.Surface:
    """24x24 Faithful Pixel-Art Jett (Valorant): white high bun, blue-white jacket, cyan wind & kunai."""
    surf = new_surface(24, 24)
    if row == 3:  # Vanish into cyan wind swirls
        cx, cy = 12, 12
        for k in range(10 - col * 2):
            ang = k * 0.75 + col * 1.1
            rad = 2.0 + col * 2.4 + (k % 3)
            sx = int(round(cx + math.cos(ang) * rad))
            sy = int(round(cy + math.sin(ang) * rad))
            px(surf, sx, sy, WHITE if k % 2 == 0 else JETT_WIND)
            px(surf, sx + 1, sy, HERO_VISOR)
        return surf

    dy = 0
    lean = 0
    lx, ly, rx, ry = 8, 21, 13, 21
    if row == 0:
        dy = -1 if col in (1, 2) else 0
    elif row == 1:  # Wind dash leaning forward
        lean = 2
        dy = -1
        lx, ly, rx, ry = 5, 20, 14, 21
    elif row == 2:  # Throw Blade Storm kunai
        lean = 1
        lx, ly, rx, ry = 7, 21, 14, 21

    # Wind ribbons behind Jett
    if row in (1, 2):
        for wy in (7, 13, 18):
            rect_px(surf, 1 + (col % 2), wy + dy, 5, 1, JETT_WIND)
            px(surf, 2, wy + dy + 1, WHITE)

    # Dark sleek pants & white-trim boots
    rect_px(surf, lx, ly - 3, 3, 4, (32, 38, 52, 255))
    rect_px(surf, lx, ly, 4, 2, JETT_BLUE_DK)
    px(surf, lx + 2, ly, JETT_WHITE)
    rect_px(surf, rx, ry - 3, 3, 4, (32, 38, 52, 255))
    rect_px(surf, rx, ry, 4, 2, JETT_BLUE_DK)
    px(surf, rx + 2, ry, JETT_WHITE)

    # Cropped Blue-and-White Tactical Jacket + High Collar
    tx = 7 + lean
    ty = 11 + dy
    rect_px(surf, tx + 1, ty, 8, 7, JETT_WHITE)
    rect_px(surf, tx + 1, ty + 4, 8, 3, (36, 44, 62, 255))  # dark waist beneath cropped jacket
    rect_px(surf, tx, ty, 3, 5, JETT_BLUE)
    rect_px(surf, tx + 7, ty, 3, 5, JETT_BLUE)
    rect_px(surf, tx + 3, ty, 4, 2, JETT_BLUE)  # high collar
    rect_px(surf, tx + 4, ty + 2, 2, 2, HERO_VISOR)

    # Head + Signature WHITE HAIR tied in a high bun/ponytail!
    hx = 7 + lean
    hy = 4 + dy
    rect_px(surf, hx + 1, hy + 2, 8, 6, SKIN_JETT)
    # White hair crown & bangs
    rect_px(surf, hx, hy + 1, 10, 2, JETT_WHITE)
    rect_px(surf, hx + 1, hy, 8, 2, JETT_WHITE)
    rect_px(surf, hx, hy + 2, 2, 4, JETT_WHITE_SH)
    px(surf, hx + 8, hy + 3, JETT_WHITE)
    # Signature High White Bun + Ponytail Ribbon on top-back
    rect_px(surf, hx - 1, hy - 3, 4, 3, JETT_WHITE)
    rect_px(surf, hx - 2, hy - 1, 2, 3, JETT_WHITE_SH)
    rect_px(surf, hx, hy - 1, 2, 1, JETT_BLUE)  # hair tie
    # Sharp focused eyes
    px(surf, hx + 5, hy + 4, (34, 66, 112, 255))
    px(surf, hx + 8, hy + 4, (34, 66, 112, 255))
    px(surf, hx + 8, hy + 3, HERO_VISOR)

    # Floating Cyan Blade Storm Kunai Knives
    if row == 2 or col % 2 == 1:
        kx = min(20, hx + 10)
        rect_px(surf, kx, hy + 3, 3, 1, HERO_VISOR)
        px(surf, kx + 2, hy + 3, WHITE)
        rect_px(surf, kx - 1, ty + 2, 4, 1, HERO_VISOR)
        px(surf, kx + 2, ty + 2, WHITE)

    return add_outline(surf)


def draw_kanlaon_48(row: int, col: int) -> pygame.Surface:
    """48x48 Mt. Kanlaon Volcano (Row 0: erupt_idle, Row 1: spew_lava)."""
    surf = new_surface(48, 48)
    erupting = (row == 1)

    # Billowing ash smoke clouds above crater
    smoke_shift = col * 2
    for cx, cy, r in ((22 - smoke_shift // 2, 10 - (col % 2), 5.5),
                      (27 + smoke_shift // 2, 8 + (col % 2), 4.8),
                      (24, 13, 4.5)):
        circle_px(surf, cx, cy, r, ASH_GRAY)

    # Craggy Dark Volcanic Cone (trapezoid base y=18..45)
    for y in range(18, 46):
        t = (y - 18) / 27.0
        half_w = int(6 + t * 16)
        x0 = 24 - half_w
        x1 = 24 + half_w
        for x in range(x0, x1 + 1):
            if x < x0 + 3:
                col_r = ROCK_LT
            elif x > x1 - 4:
                col_r = ROCK_DARK
            else:
                col_r = ROCK_MAIN if ((x + y) % 5 != 0) else ROCK_DARK
            px(surf, x, y, col_r)

    # Glowing Magma Fissures running down Mt. Kanlaon's slopes
    fissure_glow = LAVA_YELLOW if (erupting or col % 2 == 0) else LAVA_ORANGE
    for i in range(16):
        fy = 20 + i
        px(surf, 21 - i // 3, fy, LAVA_RED)
        px(surf, 22 - i // 3, fy, fissure_glow if i % 2 == 0 else LAVA_ORANGE)
        px(surf, 27 + i // 4, fy + 2, LAVA_RED)
        if i < 12:
            px(surf, 26 + i // 4, fy + 2, fissure_glow)

    # Glowing Caldera Crater Rim (y=17..20)
    rect_px(surf, 18, 17, 12, 3, LAVA_RED)
    rect_px(surf, 19, 17, 10, 2, LAVA_ORANGE)
    rect_px(surf, 21, 17, 6, 2, LAVA_YELLOW)

    # Erupting Lava Plume & Flying Embers
    plume_h = (12 + (col % 2) * 3) if erupting else (5 + (col % 2) * 2)
    for py_off in range(plume_h):
        yy = 17 - py_off
        w_p = max(2, int(6 - py_off * 0.35))
        c_p = LAVA_WHITE if py_off < 3 else (LAVA_YELLOW if py_off < 7 else LAVA_ORANGE)
        rect_px(surf, 24 - w_p // 2, yy, w_p, 1, c_p)

    # Flying glowing magma droplets / sparks
    sparks = [(-7, -8), (7, -9), (-10, -4), (9, -5), (-4, -13), (5, -12)]
    for idx, (ox, oy) in enumerate(sparks):
        if erupting or idx < 3:
            sx = 24 + ox + ((col + idx) % 3 - 1)
            sy = 16 + oy - (col % 2) * 2
            rect_px(surf, sx, sy, 2, 2, LAVA_YELLOW if idx % 2 == 0 else LAVA_ORANGE)

    return add_outline(surf, OUTLINE, min_alpha=180)


# ---------------------------------------------------------------------------
# 8. Upgraded 24x24 Dungeon Tileset (8x4 grid -> 192x96)
# ---------------------------------------------------------------------------
def build_dungeon_tileset_24() -> pygame.Surface:
    sheet = new_surface(192, 96)

    def place(col: int, row: int, tile: pygame.Surface) -> None:
        sheet.blit(tile, (col * 24, row * 24))

    # Row 0: 4 Floor Variants + 1 Boss Floor + 3 3/4 Walls
    for variant in range(5):
        t = new_surface(24, 24)
        t.fill(FLOOR_BASE)
        rect_px(t, 0, 0, 24, 1, FLOOR_ACCENT)
        rect_px(t, 0, 0, 1, 24, FLOOR_ACCENT)
        rect_px(t, 0, 23, 24, 1, FLOOR_DARK)
        rect_px(t, 23, 0, 1, 24, FLOOR_DARK)

        rng = random.Random(200 + variant * 37)
        for _ in range(18):
            px(t, rng.randint(2, 21), rng.randint(2, 21), FLOOR_ACCENT if rng.random() < 0.5 else FLOOR_DARK)

        if variant == 0:
            for bx, by in ((3, 3), (20, 3), (3, 20), (20, 20)):
                rect_px(t, bx, by, 2, 2, FLOOR_DARK)
                px(t, bx, by, FLOOR_HI)
        elif variant == 1:
            for i in range(8):
                px(t, 6 + i, 7 + i, FLOOR_DARK)
                px(t, 7 + i, 7 + i, FLOOR_ACCENT)
        elif variant == 2:
            rect_px(t, 5, 5, 14, 14, FLOOR_DARK)
            for gy in (7, 10, 13, 16):
                rect_px(t, 7, gy, 10, 1, FLOOR_ACCENT)
        elif variant == 3:
            rect_px(t, 12, 1, 1, 22, FLOOR_DARK)
            rect_px(t, 13, 2, 1, 20, FLOOR_ACCENT)
            rect_px(t, 5, 5, 2, 2, FLOOR_HI)
        elif variant == 4:
            rect_px(t, 2, 2, 20, 20, FLOOR_DARK)
            rect_px(t, 4, 4, 16, 16, FLOOR_BASE)
            rect_px(t, 6, 6, 12, 12, (42, 40, 62, 255))
            for bx, by in ((4, 4), (19, 4), (4, 19), (19, 19)):
                px(t, bx, by, BRUTE_ACC)
        place(variant, 0, t)

    for w_idx in range(3):
        w = new_surface(24, 24)
        rect_px(w, 0, 0, 24, 15, WALL_TOP)
        rect_px(w, 0, 0, 24, 2, WALL_TOP_HI)
        rect_px(w, 0, 14, 24, 1, OUTLINE)
        rect_px(w, 0, 15, 24, 8, WALL_FRONT)
        rect_px(w, 0, 23, 24, 1, OUTLINE)
        rect_px(w, 0, 2, 1, 12, WALL_FRONT)
        rect_px(w, 23, 2, 1, 12, WALL_FRONT_DK)
        rect_px(w, 11, 15, 1, 8, WALL_FRONT_DK)
        if w_idx == 1:
            rect_px(w, 4, 18, 5, 2, WALL_TOP_HI)
            rect_px(w, 15, 18, 5, 2, WALL_TOP_HI)
            rect_px(w, 5, 5, 14, 4, WALL_FRONT)
        elif w_idx == 2:
            rect_px(w, 3, 3, 18, 9, WALL_FRONT)
            rect_px(w, 5, 5, 14, 5, WALL_TOP)
        place(5 + w_idx, 0, w)

    # Row 1: Cover Props + UI Icons
    crate = new_surface(24, 24)
    rect_px(crate, 1, 1, 22, 22, OUTLINE)
    rect_px(crate, 2, 2, 20, 12, WALL_TOP)
    rect_px(crate, 2, 2, 20, 2, WALL_TOP_HI)
    for i in range(10):
        px(crate, 4 + i, 4 + i // 2, WALL_FRONT)
        px(crate, 19 - i, 4 + i // 2, WALL_FRONT)
    rect_px(crate, 2, 14, 20, 1, OUTLINE)
    rect_px(crate, 2, 15, 20, 7, WALL_FRONT)
    rect_px(crate, 4, 17, 16, 3, WALL_FRONT_DK)
    rect_px(crate, 4, 17, 2, 2, GUARD_ACC)
    rect_px(crate, 18, 17, 2, 2, GUARD_ACC)
    place(0, 1, crate)

    pillar = new_surface(24, 24)
    rect_px(pillar, 1, 0, 22, 24, OUTLINE)
    rect_px(pillar, 2, 1, 20, 13, WALL_TOP)
    rect_px(pillar, 4, 3, 16, 9, WALL_TOP_HI)
    rect_px(pillar, 6, 4, 12, 7, WALL_FRONT)
    rect_px(pillar, 9, 6, 6, 4, HERO_VISOR)
    rect_px(pillar, 2, 14, 20, 9, WALL_FRONT)
    rect_px(pillar, 5, 16, 14, 5, WALL_FRONT_DK)
    place(1, 1, pillar)

    bar = new_surface(24, 24)
    rect_px(bar, 1, 4, 22, 18, OUTLINE)
    rect_px(bar, 2, 5, 20, 8, WALL_TOP)
    rect_px(bar, 2, 5, 20, 2, WALL_TOP_HI)
    rect_px(bar, 2, 13, 20, 8, WALL_FRONT)
    for sx in (4, 10, 16):
        rect_px(bar, sx, 15, 3, 4, GUARD_ACC)
    place(2, 1, bar)

    crate2 = crate.copy()
    rect_px(crate2, 9, 7, 3, 2, FLOOR_DARK)
    px(crate2, 12, 9, WALL_TOP_HI)
    place(3, 1, crate2)

    # Heart Full & Empty (24x24 crisp pixel art)
    heart_mask = [
        "....OOOO......OOOO......",
        "..OORRRROO..OORRRROO....",
        ".ORWWWRRRROORRRRRRRRO...",
        ".ORWWWRRRRRRRRRRRRRRO...",
        ".ORWWRRRRRRRRRRRRRRRO...",
        ".ORRRRRRRRRRRRRRRRRRO...",
        "..ORRRRRRRRRRRRRRRRO....",
        "...ORRRRRRRRRRRRRRO.....",
        "....ORRRRRRRRRRRRO......",
        ".....ORRRRRRRRRRO.......",
        "......ORRRRRRRRO........",
        ".......ORRRRRRO.........",
        "........ORRRRO..........",
        ".........ORRO...........",
        "..........OO............",
    ]
    h_full = new_surface(24, 24)
    h_empty = new_surface(24, 24)
    for y, rstr in enumerate(heart_mask):
        for x, ch in enumerate(rstr):
            if ch == "O":
                px(h_full, x + 1, y + 4, OUTLINE)
                px(h_empty, x + 1, y + 4, OUTLINE)
            elif ch == "R":
                px(h_full, x + 1, y + 4, TROOPER_ACC)
                px(h_empty, x + 1, y + 4, FLOOR_ACCENT)
            elif ch == "W":
                px(h_full, x + 1, y + 4, WHITE)
                px(h_empty, x + 1, y + 4, FLOOR_HI)
    place(4, 1, h_full)
    place(5, 1, h_empty)

    # Lock Icon (24x24)
    lock = new_surface(24, 24)
    rect_px(lock, 7, 3, 10, 3, SILVER)
    rect_px(lock, 7, 6, 3, 4, SILVER)
    rect_px(lock, 14, 6, 3, 4, SILVER)
    rect_px(lock, 4, 10, 16, 11, JAR_MAIN)
    rect_px(lock, 6, 12, 12, 7, JAR_LIGHT)
    rect_px(lock, 11, 13, 2, 5, OUTLINE)
    place(6, 1, add_outline(lock))

    # Clear Checkmark Badge (24x24)
    chk = new_surface(24, 24)
    rect_px(chk, 3, 3, 18, 18, HERO_DARK)
    rect_px(chk, 5, 5, 14, 14, HERO_VISOR)
    for cx, cy in ((7, 12), (8, 13), (9, 14), (10, 15), (11, 14), (12, 13), (13, 12), (14, 11), (15, 10), (16, 9)):
        rect_px(chk, cx, cy, 2, 2, WHITE)
    place(7, 1, add_outline(chk))

    # Row 2: Floor Spikes (4 states)
    spike_pts = [(4, 4), (15, 4), (4, 15), (15, 15)]
    for state in range(4):
        sp = new_surface(24, 24)
        sp.fill(FLOOR_BASE)
        rect_px(sp, 1, 1, 22, 22, FLOOR_DARK)
        rect_px(sp, 3, 3, 18, 18, FLOOR_ACCENT)
        if state == 0:
            for sx, sy in spike_pts:
                rect_px(sp, sx, sy, 5, 5, OUTLINE)
                rect_px(sp, sx + 1, sy + 1, 3, 3, FLOOR_DARK)
        elif state == 1:
            rect_px(sp, 1, 1, 22, 2, GUARD_ACC)
            rect_px(sp, 1, 21, 22, 2, GUARD_ACC)
            rect_px(sp, 1, 1, 2, 22, GUARD_ACC)
            rect_px(sp, 21, 1, 2, 22, GUARD_ACC)
            for sx, sy in spike_pts:
                rect_px(sp, sx, sy, 5, 5, OUTLINE)
                rect_px(sp, sx + 1, sy + 1, 3, 3, GUARD_ACC)
                px(sp, sx + 2, sy + 1, WHITE)
        else:
            rect_px(sp, 1, 1, 22, 2, TROOPER_ACC)
            rect_px(sp, 1, 21, 22, 2, TROOPER_ACC)
            for sx, sy in spike_pts:
                rect_px(sp, sx, sy + 1, 5, 4, OUTLINE)
                rect_px(sp, sx + 1, sy + 1, 3, 3, SILVER)
                rect_px(sp, sx + 2, sy - 1, 1, 3, WHITE if state == 2 else SILVER)
                px(sp, sx + 2, max(0, sy - 2), TROOPER_ACC)
        place(state, 2, sp)

    # Row 3: Exit Portal (Dormant + 4 Active Swirling Frames)
    dorm = new_surface(24, 24)
    dorm.fill(FLOOR_BASE)
    for y in range(24):
        for x in range(24):
            d = math.hypot(x - 11.5, y - 11.5)
            if 8.2 <= d <= 11.0:
                px(dorm, x, y, WALL_TOP)
            elif 6.2 <= d < 8.2:
                px(dorm, x, y, OUTLINE)
            elif d < 6.2:
                px(dorm, x, y, FLOOR_DARK)
    place(0, 3, dorm)

    for f in range(4):
        port = new_surface(24, 24)
        port.fill(FLOOR_BASE)
        a0 = f * (math.pi / 2.0)
        for y in range(24):
            for x in range(24):
                dx, dy = x - 11.5, y - 11.5
                d = math.hypot(dx, dy)
                ang = math.atan2(dy, dx) + a0
                if 8.5 <= d <= 11.0:
                    px(port, x, y, GUARD_ACC if math.sin(ang * 4.0) > 0.35 else WALL_TOP_HI)
                elif 3.0 <= d < 8.5:
                    sw = math.sin(ang * 2.0 + d * 0.8)
                    px(port, x, y, HERO_VISOR if sw > 0.25 else (HERO_MAIN if sw > -0.35 else HERO_DARK))
                elif d < 3.0:
                    px(port, x, y, WHITE if (f % 2 == 0 or d < 1.8) else HERO_VISOR)
        place(1 + f, 3, port)

    return sheet


# ---------------------------------------------------------------------------
# 9. Upgraded Lobby Tileset (lobby_tileset.png: 240x144 = 10x6 cells of 24x24)
#    Row 0: Sanctuary Floor x4, Walls x2, Rug Center, Rug Top, Rug Bottom, Rug Left
#    Row 1: Rug Right, Rug Outer Corners (TL/TR/BL/BR), Rug Inner Corners (ITL/ITR/IBL/IBR), Trophy Pedestal
#    Row 2: Pedestals (Harold/MJ/Bai/Dale), Braziers x4, Holo-Console frames 0..1
#    Row 3: Weapon Rack, Supply Locker, Bookshelf, Tech-Plant, Banners (Crimson/Cyan/Gold), Empty, Holo-Console frames 2..3
#    Rows 4-5 (y=96..143): 4 Frames of Large Ornate 48x48 Lobby Sector Portal
# ---------------------------------------------------------------------------
def build_lobby_tileset() -> pygame.Surface:
    sheet = new_surface(240, 144)

    def place24(col: int, row: int, tile: pygame.Surface) -> None:
        sheet.blit(tile, (col * 24, row * 24))

    # Row 0 Cols 0..3: Sanctuary floor tiles
    for v in range(4):
        t = new_surface(24, 24)
        t.fill(LOBBY_FLOOR)
        rect_px(t, 0, 0, 24, 1, LOBBY_FLOOR_LT)
        rect_px(t, 0, 0, 1, 24, LOBBY_FLOOR_LT)
        rect_px(t, 0, 23, 24, 1, LOBBY_FLOOR_DK)
        rect_px(t, 23, 0, 1, 24, LOBBY_FLOOR_DK)
        rng = random.Random(500 + v * 19)
        for _ in range(16):
            px(t, rng.randint(2, 21), rng.randint(2, 21), LOBBY_FLOOR_LT if rng.random() < 0.45 else LOBBY_FLOOR_DK)
        if v == 1:
            rect_px(t, 11, 2, 1, 20, LOBBY_FLOOR_DK)
        elif v == 2:
            rect_px(t, 4, 4, 16, 16, LOBBY_FLOOR_DK)
            rect_px(t, 5, 5, 14, 14, LOBBY_FLOOR)
        place24(v, 0, t)

    # Row 0 Cols 4..5: Sanctuary Walls
    for w_i in range(2):
        w = new_surface(24, 24)
        rect_px(w, 0, 0, 24, 14, (84, 92, 124, 255))
        rect_px(w, 0, 0, 24, 2, (118, 128, 168, 255))
        rect_px(w, 0, 13, 24, 1, OUTLINE)
        rect_px(w, 0, 14, 24, 9, (56, 62, 88, 255))
        rect_px(w, 0, 23, 24, 1, OUTLINE)
        rect_px(w, 12, 14, 1, 9, WALL_FRONT_DK)
        if w_i == 1:
            rect_px(w, 4, 17, 16, 2, RUG_GOLD)
        place24(4 + w_i, 0, w)

    # Helper to build rich crimson velvet carpet base + gold trim ONLY on specified outer sides
    def make_rug_tile(top=False, bottom=False, left=False, right=False, inner_corner: str = "") -> pygame.Surface:
        r = new_surface(24, 24)
        r.fill(RUG_MAIN)
        # Subtle royal velvet diamond weave in center
        for i in range(4, 20, 8):
            px(r, i + 2, i + 2, RUG_DARK)
            px(r, 21 - i, i + 2, RUG_DARK)
        if not (top or bottom or left or right):
            rect_px(r, 10, 10, 4, 4, RUG_DARK)
            rect_px(r, 11, 11, 2, 2, RUG_GOLD)

        if top:
            rect_px(r, 0, 0, 24, 2, RUG_GOLD)
            rect_px(r, 0, 2, 24, 1, RUG_DARK)
        if bottom:
            rect_px(r, 0, 22, 24, 2, RUG_GOLD)
            rect_px(r, 0, 21, 24, 1, RUG_DARK)
        if left:
            rect_px(r, 0, 0, 2, 24, RUG_GOLD)
            rect_px(r, 2, 0, 1, 24, RUG_DARK)
        if right:
            rect_px(r, 22, 0, 2, 24, RUG_GOLD)
            rect_px(r, 21, 0, 1, 24, RUG_DARK)

        # Clean gold square studs on outer corners
        if top and left:
            rect_px(r, 0, 0, 4, 4, RUG_GOLD)
            px(r, 1, 1, WHITE)
        if top and right:
            rect_px(r, 20, 0, 4, 4, RUG_GOLD)
            px(r, 22, 1, WHITE)
        if bottom and left:
            rect_px(r, 0, 20, 4, 4, RUG_GOLD)
            px(r, 1, 22, WHITE)
        if bottom and right:
            rect_px(r, 20, 20, 4, 4, RUG_GOLD)
            px(r, 22, 22, WHITE)

        # Inner L-junction gold corner cap
        if inner_corner == "tl":
            rect_px(r, 0, 0, 3, 3, RUG_GOLD)
            px(r, 2, 2, RUG_DARK)
        elif inner_corner == "tr":
            rect_px(r, 21, 0, 3, 3, RUG_GOLD)
            px(r, 21, 2, RUG_DARK)
        elif inner_corner == "bl":
            rect_px(r, 0, 21, 3, 3, RUG_GOLD)
            px(r, 2, 21, RUG_DARK)
        elif inner_corner == "br":
            rect_px(r, 21, 21, 3, 3, RUG_GOLD)
            px(r, 21, 21, RUG_DARK)
        return r

    # Row 0 Cols 6..9: center, top, bottom, left
    place24(6, 0, make_rug_tile())
    place24(7, 0, make_rug_tile(top=True))
    place24(8, 0, make_rug_tile(bottom=True))
    place24(9, 0, make_rug_tile(left=True))

    # Row 1 Cols 0..8: right, outer corners TL/TR/BL/BR, inner corners ITL/ITR/IBL/IBR
    place24(0, 1, make_rug_tile(right=True))
    place24(1, 1, make_rug_tile(top=True, left=True))
    place24(2, 1, make_rug_tile(top=True, right=True))
    place24(3, 1, make_rug_tile(bottom=True, left=True))
    place24(4, 1, make_rug_tile(bottom=True, right=True))
    place24(5, 1, make_rug_tile(inner_corner="tl"))
    place24(6, 1, make_rug_tile(inner_corner="tr"))
    place24(7, 1, make_rug_tile(inner_corner="bl"))
    place24(8, 1, make_rug_tile(inner_corner="br"))

    # Row 1 Col 9: Ornate Trophy Pedestal (velvet pillow + gold stand)
    tped = new_surface(24, 24)
    rect_px(tped, 5, 16, 14, 6, WALL_FRONT_DK)
    rect_px(tped, 6, 14, 12, 6, WALL_TOP)
    rect_px(tped, 7, 15, 10, 4, WALL_FRONT)
    rect_px(tped, 6, 14, 12, 2, RUG_GOLD)
    rect_px(tped, 7, 10, 10, 4, RUG_MAIN)
    rect_px(tped, 8, 10, 8, 2, (192, 48, 72, 255))
    px(tped, 11, 12, RUG_GOLD)
    px(tped, 12, 12, RUG_GOLD)
    place24(9, 1, add_outline(tped))

    # Row 2 Cols 0..3: Character Vessel Pedestals (Harold Amber, MJ Cyan, Bai Orange, Dale Violet)
    for idx, acc in enumerate((HAROLD_EYE, MJ_EYE, BAI_EYE, DALE_EYE)):
        ped = new_surface(24, 24)
        ped.fill(LOBBY_FLOOR)
        for y in range(24):
            for x in range(24):
                d = math.hypot((x - 11.5) * 0.9, (y - 12.0) * 1.15)
                if 8.5 <= d <= 10.6:
                    px(ped, x, y, OUTLINE)
                elif 6.8 <= d < 8.5:
                    px(ped, x, y, acc if (x + y) % 2 == 0 else WALL_TOP_HI)
                elif d < 6.8:
                    px(ped, x, y, (38, 44, 64, 255))
        rect_px(ped, 10, 11, 4, 2, acc)
        place24(idx, 2, ped)

    # Row 2 Cols 4..7: Animated Sanctuary Brazier / Torch (4 frames)
    for f in range(4):
        tor = new_surface(24, 24)
        rect_px(tor, 7, 14, 10, 8, STEEL_DK)
        rect_px(tor, 6, 12, 12, 3, STEEL_MD)
        rect_px(tor, 8, 15, 8, 5, WALL_FRONT_DK)
        rect_px(tor, 7, 12, 10, 1, RUG_GOLD)
        fh = 6 + (f % 2) * 2
        fx_shift = [-1, 0, 1, 0][f]
        circle_px(tor, 12 + fx_shift * 0.5, 10, 4.2, LAVA_ORANGE)
        circle_px(tor, 12 + fx_shift, 9 - (f % 2), 2.8, LAVA_YELLOW)
        rect_px(tor, 11 + fx_shift, 8, 2, 2, LAVA_WHITE)
        px(tor, 12 - fx_shift, 12 - fh, LAVA_ORANGE)
        place24(4 + f, 2, add_outline(tor))

    # Row 2 Cols 8..9 + Row 3 Cols 8..9: Animated Glowing Holo-Table / Command Console (4 frames)
    for f in range(4):
        cons = new_surface(24, 24)
        rect_px(cons, 3, 5, 18, 16, WALL_FRONT)
        rect_px(cons, 4, 6, 16, 10, OUTLINE)
        rect_px(cons, 5, 7, 14, 8, (18, 44, 64, 255))
        # Animated scrolling holo bars
        rect_px(cons, 6, 8, 6 + (f % 3) * 2, 1, HERO_VISOR)
        rect_px(cons, 6, 10, 10 - (f % 2) * 3, 1, SCOUT_ACC)
        rect_px(cons, 6, 12, 5 + ((f + 1) % 3) * 2, 1, GUARD_ACC)
        # Blinking status LEDs
        rect_px(cons, 5, 17, 4, 2, TROOPER_ACC if f % 2 == 0 else GUARD_ACC)
        rect_px(cons, 11, 17, 4, 2, HERO_VISOR if f % 2 == 1 else SCOUT_ACC)
        px(cons, 17, 17, WHITE if f == 0 else STEEL_MD)
        if f < 2:
            place24(8 + f, 2, add_outline(cons))
        else:
            place24(6 + f, 3, add_outline(cons))

    # Row 3 Col 0: Tactical Weapon Rack
    wr = new_surface(24, 24)
    rect_px(wr, 3, 3, 18, 18, WOOD_DARK)
    rect_px(wr, 4, 4, 16, 16, (44, 48, 66, 255))
    rect_px(wr, 3, 3, 18, 2, WOOD_LT)
    rect_px(wr, 3, 19, 18, 2, WOOD_MAIN)
    # Rifle 1 on top shelf
    rect_px(wr, 5, 7, 13, 2, STEEL_LT)
    rect_px(wr, 5, 7, 4, 3, WOOD_MAIN)
    # Rifle 2 on middle shelf
    rect_px(wr, 6, 12, 12, 2, STEEL_MD)
    rect_px(wr, 10, 12, 4, 1, HERO_VISOR)
    # Blade on bottom shelf
    rect_px(wr, 7, 16, 9, 2, SILVER)
    px(wr, 16, 16, MJ_TRIM)
    place24(0, 3, add_outline(wr))

    # Row 3 Col 1: Supply Locker
    lk = new_surface(24, 24)
    rect_px(lk, 4, 2, 16, 20, STEEL_DK)
    rect_px(lk, 5, 3, 14, 18, WALL_TOP)
    rect_px(lk, 11, 3, 2, 18, OUTLINE)
    for vy in (5, 7, 9):
        rect_px(lk, 6, vy, 4, 1, WALL_FRONT_DK)
        rect_px(lk, 14, vy, 4, 1, WALL_FRONT_DK)
    px(lk, 9, 13, GUARD_ACC)
    px(lk, 14, 13, GUARD_ACC)
    place24(1, 3, add_outline(lk))

    # Row 3 Col 2: Bookshelf / Tactical Archive
    bs = new_surface(24, 24)
    rect_px(bs, 3, 2, 18, 20, WOOD_DARK)
    rect_px(bs, 4, 3, 16, 18, WOOD_MAIN)
    for sy in (4, 10, 16):
        rect_px(bs, 4, sy, 16, 4, (28, 24, 32, 255))
        colors = [TROOPER_ACC, HERO_MAIN, GUARD_ACC, SCOUT_DK, BRUTE_ACC, SILVER]
        for bx in range(5, 19, 2):
            rect_px(bs, bx, sy, 2, 4, colors[(bx + sy) % len(colors)])
    place24(2, 3, add_outline(bs))

    # Row 3 Col 3: Decorative Potted Tech-Plant
    pl = new_surface(24, 24)
    rect_px(pl, 7, 14, 10, 7, STEEL_MD)
    rect_px(pl, 6, 13, 12, 2, STEEL_LT)
    rect_px(pl, 8, 17, 8, 2, HERO_VISOR)
    # Lush vibrant tech foliage
    circle_px(pl, 12, 9, 4.5, (42, 152, 78, 255))
    circle_px(pl, 9, 10, 3.0, (58, 196, 98, 255))
    circle_px(pl, 15, 10, 3.0, (58, 196, 98, 255))
    px(pl, 11, 7, SCOUT_ACC)
    px(pl, 13, 8, SCOUT_ACC)
    px(pl, 9, 9, WHITE)
    place24(3, 3, add_outline(pl))

    # Row 3 Cols 4..6: Hanging Faction Wall Banners (Crimson, Cyan, Gold)
    for b_idx, (b_main, b_hi, b_dk) in enumerate((
        (RUG_MAIN, TROOPER_ACC, RUG_DARK),
        (HERO_MAIN, HERO_VISOR, HERO_DARK),
        ((186, 136, 42, 255), RUG_GOLD, (120, 82, 22, 255)),
    )):
        bn = new_surface(24, 24)
        rect_px(bn, 4, 2, 16, 2, RUG_GOLD)  # brass hanger rod
        rect_px(bn, 6, 4, 12, 14, b_main)
        rect_px(bn, 7, 4, 3, 13, b_hi)
        rect_px(bn, 15, 4, 3, 13, b_dk)
        # Swallowtail bottom cutout
        rect_px(bn, 6, 18, 4, 3, b_main)
        rect_px(bn, 14, 18, 4, 3, b_dk)
        rect_px(bn, 10, 18, 4, 1, b_main)
        # Center gold emblem
        rect_px(bn, 10, 8, 4, 4, RUG_GOLD)
        rect_px(bn, 11, 9, 2, 2, WHITE)
        place24(4 + b_idx, 3, add_outline(bn))

    # Rows 4-5 (y=96..143): 4 Frames of Large Ornate 48x48 Lobby Sector Portal
    for f in range(4):
        port = new_surface(48, 48)
        a0 = f * (math.pi / 2.0)

        for y in range(10, 44):
            for x in range(8, 40):
                dx = (x - 23.5) / 14.0
                dy = (y - 27.0) / 16.0
                d = math.hypot(dx, dy)
                if d <= 1.0:
                    ang = math.atan2(dy, dx) + a0
                    sw = math.sin(ang * 3.0 + d * 5.0)
                    if d < 0.25:
                        px(port, x, y, WHITE if f % 2 == 0 else HERO_VISOR)
                    elif sw > 0.3:
                        px(port, x, y, HERO_VISOR)
                    elif sw > -0.2:
                        px(port, x, y, HERO_MAIN)
                    else:
                        px(port, x, y, BRUTE_DK if d > 0.65 else HERO_DARK)

        rect_px(port, 4, 14, 6, 31, WALL_FRONT)
        rect_px(port, 5, 14, 4, 30, WALL_TOP)
        rect_px(port, 38, 14, 6, 31, WALL_FRONT)
        rect_px(port, 39, 14, 4, 30, WALL_TOP)
        for y in range(4, 18):
            for x in range(4, 44):
                d = math.hypot((x - 23.5) / 18.0, (y - 18.0) / 13.0)
                if 0.78 <= d <= 1.08 and y <= 17:
                    px(port, x, y, WALL_TOP_HI if y < 10 else WALL_TOP)
        rect_px(port, 21, 5, 6, 5, RUG_GOLD)
        rect_px(port, 22, 6, 4, 3, HERO_VISOR if f % 2 == 0 else WHITE)
        for ry in (20, 28, 36):
            rect_px(port, 6, ry, 2, 3, HERO_VISOR if (ry // 8 + f) % 2 == 0 else RUG_GOLD)
            rect_px(port, 40, ry, 2, 3, HERO_VISOR if (ry // 8 + f) % 2 == 0 else RUG_GOLD)

        rect_px(port, 6, 42, 36, 4, WALL_TOP)
        rect_px(port, 8, 43, 32, 2, HERO_VISOR)

        sheet.blit(add_outline(port), (f * 48, 96))

    return sheet


# ---------------------------------------------------------------------------
# 9B. Extended Dungeon Interactive Props Sheet (dungeon_props.png: 96x120)
#     Row 0: Animated Power Generator (4 frames)
#     Row 1: Animated Blinking Server Rack (4 frames)
#     Row 2: Animated Spinning Cooling Turbine (4 frames)
#     Row 3: Destructible Crate (col 0 intact, col 1 cracked, cols 2-3 break)
#     Row 4: Explosive Hazard Barrel (col 0 idle, col 1 flash) + Heart Pickup (cols 2-3)
# ---------------------------------------------------------------------------
def build_dungeon_props_sheet() -> pygame.Surface:
    sheet = new_surface(96, 120)

    def place(col: int, row: int, tile: pygame.Surface) -> None:
        sheet.blit(tile, (col * 24, row * 24))

    # Row 0: Humming Power Generator (4 frames)
    for f in range(4):
        g = new_surface(24, 24)
        rect_px(g, 2, 4, 20, 18, STEEL_DK)
        rect_px(g, 3, 5, 18, 10, WALL_TOP)
        rect_px(g, 3, 15, 18, 6, WALL_FRONT)
        # Glowing power coils pulsing across frames
        coil_c = HERO_VISOR if f % 2 == 0 else GUARD_ACC
        for cx in (5, 10, 15):
            rect_px(g, cx, 7, 4, 6, OUTLINE)
            rect_px(g, cx + 1, 8, 2, 4, coil_c if (cx + f) % 2 == 0 else HERO_MAIN)
            if f == 1 or f == 3:
                px(g, cx + 1, 9, WHITE)
        rect_px(g, 4, 17, 16, 2, GUARD_ACC if f % 2 == 0 else WALL_FRONT_DK)
        place(f, 0, add_outline(g))

    # Row 1: Blinking Server Rack (4 frames)
    for f in range(4):
        sr = new_surface(24, 24)
        rect_px(sr, 3, 2, 18, 20, OUTLINE)
        rect_px(sr, 4, 3, 16, 18, (34, 40, 56, 255))
        rect_px(sr, 4, 3, 16, 2, STEEL_MD)
        for sy in (6, 10, 14, 18):
            rect_px(sr, 5, sy, 14, 2, (20, 24, 36, 255))
            led_c = SCOUT_ACC if (sy + f) % 3 == 0 else (HERO_VISOR if (sy + f) % 3 == 1 else TROOPER_ACC)
            px(sr, 6 + (f * 2) % 6, sy, led_c)
            px(sr, 16, sy, WHITE if (sy // 4 + f) % 2 == 0 else led_c)
        place(f, 1, add_outline(sr))

    # Row 2: Spinning Cooling Turbine (4 frames)
    for f in range(4):
        tb = new_surface(24, 24)
        rect_px(tb, 2, 2, 20, 20, WALL_TOP)
        rect_px(tb, 3, 3, 18, 18, WALL_FRONT_DK)
        circle_px(tb, 11.5, 11.5, 7.5, OUTLINE)
        circle_px(tb, 11.5, 11.5, 6.5, (28, 34, 48, 255))
        # Rotating metallic fan blades
        base_a = f * (math.pi / 4.0)
        for b in range(4):
            ang = base_a + b * (math.pi / 2.0)
            for rad in range(2, 7):
                bx = int(round(11.5 + math.cos(ang) * rad))
                by = int(round(11.5 + math.sin(ang) * rad))
                px(tb, bx, by, STEEL_LT if rad < 5 else STEEL_MD)
        circle_px(tb, 11.5, 11.5, 2.0, GUARD_ACC)
        place(f, 2, add_outline(tb))

    # Row 3: Destructible Wooden Crate (intact, cracked, splinter 1, splinter 2)
    crate = new_surface(24, 24)
    rect_px(crate, 2, 2, 20, 20, WOOD_DARK)
    rect_px(crate, 3, 3, 18, 11, WOOD_MAIN)
    rect_px(crate, 3, 3, 18, 2, WOOD_LT)
    rect_px(crate, 3, 14, 18, 7, WOOD_DARK)
    rect_px(crate, 4, 15, 16, 5, WOOD_MAIN)
    # Diagonal wooden brace & metal corner brackets
    for i in range(10):
        px(crate, 5 + i, 5 + i // 2, WOOD_LT)
        px(crate, 18 - i, 5 + i // 2, WOOD_DARK)
    for bx, by in ((3, 3), (18, 3), (3, 18), (18, 18)):
        rect_px(crate, bx, by, 3, 3, STEEL_MD)
    place(0, 3, add_outline(crate))

    cracked = crate.copy()
    for cx, cy in ((8, 5), (9, 6), (10, 7), (10, 8), (11, 9), (12, 10), (13, 11), (12, 12), (11, 13), (15, 8), (16, 9)):
        rect_px(cracked, cx, cy, 2, 1, OUTLINE)
    rect_px(cracked, 9, 15, 6, 3, OUTLINE)
    place(1, 3, add_outline(cracked))

    for sp_i in range(2):
        sp = new_surface(24, 24)
        spread = 3 + sp_i * 4
        for ox, oy, w, h, c in (
            (-spread, -spread, 5, 2, WOOD_MAIN),
            (spread, -spread + 1, 4, 3, WOOD_LT),
            (-spread + 1, spread, 5, 2, WOOD_DARK),
            (spread - 1, spread - 1, 4, 2, WOOD_MAIN),
            (0, -spread - 1, 3, 2, STEEL_MD),
        ):
            rect_px(sp, 10 + ox, 10 + oy, w, h, c)
        place(2 + sp_i, 3, add_outline(sp))

    # Row 4 Cols 0..1: Explosive Red Hazard Barrel (idle + glowing pre-detonation flash)
    for b_state in range(2):
        bar = new_surface(24, 24)
        flash = (b_state == 1)
        body_c = LAVA_YELLOW if flash else (196, 34, 48, 255)
        hi_c = WHITE if flash else (246, 78, 86, 255)
        dk_c = LAVA_ORANGE if flash else (126, 18, 30, 255)
        # Cylindrical barrel body
        rect_px(bar, 5, 3, 14, 19, body_c)
        rect_px(bar, 6, 2, 12, 3, hi_c)
        rect_px(bar, 5, 18, 14, 4, dk_c)
        rect_px(bar, 7, 4, 3, 15, hi_c)  # vertical specular
        # Metal ribs
        rect_px(bar, 4, 6, 16, 2, STEEL_DK)
        rect_px(bar, 4, 16, 16, 2, STEEL_DK)
        # Yellow hazard stripe & emblem in middle
        rect_px(bar, 5, 9, 14, 6, GUARD_ACC if not flash else WHITE)
        rect_px(bar, 9, 10, 6, 4, OUTLINE)
        rect_px(bar, 11, 10, 2, 2, LAVA_YELLOW)
        px(bar, 11, 13, LAVA_YELLOW)
        place(b_state, 4, add_outline(bar))

    # Row 4 Cols 2..3: Glowing +1 Heart Medkit Floor Pickup (2 floating frames)
    for m_i in range(2):
        med = new_surface(24, 24)
        bob = -1 if m_i == 1 else 0
        # Soft glow ring
        circle_px(med, 11.5, 12.5 + bob, 7.0, (255, 72, 108, 70))
        # Crisp heart icon
        rect_px(med, 7, 8 + bob, 4, 4, TROOPER_ACC)
        rect_px(med, 13, 8 + bob, 4, 4, TROOPER_ACC)
        rect_px(med, 6, 9 + bob, 12, 5, TROOPER_ACC)
        rect_px(med, 8, 14 + bob, 8, 2, TROOPER_ACC)
        rect_px(med, 10, 16 + bob, 4, 2, TROOPER_ACC)
        rect_px(med, 8, 9 + bob, 2, 2, WHITE)
        place(2 + m_i, 4, add_outline(med, OUTLINE, min_alpha=180))

    return sheet


# ---------------------------------------------------------------------------
# 10. Projectiles Sheet (12x12 cells, 4 cols x 10 rows -> 48x120)
#     Row 0: pistol, 1: ak47, 2: vandal, 3: m16, 4: shotgun, 5: enemy, 6: boss,
#     Row 7: sniper (piercing violet/white tracer),
#     Row 8: boss_pistol (large glowing magenta-gold heavy plasma round),
#     Row 9: boss_missile (warhead with flickering orange thruster & smoke)
# ---------------------------------------------------------------------------
def build_projectiles_sheet() -> pygame.Surface:
    sheet = new_surface(48, 120)

    for col in range(4):
        pulse = col % 2

        # Row 0: Pistol (brass/cyan crisp tracer)
        s = new_surface(12, 12)
        rect_px(s, 2, 4, 8, 4, HERO_MAIN)
        rect_px(s, 3 - pulse, 5, 6 + pulse, 2, HERO_VISOR)
        rect_px(s, 5, 5, 3, 2, WHITE)
        sheet.blit(add_outline(s), (col * 12, 0))

        # Row 1: AK-47 (hot amber/gold automatic round)
        s = new_surface(12, 12)
        rect_px(s, 1, 4, 10, 4, LAVA_ORANGE)
        rect_px(s, 3, 5, 7, 2, LAVA_YELLOW)
        rect_px(s, 7, 5, 3, 2, WHITE)
        sheet.blit(add_outline(s), (col * 12, 12))

        # Row 2: Vandal (crisp teal-white precision bolt)
        s = new_surface(12, 12)
        rect_px(s, 1, 4, 10, 4, (28, 178, 212, 255))
        rect_px(s, 2, 5, 8, 2, MJ_TRIM)
        rect_px(s, 4, 5, 6, 2, WHITE)
        sheet.blit(add_outline(s), (col * 12, 24))

        # Row 3: Bisaya Gun / M16 (green/gold tracer round)
        s = new_surface(12, 12)
        rect_px(s, 2, 4, 8, 4, SCOUT_DK)
        rect_px(s, 3, 5, 6, 2, SCOUT_ACC)
        rect_px(s, 6, 5, 3, 2, LAVA_YELLOW if pulse else WHITE)
        sheet.blit(add_outline(s), (col * 12, 36))

        # Row 4: Scatter Shotgun pellet (hot orange-amber orb)
        s = new_surface(12, 12)
        circle_px(s, 5.5, 5.5, 3.2 if pulse == 0 else 2.8, LAVA_ORANGE)
        circle_px(s, 5.5, 5.5, 1.8, LAVA_YELLOW)
        px(s, 5, 5, WHITE)
        sheet.blit(add_outline(s), (col * 12, 48))

        # Row 5: Enemy Crimson Orb (bright white core!)
        s = new_surface(12, 12)
        circle_px(s, 5.5, 5.5, 3.8 if pulse == 0 else 3.4, TROOPER_ACC)
        circle_px(s, 5.5, 5.5, 1.9, WHITE)
        sheet.blit(add_outline(s), (col * 12, 60))

        # Row 6: Boss Energized Violet/Gold Orb
        s = new_surface(12, 12)
        ang0 = col * (math.pi / 2.0)
        for y in range(12):
            for x in range(12):
                dx, dy = x - 5.5, y - 5.5
                d = math.hypot(dx, dy)
                ang = math.atan2(dy, dx) + ang0
                if d <= 2.0:
                    px(s, x, y, WHITE)
                elif d <= 4.2:
                    px(s, x, y, GUARD_ACC if math.sin(ang * 2.0) > 0.2 else BRUTE_ACC)
        sheet.blit(add_outline(s), (col * 12, 72))

        # Row 7: Dale's Sniper Piercing Tracer (long bright violet-white beam needle)
        s = new_surface(12, 12)
        rect_px(s, 0, 4, 12, 4, DALE_TRIM)
        rect_px(s, 1, 5, 10, 2, WHITE)
        px(s, 11, 5, WHITE)
        px(s, 11, 6, DALE_EYE)
        sheet.blit(add_outline(s), (col * 12, 84))

        # Row 8: Heavy Boss Pistol Bolt (large glowing magenta-gold plasma round)
        s = new_surface(12, 12)
        rect_px(s, 1, 3, 10, 6, BRUTE_ACC)
        rect_px(s, 2, 4, 8, 4, GUARD_ACC if pulse else TROOPER_ACC)
        rect_px(s, 4, 4, 5, 4, WHITE)
        sheet.blit(add_outline(s), (col * 12, 96))

        # Row 9: Boss Explosive Missile (warhead + flickering thruster flame & smoke)
        s = new_surface(12, 12)
        # Smoke & flickering orange/yellow thruster on left
        px(s, 0, 5 + (col % 2), ASH_GRAY)
        rect_px(s, 1, 4, 3, 4, LAVA_ORANGE if pulse else LAVA_RED)
        rect_px(s, 2, 5, 2, 2, LAVA_YELLOW if pulse else WHITE)
        # Sleek missile body + red warhead nose on right
        rect_px(s, 4, 4, 5, 4, STEEL_LT)
        rect_px(s, 4, 3, 2, 1, STEEL_DK)  # top fin
        rect_px(s, 4, 8, 2, 1, STEEL_DK)  # bottom fin
        rect_px(s, 9, 4, 2, 4, TROOPER_ACC)
        rect_px(s, 10, 5, 2, 2, WHITE if pulse else LAVA_YELLOW)
        sheet.blit(add_outline(s), (col * 12, 108))

    return sheet


# ---------------------------------------------------------------------------
# 11. Combat Effects Sheet (24x24 cells, 4 cols x 6 rows -> 96x144)
#     Row 0: muzzle, Row 1: impact, Row 2: defeat, Row 3: deflect,
#     Row 4: crate_break (splinters), Row 5: barrel_explode (fiery AoE blast)
# ---------------------------------------------------------------------------
def build_effects_sheet_24() -> pygame.Surface:
    sheet = new_surface(96, 144)

    for col in range(4):
        # Row 0: Muzzle Flash
        fx = new_surface(24, 24)
        r = [5.0, 7.5, 6.0, 3.0][col]
        if col < 2:
            circle_px(fx, 11.5, 11.5, r, HERO_VISOR if col == 1 else LAVA_YELLOW)
            circle_px(fx, 11.5, 11.5, r * 0.55, WHITE)
        for k in range(8):
            ang = k * (math.pi / 4.0) + col * 0.2
            rad = 4 + col * 2.4
            sx, sy = int(round(11.5 + math.cos(ang) * rad)), int(round(11.5 + math.sin(ang) * rad))
            rect_px(fx, sx, sy, 2 if col < 2 else 1, 2 if col < 2 else 1, WHITE if k % 2 == 0 else LAVA_YELLOW)
        sheet.blit(fx, (col * 24, 0))

        # Row 1: Impact Sparks
        fx = new_surface(24, 24)
        rad = 3 + col * 2.6
        if col == 0:
            circle_px(fx, 11.5, 11.5, 4.0, WHITE)
            rect_px(fx, 7, 11, 10, 2, GUARD_ACC)
            rect_px(fx, 11, 7, 2, 10, GUARD_ACC)
        else:
            for k in range(8):
                ang = k * (math.pi / 4.0) + col * 0.3
                sx = int(round(11.5 + math.cos(ang) * rad))
                sy = int(round(11.5 + math.sin(ang) * rad))
                c = WHITE if (col == 1 and k % 2 == 0) else (GUARD_ACC if k % 2 == 0 else HERO_VISOR)
                rect_px(fx, sx, sy, 2 if col == 1 else 1, 2 if col == 1 else 1, c)
        sheet.blit(fx, (col * 24, 24))

        # Row 2: Defeat Burst Ring
        fx = new_surface(24, 24)
        r_in = col * 2.5
        r_out = 4.2 + col * 2.4
        for y in range(24):
            for x in range(24):
                d = math.hypot(x - 11.5, y - 11.5)
                if r_in <= d <= r_out:
                    if col == 0:
                        px(fx, x, y, WHITE if d < 2.6 else GUARD_ACC)
                    elif col == 1:
                        px(fx, x, y, WHITE if d < 4.0 else TROOPER_ACC)
                    elif col == 2 and (x + y) % 2 == 0:
                        px(fx, x, y, GUARD_ACC if d > 7.0 else TROOPER_ACC)
                    elif col == 3 and (x * 3 + y * 5) % 4 == 0:
                        px(fx, x, y, BRUTE_ACC)
        sheet.blit(fx, (col * 24, 48))

        # Row 3: Melee Bullet Deflect Spark (crisp cyan/white X-ring!)
        fx = new_surface(24, 24)
        for y in range(24):
            for x in range(24):
                d = math.hypot(x - 11.5, y - 11.5)
                if 2.0 + col * 2.2 <= d <= 3.6 + col * 2.3:
                    if (x + y + col) % 2 == 0 or col == 0:
                        px(fx, x, y, WHITE if col == 0 else HERO_VISOR)
        if col < 2:
            for i in range(-6, 7):
                px(fx, 11 + i, 11 + i, WHITE)
                px(fx, 11 + i, 11 - i, HERO_VISOR)
        sheet.blit(fx, (col * 24, 72))

        # Row 4: Crate Splinter Break Burst
        fx = new_surface(24, 24)
        spread = 2 + col * 3
        pieces = [
            (-spread, -spread, 4, 2, WOOD_MAIN),
            (spread - 1, -spread + 1, 3, 2, WOOD_LT),
            (-spread + 1, spread - 1, 4, 2, WOOD_DARK),
            (spread, spread, 3, 2, WOOD_MAIN),
            (0, -spread - 1, 2, 2, STEEL_LT),
            (-spread - 1, 0, 2, 2, ASH_GRAY),
            (spread + 1, 0, 2, 2, WOOD_LT),
        ]
        for ox, oy, pw, ph, pc in pieces:
            if col < 3 or (ox + oy) % 2 == 0:
                rect_px(fx, 11 + ox, 11 + oy, pw, ph, pc)
        sheet.blit(add_outline(fx, OUTLINE, min_alpha=150), (col * 24, 96))

        # Row 5: Fiery Barrel / Missile Explosion
        fx = new_surface(24, 24)
        r_out = [6.5, 10.5, 11.8, 11.5][col]
        r_in = [0.0, 2.0, 5.5, 8.2][col]
        for y in range(24):
            for x in range(24):
                d = math.hypot(x - 11.5, y - 11.5)
                if r_in <= d <= r_out:
                    if col == 0:
                        px(fx, x, y, WHITE if d < 3.5 else LAVA_YELLOW)
                    elif col == 1:
                        px(fx, x, y, LAVA_YELLOW if d < 5.5 else (LAVA_ORANGE if d < 8.5 else TROOPER_ACC))
                    elif col == 2:
                        if (x + y) % 2 == 0 or d > 8.5:
                            px(fx, x, y, LAVA_ORANGE if d < 8.5 else LAVA_RED)
                    else:
                        if (x * 3 + y * 5) % 3 == 0:
                            px(fx, x, y, ASH_GRAY if d < 9.8 else LAVA_RED)
        sheet.blit(fx, (col * 24, 120))

    return sheet


# ---------------------------------------------------------------------------
# 12. Ability & Melee VFX Sheet (24x24 cells, 4 cols x 5 rows -> 96x120)
#     Row 0: Karambit crescent slash (cyan)
#     Row 1: Hands Melee punch shockwave (fiery orange)
#     Row 2: Jett piercing cyan kunai knife + wind trail
#     Row 3: Kanlaon magma impact explosion
#     Row 4: Kanlaon falling flaming meteor
# ---------------------------------------------------------------------------
def build_ability_vfx_sheet() -> pygame.Surface:
    sheet = new_surface(96, 120)

    for col in range(4):
        # Row 0: Karambit Crescent Slash Arc (facing right)
        s = new_surface(24, 24)
        ang_start = -1.2 + col * 0.25
        ang_end = 1.2 - col * 0.15
        for y in range(24):
            for x in range(24):
                dx, dy = x - 7.0, y - 11.5
                d = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                if ang_start <= ang <= ang_end and (7.5 + col * 0.7) <= d <= (12.8 - col * 0.6):
                    if d > 10.5 - col * 0.3:
                        px(s, x, y, WHITE)
                    elif d > 9.0:
                        px(s, x, y, MJ_TRIM)
                    else:
                        px(s, x, y, HERO_MAIN)
        sheet.blit(s, (col * 24, 0))

        # Row 1: Hands Melee Fiery Punch Shockwave (facing right)
        s = new_surface(24, 24)
        shift = col * 3
        if col < 3:
            # Expanding shockwave cone + fist impact blur
            for y in range(4, 20):
                dist_y = abs(y - 11.5)
                if dist_y <= 4.5 + col * 2.0:
                    x_front = min(22, int(13 + shift - dist_y * 0.45))
                    rect_px(s, max(2, x_front - 3), y, 3, 1, LAVA_ORANGE)
                    px(s, x_front, y, LAVA_YELLOW if col > 0 else WHITE)
            circle_px(s, min(19, 10 + shift), 11.5, 3.2 - col * 0.6, WHITE if col == 0 else LAVA_YELLOW)
        else:
            for k in range(6):
                px(s, 14 + (k % 3) * 2, 5 + k * 2, LAVA_ORANGE)
        sheet.blit(s, (col * 24, 24))

        # Row 2: Jett Piercing Cyan Kunai Knife + Wind Trail (pointing right)
        s = new_surface(24, 24)
        # Wind trail on left
        rect_px(s, 2 + (col % 2), 11, 8, 2, JETT_WIND)
        px(s, 4, 9, HERO_VISOR)
        px(s, 5, 14, HERO_VISOR)
        # Sleek sharp cyan kunai blade pointing right
        rect_px(s, 9, 11, 3, 2, STEEL_DK)  # handle
        rect_px(s, 12, 9, 5, 6, HERO_MAIN)
        rect_px(s, 13, 10, 6, 4, MJ_TRIM)
        rect_px(s, 15, 11, 6, 2, WHITE)
        px(s, 21, 11, WHITE)
        sheet.blit(add_outline(s, OUTLINE, min_alpha=180), (col * 24, 48))

        # Row 3: Kanlaon Magma Impact Explosion
        s = new_surface(24, 24)
        r_outer = [6.5, 10.5, 11.5, 11.0][col]
        r_inner = [0.0, 2.5, 6.0, 8.5][col]
        for y in range(24):
            for x in range(24):
                d = math.hypot(x - 11.5, y - 11.5)
                if r_inner <= d <= r_outer:
                    if col == 0:
                        px(s, x, y, LAVA_WHITE if d < 3.5 else LAVA_YELLOW)
                    elif col == 1:
                        px(s, x, y, LAVA_YELLOW if d < 6.0 else LAVA_ORANGE)
                    elif col == 2:
                        if (x + y) % 2 == 0 or d > 9.0:
                            px(s, x, y, LAVA_ORANGE if d < 9.0 else LAVA_RED)
                    else:
                        if (x * 3 + y * 2) % 3 == 0:
                            px(s, x, y, LAVA_RED if d > 9.5 else ROCK_MAIN)
        sheet.blit(s, (col * 24, 72))

        # Row 4: Kanlaon Falling Flaming Meteor (dropping downward)
        s = new_surface(24, 24)
        wobble = [-1, 0, 1, 0][col]
        # Vertical fiery tail above meteor rock
        for yy in range(2, 14):
            w_t = max(1, int((yy - 1) * 0.55))
            c_t = LAVA_RED if yy < 6 else (LAVA_ORANGE if yy < 10 else LAVA_YELLOW)
            rect_px(s, 12 + wobble - w_t // 2, yy, w_t, 1, c_t)
        # Molten volcanic boulder head at bottom
        circle_px(s, 11.5, 16.5, 5.2, LAVA_ORANGE)
        circle_px(s, 11.5, 17.0, 3.8, ROCK_DARK)
        px(s, 10, 16, LAVA_YELLOW)
        px(s, 12, 18, LAVA_WHITE)
        px(s, 13, 15, ROCK_LT)
        sheet.blit(add_outline(s, OUTLINE, min_alpha=180), (col * 24, 96))

    return sheet


# ---------------------------------------------------------------------------
# 13. Sheet Assemblers & Contact Sheet Preview
# ---------------------------------------------------------------------------
def build_grid_sheet(cell_w: int, cell_h: int, cols: int, rows: int, draw_fn) -> pygame.Surface:
    sheet = new_surface(cell_w * cols, cell_h * rows)
    for row in range(rows):
        for col in range(cols):
            sheet.blit(draw_fn(row, col), (col * cell_w, row * cell_h))
    return sheet


def draw_checkerboard(surf: pygame.Surface, cell: int = 16) -> None:
    c1, c2 = (22, 26, 38), (32, 37, 52)
    w, h = surf.get_size()
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            pygame.draw.rect(surf, c1 if ((x // cell) + (y // cell)) % 2 == 0 else c2, (x, y, cell, cell))


def build_preview_contact_sheet(sheets: list[tuple[str, pygame.Surface]], scale: int = 3) -> pygame.Surface:
    """Render every generated sheet at 3x scale onto a dark checkerboard with labels."""
    pygame.font.init()
    font = pygame.font.SysFont("consolas", 16, bold=True)

    pad = 20
    label_h = 24
    cols_layout = 3
    scaled_items = [
        (name, pygame.transform.scale(s, (s.get_width() * scale, s.get_height() * scale)))
        for name, s in sheets
    ]

    rows_items = [scaled_items[i:i + cols_layout] for i in range(0, len(scaled_items), cols_layout)]
    row_heights = [max(img.get_height() for _, img in r) + label_h + pad for r in rows_items]
    row_widths = [sum(max(img.get_width(), font.size(name)[0]) + pad for name, img in r) + pad for r in rows_items]

    canvas_w = max(row_widths)
    canvas_h = sum(row_heights) + pad + 42
    canvas = pygame.Surface((canvas_w, canvas_h))
    draw_checkerboard(canvas, cell=16)

    title_surf = font.render("RISE AND SHOOT — 3x HIGH-DETAIL PIXEL-ART ASSET VERIFICATION SHEET", True, HERO_VISOR[:3])
    canvas.blit(title_surf, (pad, 12))

    cy = 44
    for r_idx, r_items in enumerate(rows_items):
        cx = pad
        for name, img in r_items:
            lbl = font.render(name, True, (235, 240, 255))
            canvas.blit(lbl, (cx, cy))
            border_rect = pygame.Rect(cx - 1, cy + label_h - 1, img.get_width() + 2, img.get_height() + 2)
            pygame.draw.rect(canvas, (80, 92, 124), border_rect, 1)
            canvas.blit(img, (cx, cy + label_h))
            cx += max(img.get_width(), lbl.get_width()) + pad
        cy += row_heights[r_idx]

    return canvas


def build_portal_glow_sheet() -> pygame.Surface:
    """Build an 8-frame 112x112 RGBA soft cyan radial portal lighting sheet (896x112)."""
    fw, fh, frames = 112, 112, 8
    sheet = pygame.Surface((fw * frames, fh), pygame.SRCALPHA)
    cx, cy = (fw - 1) * 0.5, (fh - 1) * 0.5
    max_r = 50.0  # Fades to alpha=0 well before the 56px border
    peak_alphas = (64, 72, 82, 92, 98, 92, 82, 72)

    for f in range(frames):
        cell = pygame.Surface((fw, fh), pygame.SRCALPHA)
        peak_alpha = peak_alphas[f]

        # 1. Smooth radial cubic/quadratic cyan-ice light falloff
        for y in range(fh):
            dy = y - cy
            for x in range(fw):
                dx = x - cx
                dist = math.hypot(dx, dy)
                if dist >= max_r:
                    continue
                t = 1.0 - (dist / max_r)
                falloff = (t * t) * (1.6 - 0.6 * t)  # Smooth C1-like taper to 0
                alpha = int(round(peak_alpha * (falloff * t)))
                if alpha <= 0:
                    continue
                rc = int(round(35 + (80 - 35) * t))
                gc = int(round(130 + (220 - 130) * t))
                bc = int(round(220 + (255 - 220) * t))
                cell.set_at((x, y), (rc, gc, bc, alpha))

        # 2. 6 tiny crisp 2x2 cyan-white light motes drifting near the portal rim
        for m_idx in range(6):
            ang = (m_idx * (math.pi / 3.0)) + f * (math.pi / 12.0)
            dist = 21.0 + ((m_idx + f) % 3) * 4.0
            mx = int(round(cx + math.cos(ang) * dist))
            my = int(round(cy + math.sin(ang) * dist))
            m_alpha = 98 + ((m_idx + f) % 2) * 16
            m_col = (195, 245, 255, m_alpha) if (m_idx + f) % 2 == 0 else (120, 228, 255, m_alpha)
            pygame.draw.rect(cell, m_col, (mx, my, 2, 2))

        sheet.blit(cell, (f * fw, 0))
    return sheet


def build_app_icon() -> pygame.Surface:
    """Build a crisp 32x32 16-bit pixel-art app emblem (cyan portal + golden mask + crosshair)."""
    s = 32
    surf = pygame.Surface((s, s), pygame.SRCALPHA)
    cx, cy = 15.5, 15.5

    # 1. Beveled dark-slate rounded emblem badge
    for y in range(2, 30):
        for x in range(2, 30):
            # Chamfer 2px corners for a crisp 16-bit badge silhouette
            if (x in (2, 29) and y in (2, 3, 28, 29)) or (y in (2, 29) and x in (2, 3, 28, 29)):
                continue
            is_border = x in (2, 29) or y in (2, 29) or (
                (x in (3, 28) and y in (3, 28))
            )
            if is_border:
                surf.set_at((x, y), OUTLINE)
            elif x == 3 or y == 3:
                surf.set_at((x, y), (88, 102, 138, 255))  # Top-left bevel
            elif x == 28 or y == 28:
                surf.set_at((x, y), (14, 18, 28, 255))    # Bottom-right bevel
            else:
                surf.set_at((x, y), (26, 33, 52, 255))    # Deep slate interior

    # Corner gold rivets
    for rx, ry in ((5, 5), (26, 5), (5, 26), (26, 26)):
        surf.set_at((rx, ry), (255, 202, 56, 255))

    # 2. Glowing cyan portal ring
    for y in range(4, 28):
        for x in range(4, 28):
            d = math.hypot(x - cx, y - cy)
            if 9.2 <= d <= 11.4:
                surf.set_at((x, y), (56, 242, 255, 255))
            elif 8.2 <= d < 9.2 or 11.4 < d <= 12.2:
                surf.set_at((x, y), (30, 128, 185, 255))
            elif d < 8.2:
                surf.set_at((x, y), (18, 26, 46, 255))

    # Cardinal crosshair ticks in bright cyan-white
    for i in range(4, 8):
        surf.set_at((15, i), (180, 252, 255, 255))
        surf.set_at((16, i), (180, 252, 255, 255))
        surf.set_at((15, 31 - i), (180, 252, 255, 255))
        surf.set_at((16, 31 - i), (180, 252, 255, 255))
        surf.set_at((i, 15), (180, 252, 255, 255))
        surf.set_at((i, 16), (180, 252, 255, 255))
        surf.set_at((31 - i, 15), (180, 252, 255, 255))
        surf.set_at((31 - i, 16), (180, 252, 255, 255))

    # 3. Golden Jared's Mask centerpiece
    mask_rows = [
        "....OOOOOO....",
        "...OGGGGGGO...",
        "..OGHHHHHHGO..",
        "..OGGGGGGGGO..",
        "..OGEEGGEEGO..",
        "..OGGGGGGGGO..",
        "...OGGDDGGO...",
        "...OGGGGGGO...",
        "....OOGGOO....",
        "......OO......",
    ]
    palette = {
        "O": OUTLINE,
        "G": (255, 202, 56, 255),
        "H": (255, 242, 168, 255),
        "D": (196, 132, 24, 255),
        "E": (255, 59, 92, 255),
    }
    ox, oy = 9, 11
    for r_idx, row in enumerate(mask_rows):
        for c_idx, ch in enumerate(row):
            if ch != ".":
                surf.set_at((ox + c_idx, oy + r_idx), palette[ch])

    return surf


def save_multi_size_ico(base_surf: pygame.Surface, ico_path: str, sizes: list[int]) -> None:
    """Write a standard multi-size PNG-in-ICO binary using Python stdlib struct + pygame."""
    entries: list[tuple[int, bytes]] = []
    for sz in sizes:
        scaled = pygame.transform.scale(base_surf, (sz, sz))
        buf = io.BytesIO()
        pygame.image.save(scaled, buf, "PNG")
        entries.append((sz, buf.getvalue()))

    header = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    dir_bytes = bytearray()
    img_blobs = bytearray()
    for sz, png_data in entries:
        b_dim = 0 if sz >= 256 else sz
        dir_bytes.extend(
            struct.pack("<BBBBHHII", b_dim, b_dim, 0, 0, 1, 32, len(png_data), offset)
        )
        offset += len(png_data)
        img_blobs.extend(png_data)

    with open(ico_path, "wb") as f:
        f.write(header)
        f.write(dir_bytes)
        f.write(img_blobs)


# ---------------------------------------------------------------------------
# 14. Opening Lore Cutscene, Boss Cinematic VFX, Shadows & Procedural SFX
#     (Strictly Sci-Fi Starship Setting — 16-bit Pixel Art)
# ---------------------------------------------------------------------------
_BAYER4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


def _bayer_pass(x: int, y: int, ratio: float) -> bool:
    """4x4 ordered Bayer pixel-art dither threshold test."""
    if ratio <= 0.0:
        return False
    if ratio >= 1.0:
        return True
    return (_BAYER4[y & 3][x & 3] + 0.5) / 16.0 < ratio


def _draw_pixel_line(
    surf: pygame.Surface,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: tuple,
    thickness: int = 1,
) -> None:
    """Bresenham-like crisp pixel line helper."""
    steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    half = thickness // 2
    for i in range(steps + 1):
        t = i / float(steps)
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        if thickness <= 1:
            px(surf, x, y, color)
        else:
            rect_px(surf, x - half, y - half, thickness, thickness, color)


def _blend_px(surf: pygame.Surface, x: int, y: int, color: tuple[int, int, int, int]) -> None:
    """Alpha-blend a pixel onto surf (for soft pixel glows and atmospheric lighting)."""
    w, h = surf.get_size()
    if not (0 <= x < w and 0 <= y < h):
        return
    sa = color[3] / 255.0
    if sa <= 0.0:
        return
    dst = surf.get_at((x, y))
    da = dst.a / 255.0
    out_a = sa + da * (1.0 - sa)
    if out_a <= 0.0:
        return
    r = int(round((color[0] * sa + dst.r * da * (1.0 - sa)) / out_a))
    g = int(round((color[1] * sa + dst.g * da * (1.0 - sa)) / out_a))
    b = int(round((color[2] * sa + dst.b * da * (1.0 - sa)) / out_a))
    surf.set_at((x, y), (min(255, r), min(255, g), min(255, b), min(255, int(round(out_a * 255)))))


def _draw_soft_glow(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    rgb: tuple[int, int, int],
    max_alpha: int,
) -> None:
    """Render a soft pixel radial glow onto surf."""
    x0 = max(0, int(cx - radius))
    x1 = min(surf.get_width() - 1, int(cx + radius))
    y0 = max(0, int(cy - radius))
    y1 = min(surf.get_height() - 1, int(cy + radius))
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            d = math.hypot(x - cx, dy)
            if d < radius:
                t = 1.0 - d / radius
                a = int(max_alpha * (t * t))
                if a > 2:
                    _blend_px(surf, x, y, (rgb[0], rgb[1], rgb[2], a))


def build_cutscene_ship_hull() -> pygame.Surface:
    """360x180 wide pixel-art sci-fi Sanctuary Dreadnought under Jaredian fleet attack."""
    w, h = 360, 180
    surf = new_surface(w, h)
    rng = random.Random(4201)

    # 1. Deep space starfield + subtle dithered cyan/crimson-violet nebula
    for y in range(h):
        ty = y / float(h)
        base_r = int(8 + 10 * ty)
        base_g = int(10 + 12 * ty)
        base_b = int(20 + 22 * ty)
        for x in range(w):
            tx = x / float(w)
            neb = math.sin(tx * 4.2 + ty * 2.5) * 0.5 + 0.5
            crim_zone = max(0.0, (tx - 0.52) * (1.0 - ty * 0.7))
            r = base_r + int(crim_zone * 42)
            g = base_g + int(neb * 12)
            b = base_b + int(neb * 26)
            if _bayer_pass(x, y, neb * 0.45):
                g += 4
                b += 9
            if crim_zone > 0.15 and _bayer_pass(x, y, crim_zone * 0.7):
                r += 14
                b += 4
            surf.set_at((x, y), (min(255, r), min(255, g), min(255, b), 255))

    # Multi-layer stars
    for _ in range(165):
        sx = rng.randint(2, w - 3)
        sy = rng.randint(2, h - 3)
        tier = rng.random()
        if tier > 0.92:
            col = (210, 245, 255, 255) if rng.random() < 0.7 else (255, 218, 165, 255)
            px(surf, sx, sy, WHITE)
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                px(surf, sx + ox, sy + oy, col)
        elif tier > 0.65:
            px(surf, sx, sy, (165, 188, 225, 255))
        else:
            px(surf, sx, sy, (96, 112, 148, 255))

    # Distant crimson warp rift behind the incoming Jaredian fleet (top-right)
    _draw_soft_glow(surf, 296, 46, 68, (210, 32, 62), 95)
    _draw_soft_glow(surf, 296, 46, 30, (255, 118, 86), 85)

    # 2. Sanctuary Dreadnought (left-to-center hero sci-fi starship, x=30..236, y=68..146)
    # Glowing cyan ion engine exhaust plumes (left stern)
    for ty, r_plume, length in ((88, 12, 46), (105, 15, 58), (122, 12, 44)):
        _draw_soft_glow(surf, 40, ty, r_plume * 1.6, (40, 180, 255), 110)
        for i in range(length):
            t = 1.0 - (i / float(length))
            half_h = max(1, int(round((r_plume * 0.42) * t)))
            ex = 42 - i
            for yy in range(ty - half_h, ty + half_h + 1):
                if i < 6:
                    c = WHITE
                elif i < 18:
                    c = HERO_VISOR
                elif _bayer_pass(ex, yy, t * 1.15):
                    c = HERO_MAIN if i < 32 else (36, 98, 196, 200)
                else:
                    continue
                px(surf, ex, yy, c)

    # Main hull silhouette & layered armor decks
    hull_pts = [
        (46, 82), (82, 74), (156, 76), (214, 92), (238, 104),
        (236, 112), (208, 126), (144, 134), (72, 132), (46, 124),
    ]
    pygame.draw.polygon(surf, OUTLINE, [(x - 1, y - 1) for x, y in hull_pts])
    pygame.draw.polygon(surf, WALL_FRONT, hull_pts)

    # Upper armored deck lighting & stepped dorsal superstructure
    upper_pts = [(50, 82), (84, 76), (156, 78), (212, 94), (232, 104), (192, 104), (62, 98)]
    pygame.draw.polygon(surf, WALL_TOP, upper_pts)
    pygame.draw.polygon(surf, WALL_TOP_HI, [(84, 76), (156, 78), (198, 90), (150, 84), (82, 82)])

    # Lower shadow keel
    keel_pts = [(50, 116), (198, 116), (206, 124), (144, 132), (72, 130), (50, 122)]
    pygame.draw.polygon(surf, WALL_FRONT_DK, keel_pts)

    # Stepped Command Bridge Tower (dorsal mid-left)
    rect_px(surf, 76, 58, 46, 18, OUTLINE)
    rect_px(surf, 77, 59, 44, 16, WALL_TOP)
    rect_px(surf, 77, 59, 44, 3, WALL_TOP_HI)
    rect_px(surf, 84, 51, 26, 9, OUTLINE)
    rect_px(surf, 85, 52, 24, 7, WALL_TOP)
    rect_px(surf, 85, 52, 24, 2, WALL_TOP_HI)
    # Bridge glowing cyan viewport strip
    rect_px(surf, 96, 54, 11, 2, HERO_VISOR)
    px(surf, 97, 54, WHITE)
    px(surf, 102, 54, WHITE)
    # Sensor mast / comm array
    rect_px(surf, 90, 41, 2, 11, STEEL_MD)
    rect_px(surf, 87, 44, 8, 1, STEEL_LT)
    px(surf, 90, 40, HERO_VISOR)
    rect_px(surf, 99, 45, 1, 7, STEEL_MD)
    px(surf, 99, 44, GUARD_ACC)

    # Rear engine nacelles (3 heavy armored cowlings)
    for ny in (82, 98, 115):
        rect_px(surf, 38, ny, 16, 12, OUTLINE)
        rect_px(surf, 39, ny + 1, 14, 10, WALL_FRONT)
        rect_px(surf, 39, ny + 1, 14, 3, WALL_TOP_HI)
        rect_px(surf, 39, ny + 8, 14, 3, WALL_FRONT_DK)
        rect_px(surf, 40, ny + 3, 2, 6, HERO_VISOR)
        px(surf, 40, ny + 5, WHITE)

    # Hull panel seams, rivets, cyan Sanctuary racing stripe & illuminated viewport windows
    # Clamp each vertical seam to the hull's exact upper & lower profile at sx
    seam_spans = [
        (76, 78, 130),
        (108, 77, 131),
        (142, 78, 132),
        (174, 83, 129),
        (200, 90, 125),
    ]
    for sx, sy0, sy1 in seam_spans:
        _draw_pixel_line(surf, sx, sy0, sx - 3, sy1, OUTLINE, 1)
        _draw_pixel_line(surf, sx + 1, sy0 + 1, sx - 2, sy1 - 1, WALL_TOP_HI, 1)
        px(surf, sx + 3, sy0 + 6, WALL_FRONT_DK)
        px(surf, sx + 3, sy1 - 7, WALL_FRONT_DK)

    # Cyan + Amber Sanctuary Bay marking stripe along mid-hull
    rect_px(surf, 64, 102, 146, 3, HERO_DARK)
    rect_px(surf, 66, 103, 142, 1, HERO_VISOR)
    rect_px(surf, 118, 97, 36, 4, (24, 30, 46, 255))
    # Hangar bay viewport lights (4 pods glowing faint cyan/amber inside!)
    for idx, vx in enumerate((122, 130, 138, 146)):
        c_v = (HAROLD_EYE, MJ_EYE, BAI_EYE, DALE_EYE)[idx]
        rect_px(surf, vx, 98, 5, 2, c_v)
    for wx in range(62, 206, 9):
        if wx % 18 == 0:
            rect_px(surf, wx, 91, 3, 2, GUARD_ACC)
        else:
            rect_px(surf, wx, 111, 3, 2, HERO_VISOR)

    # 3. Ominous Jaredian Dreadnought Fleet (upper right)
    def draw_jaredian_warship(cx: int, cy: int, scale_f: float) -> None:
        pts = [
            (cx - int(38 * scale_f), cy + int(4 * scale_f)),
            (cx - int(18 * scale_f), cy - int(9 * scale_f)),
            (cx + int(16 * scale_f), cy - int(12 * scale_f)),
            (cx + int(34 * scale_f), cy - int(4 * scale_f)),
            (cx + int(30 * scale_f), cy + int(8 * scale_f)),
            (cx + int(6 * scale_f), cy + int(12 * scale_f)),
            (cx - int(24 * scale_f), cy + int(9 * scale_f)),
        ]
        pygame.draw.polygon(surf, OUTLINE, pts)
        inner = [(int(cx + (x - cx) * 0.9), int(cy + (y - cy) * 0.85)) for x, y in pts]
        pygame.draw.polygon(surf, (44, 34, 52, 255), inner)
        # Angular crimson armored ridges
        ridge = [
            (cx - int(22 * scale_f), cy),
            (cx + int(12 * scale_f), cy - int(7 * scale_f)),
            (cx + int(24 * scale_f), cy - int(2 * scale_f)),
            (cx + int(6 * scale_f), cy + int(2 * scale_f)),
        ]
        pygame.draw.polygon(surf, (78, 54, 78, 255), ridge)
        # Glowing crimson core & visor ports
        rect_px(surf, cx - int(12 * scale_f), cy - 1, max(3, int(14 * scale_f)), max(2, int(3 * scale_f)), TROOPER_ACC)
        rect_px(surf, cx - int(8 * scale_f), cy, max(2, int(6 * scale_f)), 1, WHITE)
        # Rear crimson thruster flare
        tx = cx + int(30 * scale_f)
        _draw_soft_glow(surf, tx, cy + 1, 10 * scale_f, (255, 45, 78), 145)
        rect_px(surf, tx - 2, cy - 1, max(2, int(5 * scale_f)), max(2, int(4 * scale_f)), TROOPER_ACC)
        px(surf, tx, cy, WHITE)

    draw_jaredian_warship(258, 34, 0.72)
    draw_jaredian_warship(324, 76, 0.65)
    draw_jaredian_warship(292, 52, 1.15)  # Flagship Jaredian Dreadnought

    # 4. Crimson Plasma Boarding Lances striking the Sanctuary Dreadnought!
    beams = [
        ((254, 56), (176, 84)),
        ((236, 38), (144, 76)),
    ]
    for (bx0, by0), (bx1, by1) in beams:
        _draw_pixel_line(surf, bx0, by0, bx1, by1, (220, 28, 60, 175), 5)
        _draw_pixel_line(surf, bx0, by0, bx1, by1, TROOPER_ACC, 3)
        _draw_pixel_line(surf, bx0, by0, bx1, by1, WHITE, 1)
        # Fiery impact flash on Sanctuary hull
        _draw_soft_glow(surf, bx1, by1, 22, (255, 72, 60), 185)
        circle_px(surf, bx1, by1, 5.5, LAVA_ORANGE)
        circle_px(surf, bx1, by1, 3.0, LAVA_YELLOW)
        circle_px(surf, bx1, by1, 1.5, WHITE)
        for _ in range(10):
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(5.0, 17.0)
            px(surf, int(bx1 + math.cos(ang) * dist), int(by1 + math.sin(ang) * dist),
               LAVA_YELLOW if rng.random() < 0.5 else TROOPER_ACC)

    return surf


def build_cutscene_breach_corridor() -> pygame.Surface:
    """360x180 wide sci-fi starship interior corridor under crimson breach alert."""
    w, h = 360, 180
    surf = new_surface(w, h)
    rng = random.Random(4202)

    # Ceiling, back bulkhead, and metal deck perspective geometry
    # Ceiling (y=0..46)
    for y in range(48):
        t = y / 48.0
        c = (int(18 + 14 * t), int(22 + 14 * t), int(34 + 18 * t), 255)
        rect_px(surf, 0, y, w, 1, c)
    # Back corridor wall (y=48..112)
    for y in range(48, 114):
        t = (y - 48) / 66.0
        c = (int(34 + 16 * t), int(40 + 18 * t), int(58 + 22 * t), 255)
        rect_px(surf, 0, y, w, 1, c)
    # Deck Floor (y=114..180) matching FLOOR_BASE / FLOOR_ACCENT
    for y in range(114, h):
        t = (y - 114) / float(h - 114)
        c = (int(28 + 16 * t), int(33 + 18 * t), int(46 + 22 * t), 255)
        rect_px(surf, 0, y, w, 1, c)

    # Perspective metal floor plates & recessed grating strips
    for y_row in (122, 134, 150, 168):
        rect_px(surf, 0, y_row, w, 1, FLOOR_DARK)
        rect_px(surf, 0, y_row + 1, w, 1, FLOOR_ACCENT)
    for cx_line in range(-40, w + 80, 44):
        _draw_pixel_line(surf, cx_line, 114, int(cx_line + (cx_line - w * 0.5) * 0.75), h - 1, FLOOR_DARK, 1)
    # Central safety grating & yellow-black hazard strip along deck
    rect_px(surf, 0, 114, w, 4, OUTLINE)
    for hx in range(0, w, 12):
        rect_px(surf, hx, 115, 6, 2, GUARD_ACC)
    for gx in range(36, 200, 14):
        rect_px(surf, gx, 138, 10, 9, FLOOR_DARK)
        for sl in range(gx + 1, gx + 9, 2):
            rect_px(surf, sl, 139, 1, 7, FLOOR_ACCENT)

    # Ribbed heavy sci-fi bulkhead arches & wall panels
    for bx in (18, 92, 166, 240, 318):
        rect_px(surf, bx, 12, 18, 104, OUTLINE)
        rect_px(surf, bx + 1, 13, 16, 102, WALL_FRONT)
        rect_px(surf, bx + 2, 14, 4, 100, WALL_TOP)
        rect_px(surf, bx + 13, 14, 3, 100, WALL_FRONT_DK)
        # Rivets on ribs
        for ry in (28, 56, 84, 104):
            px(surf, bx + 4, ry, WALL_TOP_HI)
            px(surf, bx + 12, ry, OUTLINE)

    # Wall horizontal conduits & cracked cyan status monitors (left half)
    rect_px(surf, 0, 56, 204, 5, WALL_FRONT_DK)
    rect_px(surf, 0, 57, 204, 2, WALL_TOP)
    rect_px(surf, 0, 96, 204, 4, OUTLINE)
    rect_px(surf, 0, 97, 204, 2, STEEL_MD)
    # Cracked cyan terminal panel
    rect_px(surf, 46, 66, 36, 22, OUTLINE)
    rect_px(surf, 48, 68, 32, 18, (18, 34, 52, 255))
    rect_px(surf, 50, 70, 20, 2, HERO_VISOR)
    rect_px(surf, 50, 74, 14, 2, TROOPER_ACC)
    rect_px(surf, 50, 78, 24, 2, HERO_MAIN)
    _draw_pixel_line(surf, 66, 68, 76, 84, OUTLINE, 1)

    # 2. Blasted Airlock Hull Breach (right side, x=212..326, y=38..116)
    breach_pts = [
        (224, 44), (258, 38), (298, 42), (320, 62), (316, 114), (218, 114), (212, 74),
    ]
    # Molten glowing sheared hull outer rim
    pygame.draw.polygon(surf, LAVA_RED, [(x - 2, y) for x, y in breach_pts])
    pygame.draw.polygon(surf, LAVA_ORANGE, [(x - 1, y) for x, y in breach_pts])
    # Dark starry crimson boarding void inside breach
    inner_breach = [(int(266 + (x - 266) * 0.88), int(78 + (y - 78) * 0.88)) for x, y in breach_pts]
    pygame.draw.polygon(surf, (18, 10, 22, 255), inner_breach)
    _draw_soft_glow(surf, 266, 82, 54, (220, 32, 58), 140)
    _draw_soft_glow(surf, 266, 86, 26, (255, 116, 52), 110)

    # Jagged twisted blast-door plates blown inward onto the floor
    rect_px(surf, 198, 116, 26, 8, OUTLINE)
    rect_px(surf, 200, 117, 22, 6, WALL_TOP)
    rect_px(surf, 202, 119, 14, 2, GUARD_ACC)
    for _ in range(18):
        px(surf, rng.randint(190, 330), rng.randint(114, 152),
           WALL_TOP_HI if rng.random() < 0.5 else LAVA_ORANGE)

    # Glowing crimson emergency ceiling beacons casting red light pools
    for lx in (64, 140, 214, 294):
        rect_px(surf, lx - 5, 10, 10, 5, OUTLINE)
        rect_px(surf, lx - 4, 11, 8, 3, TROOPER_ACC)
        rect_px(surf, lx - 2, 12, 4, 1, WHITE)
        _draw_soft_glow(surf, lx, 16, 36, (255, 42, 72), 85)
        _draw_soft_glow(surf, lx, 134, 40, (220, 32, 62), 45)

    # Flying electrical & breach sparks
    for _ in range(38):
        sx = rng.randint(170, 338)
        sy = rng.randint(42, 148)
        col = LAVA_YELLOW if rng.random() < 0.55 else (HERO_VISOR if rng.random() < 0.35 else LAVA_ORANGE)
        px(surf, sx, sy, col)
        px(surf, sx - 1, sy - 1, WHITE if col == LAVA_YELLOW else col)

    return surf


def build_cutscene_invader_silhouette() -> pygame.Surface:
    """240x140 transparent foreground silhouettes of Jaredian troopers & towering General."""
    w, h = 240, 140
    surf = new_surface(w, h)

    # Backlit crimson/gold haze behind invaders
    _draw_soft_glow(surf, 120, 62, 64, (220, 32, 60), 115)
    _draw_soft_glow(surf, 120, 42, 34, (255, 148, 52), 75)

    def draw_trooper_sil(cx: int, base_y: int, facing: int, big: bool = False) -> None:
        sc = 1.25 if big else 1.0
        sh_w = int(26 * sc)
        body_h = int(42 * sc)
        # Legs
        rect_px(surf, cx - int(10 * sc), base_y - int(26 * sc), int(8 * sc), int(26 * sc), (22, 18, 32, 255))
        rect_px(surf, cx + int(2 * sc), base_y - int(26 * sc), int(8 * sc), int(26 * sc), (22, 18, 32, 255))
        # Armored torso + pauldrons
        rect_px(surf, cx - sh_w // 2, base_y - body_h - int(20 * sc), sh_w, int(36 * sc), (26, 20, 38, 255))
        rect_px(surf, cx - sh_w // 2 - int(5 * sc), base_y - body_h - int(18 * sc), int(8 * sc), int(14 * sc), (34, 24, 48, 255))
        rect_px(surf, cx + sh_w // 2 - int(3 * sc), base_y - body_h - int(18 * sc), int(8 * sc), int(14 * sc), (34, 24, 48, 255))
        # Helmet & glowing crimson/violet visor
        hx = cx - int(8 * sc)
        hy = base_y - body_h - int(36 * sc)
        rect_px(surf, hx, hy, int(16 * sc), int(16 * sc), (20, 16, 30, 255))
        v_col = BRUTE_ACC if big else TROOPER_ACC
        rect_px(surf, hx + int(3 * sc), hy + int(6 * sc), int(10 * sc), max(2, int(3 * sc)), v_col)
        px(surf, hx + int(7 * sc), hy + int(7 * sc), WHITE)
        # Rim lighting along shoulders & helmet crown
        rect_px(surf, hx, hy, int(16 * sc), 1, TROOPER_ACC)
        rect_px(surf, cx - sh_w // 2 - int(5 * sc), base_y - body_h - int(18 * sc), int(8 * sc), 1, GUARD_ACC)
        # Plasma rifle barrel with crimson muzzle glow
        gx = cx + facing * int(10 * sc)
        gy = base_y - body_h - int(6 * sc)
        rect_px(surf, min(cx, gx), gy, abs(gx - cx) + int(14 * sc), int(4 * sc), (18, 16, 26, 255))
        tip_x = gx + (int(13 * sc) if facing > 0 else -int(2 * sc))
        rect_px(surf, tip_x, gy, 3, 3, v_col)
        px(surf, tip_x + 1, gy + 1, WHITE)

    # Flanking Jaredian boarding squad
    draw_trooper_sil(48, 132, 1, big=False)
    draw_trooper_sil(194, 134, -1, big=True)
    draw_trooper_sil(82, 126, 1, big=False)

    # Center Foreground: Towering Jaredian General Silhouette (sculpted armored cape & horned mask)
    cx = 120
    # Sculpted flowing battle cape & armored coat
    cape_pts = [
        (cx - 42, 50), (cx - 24, 42), (cx + 24, 42), (cx + 42, 50),
        (cx + 48, 136), (cx + 20, 136), (cx + 12, 128), (cx - 12, 128), (cx - 20, 136), (cx - 48, 136),
    ]
    pygame.draw.polygon(surf, (16, 12, 24, 255), cape_pts)
    # Armored chest torso & beveled collar
    chest_pts = [
        (cx - 26, 46), (cx + 26, 46), (cx + 22, 92), (cx + 10, 102), (cx - 10, 102), (cx - 22, 92),
    ]
    pygame.draw.polygon(surf, (30, 22, 44, 255), chest_pts)
    # Layered crimson/gold chest core & shoulder pauldrons
    for side in (-1, 1):
        pauldron = [
            (cx + side * 20, 42), (cx + side * 42, 46), (cx + side * 44, 62),
            (cx + side * 28, 66), (cx + side * 18, 56),
        ]
        pygame.draw.polygon(surf, (40, 28, 56, 255), pauldron)
        _draw_pixel_line(surf, cx + side * 20, 42, cx + side * 42, 46, GUARD_ACC, 2)
        _draw_pixel_line(surf, cx + side * 42, 46, cx + side * 48, 134, TROOPER_ACC, 1)
    # Chest armor chevron & glowing crimson reactor slit
    rect_px(surf, cx - 12, 54, 24, 3, (56, 42, 74, 255))
    rect_px(surf, cx - 6, 60, 12, 4, TROOPER_ACC)
    rect_px(surf, cx - 3, 61, 6, 2, GUARD_ACC)
    # High armored collar framing head
    pygame.draw.polygon(surf, (34, 24, 48, 255), [(cx - 18, 46), (cx - 14, 34), (cx + 14, 34), (cx + 18, 46)])

    # Sculpted Horned / Crowned General Mask Head Silhouette
    head_pts = [
        (cx - 11, 20), (cx + 11, 20), (cx + 14, 29), (cx + 10, 42), (cx, 46), (cx - 10, 42), (cx - 14, 29),
    ]
    pygame.draw.polygon(surf, (22, 16, 32, 255), head_pts)
    # Swept curved twin horns
    for side in (-1, 1):
        _draw_pixel_line(surf, cx + side * 10, 24, cx + side * 18, 16, (28, 20, 40, 255), 3)
        _draw_pixel_line(surf, cx + side * 18, 16, cx + side * 15, 8, (28, 20, 40, 255), 2)
        _draw_pixel_line(surf, cx + side * 11, 22, cx + side * 17, 15, GUARD_ACC, 1)
        _draw_pixel_line(surf, cx + side * 17, 15, cx + side * 15, 8, GUARD_ACC, 1)
    # Golden mask crest & cheek bevels
    rect_px(surf, cx - 8, 21, 16, 3, GUARD_ACC)
    rect_px(surf, cx - 2, 24, 4, 14, (108, 76, 48, 255))
    _draw_pixel_line(surf, cx - 12, 34, cx - 4, 42, (86, 54, 72, 255), 1)
    _draw_pixel_line(surf, cx + 12, 34, cx + 4, 42, (86, 54, 72, 255), 1)
    # Blazing glowing crimson-gold eyes + eye-glint flare!
    _draw_soft_glow(surf, cx - 6, 31, 8, (255, 48, 76), 185)
    _draw_soft_glow(surf, cx + 6, 31, 8, (255, 48, 76), 185)
    rect_px(surf, cx - 9, 30, 6, 2, TROOPER_ACC)
    rect_px(surf, cx + 3, 30, 6, 2, TROOPER_ACC)
    rect_px(surf, cx - 7, 30, 3, 1, GUARD_ACC)
    rect_px(surf, cx + 4, 30, 3, 1, GUARD_ACC)
    px(surf, cx - 6, 30, WHITE)
    px(surf, cx + 5, 30, WHITE)

    # Raised crackling crimson/cyan heavy command sidearm in right hand
    rect_px(surf, cx + 26, 60, 16, 8, (24, 22, 34, 255))
    rect_px(surf, cx + 30, 56, 24, 7, STEEL_DK)
    rect_px(surf, cx + 32, 58, 18, 2, HERO_VISOR)
    _draw_soft_glow(surf, cx + 54, 59, 12, (255, 58, 92), 180)
    circle_px(surf, cx + 54, 59, 3.0, TROOPER_ACC)
    circle_px(surf, cx + 54, 59, 1.5, WHITE)

    return surf


def _create_cutscene_grid(fw: int, fh: int, num_frames: int, cols: int = 10) -> pygame.Surface:
    """Create a 10-column packed cutscene grid sheet (width = fw * cols, height = fh * rows)."""
    rows = int(math.ceil(num_frames / float(cols)))
    return new_surface(fw * cols, fh * rows)


def _blit_cutscene_frame(
    sheet: pygame.Surface,
    cell: pygame.Surface,
    frame_idx: int,
    fw: int,
    fh: int,
    cols: int = 10,
) -> None:
    """Blit one cutscene frame left-to-right, top-to-bottom into a packed grid sheet."""
    col = frame_idx % cols
    row = frame_idx // cols
    sheet.blit(cell, (col * fw, row * fh))


def build_cutscene_hero_fall_sheet(num_frames: int = 43, cols: int = 10) -> pygame.Surface:
    """
    Packed 10-column grid of 96x96 frames: strictly ONE continuous narrative arc (t = 0.0 -> 1.0):
      0.00-0.22: Defender stands braced facing encroaching General / incoming crimson beam
      0.22-0.38: Crimson blast impacts with bright flash and knockback sparks
      0.38-0.58: Defender collapses to the deck as smoke/embers settle
      0.58-0.80: Cyan spectral wisps coalesce above the fallen body and form Ghost silhouette
      0.80-1.00: Luminous Ghost rises upward, eyes open brightly, and hovers steadily
    """
    fw, fh = 96, 96
    count = max(24, int(num_frames))
    sheet = _create_cutscene_grid(fw, fh, count, cols)

    def draw_standing_defender(s: pygame.Surface, cx: int, cy_off: int = 0, tint_hit: bool = False) -> None:
        m = (255, 200, 212, 255) if tint_hit else HERO_MAIN
        lt = WHITE if tint_hit else HERO_LIGHT
        dk = (186, 62, 82, 255) if tint_hit else HERO_DARK
        vis = TROOPER_ACC if tint_hit else HERO_VISOR
        rect_px(s, cx - 10, 56 + cy_off, 7, 22, dk)
        rect_px(s, cx + 3, 56 + cy_off, 7, 22, dk)
        rect_px(s, cx - 13, 34 + cy_off, 26, 24, m)
        rect_px(s, cx - 11, 35 + cy_off, 22, 5, lt)
        rect_px(s, cx - 12, 33 + cy_off, 24, 4, HERO_SCARF)
        rect_px(s, cx - 10, 18 + cy_off, 20, 16, m)
        rect_px(s, cx - 8, 20 + cy_off, 16, 4, lt)
        rect_px(s, cx - 6, 24 + cy_off, 14, 5, vis)
        rect_px(s, cx - 4, 25 + cy_off, 6, 2, WHITE)

    def draw_fallen_defender(s: pygame.Surface, cx: int, cy: int, alpha_scale: float = 1.0) -> None:
        a = int(255 * max(0.0, min(1.0, alpha_scale)))
        if a <= 8:
            return
        body = (34, 54, 96, a)
        dark = (18, 26, 48, a)
        scarf = (196, 146, 52, a)
        visor = (44, 152, 188, max(0, a - 40))
        rect_px(s, cx - 22, cy, 44, 9, dark)
        rect_px(s, cx - 18, cy - 2, 32, 8, body)
        rect_px(s, cx - 6, cy - 3, 10, 4, scarf)
        rect_px(s, cx - 24, cy - 3, 11, 9, dark)
        rect_px(s, cx - 22, cy - 1, 8, 6, body)
        rect_px(s, cx - 20, cy + 1, 5, 2, visor)

    def draw_ghost_rising(s: pygame.Surface, cx: int, gy: int, scale_r: float, eyes_open: int, ring_r: int = 0) -> None:
        if ring_r > 0:
            pygame.draw.circle(s, (96, 244, 255, 115), (cx, gy), ring_r, 1)
            pygame.draw.circle(s, (190, 252, 255, 90), (cx, gy), max(4, ring_r - 5), 1)
        g = new_surface(fw, fh)
        r0 = max(4.0, 13.5 * scale_r)
        circle_px(g, cx, gy - 4, r0, GHOST_EDGE)
        circle_px(g, cx, gy - 5, r0 * 0.84, GHOST_BODY)
        circle_px(g, cx - 1, gy - 7, r0 * 0.60, GHOST_CORE)
        bw = max(8, int(round(22 * scale_r)))
        bh = max(6, int(round(14 * scale_r)))
        rect_px(g, cx - bw // 2, gy - 3, bw, bh, GHOST_BODY)
        rect_px(g, cx - bw // 3, gy - 3, max(4, (bw * 2) // 3), max(4, bh - 4), GHOST_CORE)
        for idx, frac in enumerate((-0.46, -0.24, -0.02, 0.20, 0.42)):
            tx = cx + int(round(frac * bw))
            th = 6 if idx % 2 == 0 else 4
            rect_px(g, tx, gy - 3 + bh, 3, th, GHOST_EDGE if idx % 2 else GHOST_TAIL)
        if eyes_open == 1:
            rect_px(g, cx - 5, gy - 5, 3, 2, OUTLINE)
            rect_px(g, cx + 2, gy - 5, 3, 2, OUTLINE)
            px(g, cx - 4, gy - 5, HERO_VISOR)
            px(g, cx + 3, gy - 5, HERO_VISOR)
        elif eyes_open >= 2:
            rect_px(g, cx - 6, gy - 6, 3, 5, OUTLINE)
            rect_px(g, cx + 3, gy - 6, 3, 5, OUTLINE)
            px(g, cx - 5, gy - 5, WHITE)
            px(g, cx + 4, gy - 5, WHITE)
        g = add_outline(g, (24, 62, 98, 210), min_alpha=120)
        s.blit(g, (0, 0))

    for f in range(count):
        t = f / float(max(1, count - 1))
        cell = new_surface(fw, fh)
        cx = 48

        if t < 0.22:
            # 0.00-0.22: Braced defender facing encroaching crimson glare & incoming plasma lance
            u = t / 0.22
            brace_y = 1 if (f % 4 in (1, 2)) else 0
            draw_standing_defender(cell, cx - 2, brace_y)
            cell = add_outline(cell)
            # Encroaching crimson warning glow from the right
            _draw_soft_glow(cell, 90 - int(u * 4), 35, int(12 + u * 10), (255, 48, 82), int(85 + u * 125))
            if u >= 0.48:
                # Crimson plasma lance streaking across from the General toward defender's chest
                beam_u = min(1.0, (u - 0.48) / 0.52)
                tip_x = int(round(95 + ((cx + 6) - 95) * beam_u))
                tip_y = int(round(33 + (44 - 33) * beam_u))
                _draw_pixel_line(cell, 95, 33, tip_x, tip_y, TROOPER_ACC, 5)
                _draw_pixel_line(cell, 95, 33, tip_x, tip_y, WHITE, 2)
                _draw_soft_glow(cell, tip_x, tip_y, int(10 + beam_u * 12), (255, 58, 92), 210)

        elif t < 0.38:
            # 0.22-0.38: Crimson blast impacts with blinding flash and knockback sparks
            u = (t - 0.22) / 0.16
            flash_env = math.sin(u * math.pi)
            _draw_soft_glow(cell, cx, 45, int(26 + flash_env * 16), (255, 48, 82), int(155 + flash_env * 80))
            _draw_soft_glow(cell, cx, 45, int(12 + flash_env * 12), (255, 224, 156), int(145 + flash_env * 90))
            stagger_x = cx - 2 - int(round(u * 6))
            stagger_y = int(round(u * 5))
            draw_standing_defender(cell, stagger_x, stagger_y, tint_hit=(u < 0.72))
            if u < 0.45:
                _draw_pixel_line(cell, 95, 34, stagger_x + 8, 44 + stagger_y, TROOPER_ACC, 4)
                _draw_pixel_line(cell, 95, 34, stagger_x + 8, 44 + stagger_y, WHITE, 1)
            # Expanding knockback sparks & impact rays
            ray_len = 14 + int(u * 24)
            for ang_deg in range(0, 360, 30):
                ang = math.radians(ang_deg + u * 18.0)
                r_inner = int(4 + u * 10)
                x0 = int(cx + math.cos(ang) * r_inner)
                y0 = int(46 + math.sin(ang) * (r_inner * 0.85))
                x1 = int(cx + math.cos(ang) * ray_len)
                y1 = int(46 + math.sin(ang) * (ray_len * 0.88))
                col_r = LAVA_YELLOW if ang_deg % 60 == 0 else TROOPER_ACC
                _draw_pixel_line(cell, x0, y0, x1, y1, col_r, 2 if u < 0.55 else 1)
            if u < 0.65:
                circle_px(cell, cx + 1, 44, max(2.0, 9.0 * (1.0 - u)), WHITE)

        elif t < 0.58:
            # 0.38-0.58: Defender collapses to the deck as smoke and embers settle
            u = (t - 0.38) / 0.20
            if u < 0.45:
                fall_u = u / 0.45
                _draw_soft_glow(cell, cx - 4, int(56 + fall_u * 14), int(26 - fall_u * 6), (220, 42, 68), int(160 * (1.0 - 0.4 * fall_u)))
                drop_y = int(round(fall_u * 16))
                rect_px(cell, cx - 21, 52 + drop_y, 38, 11, HERO_DARK)
                rect_px(cell, cx - 18, 48 + drop_y, 28, 9, HERO_MAIN)
                rect_px(cell, cx - 22, 43 + drop_y, 12, 9, HERO_MAIN)
                rect_px(cell, cx - 18, 46 + drop_y, 8, 3, TROOPER_ACC if fall_u < 0.5 else HERO_VISOR)
                for k in range(6):
                    ang = k * 1.05 + fall_u * 0.6
                    sx = int(cx + math.cos(ang) * (16 + fall_u * 14))
                    sy = int(46 + drop_y * 0.6 + math.sin(ang) * 12 + fall_u * 10)
                    rect_px(cell, sx, sy, 2, 2, LAVA_YELLOW if k % 2 == 0 else LAVA_ORANGE)
            else:
                settle_u = (u - 0.45) / 0.55
                _draw_soft_glow(cell, cx, 72, int(20 - settle_u * 8), (195, 36, 58), int(100 * (1.0 - settle_u)))
                draw_fallen_defender(cell, cx, 74, 1.0)
                # Settling smoke wisps & fading embers
                for k, (ex_b, ey_b) in enumerate(((30, 62), (64, 64), (42, 58), (56, 60), (38, 68))):
                    sy = int(ey_b + settle_u * 9)
                    sx = int(ex_b + math.sin(settle_u * 4.0 + k) * 3)
                    if settle_u < 0.85 or k % 2 == 0:
                        rect_px(cell, sx, sy, 2, 2, LAVA_ORANGE if k % 2 == 0 else (140, 74, 86, 175))
                # Soft dark smoke puff drifting upward
                sm_y = int(66 - settle_u * 14)
                pygame.draw.circle(cell, (58, 62, 82, int(85 * (1.0 - settle_u * 0.6))), (cx - 6, sm_y), 7)
                pygame.draw.circle(cell, (58, 62, 82, int(70 * (1.0 - settle_u * 0.6))), (cx + 8, sm_y + 3), 6)

        elif t < 0.80:
            # 0.58-0.80: Cyan spectral wisps coalesce above fallen body and form Ghost silhouette
            u = (t - 0.58) / 0.22
            draw_fallen_defender(cell, cx, int(74 + u * 3), 1.0 - 0.42 * u)
            if u < 0.28:
                ign_u = u / 0.28
                cy_spark = int(round(69 - ign_u * 7))
                _draw_soft_glow(cell, cx, cy_spark, int(14 + ign_u * 14), (56, 242, 255), int(115 + ign_u * 75))
                circle_px(cell, cx, cy_spark, 3.0 + ign_u * 4.0, GHOST_BODY)
                circle_px(cell, cx, cy_spark, 1.5 + ign_u * 2.0, WHITE)
                for w_i in range(5):
                    ang = ign_u * 2.2 + w_i * (math.tau / 5.0)
                    rad = 18.0 * (1.0 - ign_u * 0.65)
                    wx = int(cx + math.cos(ang) * rad)
                    wy = int(cy_spark + math.sin(ang) * rad * 0.65)
                    _draw_pixel_line(cell, wx, wy, cx, cy_spark, GHOST_BODY, 1)
            else:
                form_u = (u - 0.28) / 0.72
                gy = int(round(62 - form_u * 18))
                scale_r = 0.38 + 0.50 * form_u
                _draw_soft_glow(cell, cx, gy, int(22 + form_u * 12), (56, 242, 255), int(165 + form_u * 25))
                # Rising cyan spectral tether wisps from body to forming Ghost
                for yy in range(gy + 6, 76):
                    frac = 1.0 - (yy - (gy + 6)) / max(1.0, float(76 - (gy + 6)))
                    wt = max(1, int(round(6 * frac)))
                    if _bayer_pass(cx, yy, 0.72):
                        rect_px(cell, cx - wt // 2, yy, wt, 1, GHOST_EDGE)
                for w_i in range(4):
                    wx_off = int(math.sin(form_u * 5.0 + w_i * 1.6) * (12 * (1.0 - form_u * 0.45)))
                    _draw_pixel_line(cell, cx + wx_off, 73, cx + wx_off // 2, gy + 4, GHOST_BODY, 1)
                eyes_stage = 1 if form_u > 0.75 else 0
                ring = int(10 + form_u * 10) if form_u > 0.45 else 0
                draw_ghost_rising(cell, cx, gy, scale_r, eyes_open=eyes_stage, ring_r=ring)

        else:
            # 0.80-1.00: Luminous Ghost rises upward, eyes open brightly, hovers steadily
            u = (t - 0.80) / 0.20
            ease_rise = 1.0 - (1.0 - min(1.0, u * 1.45)) ** 2
            hover = math.sin(u * math.tau * 1.5) * 1.6
            gy = int(round(44.0 - 10.0 * ease_rise + hover))
            scale_r = 0.88 + 0.12 * min(1.0, u * 1.6)
            draw_fallen_defender(cell, cx, 78, max(0.16, 0.58 - 0.42 * u))
            _draw_soft_glow(cell, cx, gy, int(34 + u * 6), (56, 242, 255), int(190 + u * 20))
            eyes_stage = 1 if u < 0.22 else 2
            ring_r = int(round(20 + u * 7))
            draw_ghost_rising(cell, cx, gy, scale_r, eyes_open=eyes_stage, ring_r=ring_r)
            # Orbiting luminous spectral motes rising around the awakened Ghost
            for m_i in range(7):
                ang = u * 2.4 + m_i * (math.tau / 7.0)
                rad_x = 22 + (m_i % 3) * 5
                rad_y = 16 + (m_i % 2) * 8
                ex = int(cx + math.cos(ang) * rad_x)
                ey = int(gy + math.sin(ang) * rad_y - u * 4)
                rect_px(cell, ex, ey, 2, 2, WHITE if (m_i + f) % 3 == 0 else HERO_VISOR)

        _blit_cutscene_frame(sheet, cell, f, fw, fh, cols)

    return sheet


def build_cutscene_sanctuary_reveal() -> pygame.Surface:
    """360x180 wide atmospheric Sanctuary Lobby showing the 4 dormant vessel pods waking up."""
    w, h = 360, 180
    surf = new_surface(w, h)

    # 1. Dim Sanctuary chamber backdrop (dark-slate ceiling, bulkhead walls, perspective floor)
    for y in range(44):
        c = (14 + y // 4, 18 + y // 4, 30 + y // 3, 255)
        rect_px(surf, 0, y, w, 1, c)
    for y in range(44, 110):
        t = (y - 44) / 66.0
        c = (int(26 + 14 * t), int(30 + 16 * t), int(46 + 18 * t), 255)
        rect_px(surf, 0, y, w, 1, c)
    for y in range(110, h):
        t = (y - 110) / 70.0
        c = (int(30 + 16 * t), int(34 + 16 * t), int(50 + 20 * t), 255)
        rect_px(surf, 0, y, w, 1, c)

    # Wall paneling ribs
    for wx in range(16, w, 46):
        rect_px(surf, wx, 24, 10, 86, WALL_FRONT_DK)
        rect_px(surf, wx + 1, 24, 3, 86, WALL_FRONT)

    # Floor perspective tiles
    for yr in (122, 136, 154, 172):
        rect_px(surf, 0, yr, w, 1, LOBBY_FLOOR_DK)
    for lx in range(-30, w + 60, 40):
        _draw_pixel_line(surf, lx, 110, int(lx + (lx - 180) * 0.6), h - 1, LOBBY_FLOOR_DK, 1)

    # Central Royal Crimson-and-Gold Carpet Runner leading to Sector Portal!
    carpet_pts = [(154, 110), (206, 110), (234, 180), (126, 180)]
    pygame.draw.polygon(surf, RUG_GOLD, carpet_pts)
    carpet_in = [(158, 110), (202, 110), (226, 180), (134, 180)]
    pygame.draw.polygon(surf, RUG_MAIN, carpet_in)
    carpet_core = [(164, 110), (196, 110), (216, 180), (144, 180)]
    pygame.draw.polygon(surf, RUG_DARK, carpet_core)

    # 2. Central Dormant Sector Portal Archway at back center (x=148..212, y=38..110)
    _draw_soft_glow(surf, 180, 76, 46, (56, 224, 255), 85)
    rect_px(surf, 148, 38, 64, 72, OUTLINE)
    rect_px(surf, 150, 40, 60, 70, WALL_TOP)
    rect_px(surf, 156, 48, 48, 62, (16, 24, 42, 255))
    # Swirling faint cyan portal energy core
    for r_ring, col_r in ((20, HERO_DARK), (14, HERO_MAIN), (8, HERO_VISOR)):
        pygame.draw.ellipse(surf, col_r, (180 - r_ring, 80 - int(r_ring * 1.2), r_ring * 2, int(r_ring * 2.4)), 2)
    # Archway rune stones
    for rx, ry in ((152, 54), (152, 74), (152, 94), (204, 54), (204, 74), (204, 94)):
        rect_px(surf, rx, ry, 4, 4, HERO_VISOR)

    # 3. Four Futuristic Tactical Vessel Cryo/Stasis Pods waking up (Harold, MJ, Bai, Dale)
    pods = [
        (52, 116, HAROLD_EYE, HAROLD_JACKET, "harold"),
        (112, 112, MJ_EYE, MJ_HOODIE, "mj"),
        (248, 112, BAI_EYE, BAI_VEST, "bai"),
        (308, 116, DALE_EYE, DALE_COAT, "dale"),
    ]
    for px_c, base_y, accent, outfit, _cid in pods:
        # Vertical holographic awakening light shaft
        for yy in range(28, base_y + 10):
            t = 1.0 - abs(yy - (base_y - 24)) / 65.0
            a_col = (accent[0], accent[1], accent[2], max(8, int(46 * max(0.0, t))))
            for xx in range(px_c - 15, px_c + 16):
                _blend_px(surf, xx, yy, a_col)

        # Heavy metallic stasis pod base & top cap
        rect_px(surf, px_c - 18, base_y - 4, 36, 10, OUTLINE)
        rect_px(surf, px_c - 17, base_y - 3, 34, 8, WALL_FRONT)
        rect_px(surf, px_c - 15, base_y - 3, 30, 2, WALL_TOP_HI)
        rect_px(surf, px_c - 12, base_y, 24, 2, accent)  # glowing floor status strip

        rect_px(surf, px_c - 18, base_y - 54, 36, 8, OUTLINE)
        rect_px(surf, px_c - 17, base_y - 53, 34, 6, WALL_TOP)
        rect_px(surf, px_c - 10, base_y - 51, 20, 2, accent)

        # Frosted glass stasis cylinder body
        rect_px(surf, px_c - 14, base_y - 46, 28, 42, (20, 28, 44, 220))
        rect_px(surf, px_c - 14, base_y - 46, 2, 42, (120, 178, 215, 145))
        rect_px(surf, px_c + 12, base_y - 46, 2, 42, (90, 130, 168, 120))

        # Dormant vessel silhouette standing inside the stasis pod!
        rect_px(surf, px_c - 5, base_y - 16, 4, 11, (28, 32, 46, 255))
        rect_px(surf, px_c + 1, base_y - 16, 4, 11, (28, 32, 46, 255))
        rect_px(surf, px_c - 7, base_y - 29, 14, 14, outfit)
        rect_px(surf, px_c - 5, base_y - 39, 10, 10, SKIN_SHADE)
        rect_px(surf, px_c - 6, base_y - 41, 12, 4, OUTLINE)
        # Faint awakening eye flicker
        px(surf, px_c - 2, base_y - 35, accent)
        px(surf, px_c + 2, base_y - 35, accent)
        _draw_soft_glow(surf, px_c, base_y - 24, 24, accent[:3], 68)

        # Power conduit glowing from pod along floor toward center carpet
        _draw_pixel_line(surf, px_c, base_y + 6, 180 + (-26 if px_c < 180 else 26), base_y + 12, accent, 1)

    # 4. Luminous Cyan Ghost drifting into the Sanctuary foreground center
    gx, gy = 180, 142
    _draw_soft_glow(surf, gx, gy, 24, (56, 242, 255), 140)
    circle_px(surf, gx, gy - 4, 7.5, GHOST_EDGE)
    circle_px(surf, gx, gy - 4, 5.8, GHOST_BODY)
    circle_px(surf, gx, gy - 5, 3.8, GHOST_CORE)
    rect_px(surf, gx - 6, gy - 2, 12, 8, GHOST_BODY)
    for ox in (-5, -1, 3):
        rect_px(surf, gx + ox, gy + 6, 2, 3, GHOST_TAIL)
    px(surf, gx - 2, gy - 5, OUTLINE)
    px(surf, gx + 2, gy - 5, OUTLINE)

    return surf


def build_smoke_plume(variant: int) -> pygame.Surface:
    """96x64 multi-tone dithered volumetric pixel-art smoke cloud with crimson/amber rim."""
    w, h = 96, 64
    surf = new_surface(w, h)
    # 3 distinct organic multi-lobe volumetric smoke silhouettes
    lobe_sets = [
        [(28, 36, 22), (46, 28, 25), (66, 36, 21), (38, 44, 18), (58, 44, 17)],
        [(24, 34, 19), (42, 30, 24), (62, 26, 22), (72, 38, 18), (48, 44, 20)],
        [(30, 30, 20), (50, 34, 26), (70, 32, 19), (36, 44, 19), (60, 45, 18)],
    ]
    lobes = lobe_sets[variant % len(lobe_sets)]

    for y in range(h):
        for x in range(w):
            # Smooth metaball-style density field across lobes
            density = 0.0
            for lx, ly, lr in lobes:
                d = math.hypot((x - lx) * 0.92, (y - ly) * 1.12)
                if d < lr:
                    t = 1.0 - (d / lr)
                    density += t * t * 1.35
            if density <= 0.14:
                continue

            # Quantized volumetric pixel-art shading with Bayer dithered feathering
            norm_y = y / float(h)
            edge_ratio = min(1.0, (density - 0.14) / 0.48)
            if not _bayer_pass(x, y, edge_ratio):
                continue

            if density > 1.05:
                # Deep charcoal volumetric core
                col = (22, 24, 34, 205)
            elif density > 0.65:
                # Mid slate smoke volume, warmer lower belly
                if norm_y > 0.64 and _bayer_pass(x, y, 0.55):
                    col = (94, 42, 56, 178)  # subtle crimson arena rim bounce
                elif norm_y < 0.38:
                    col = (68, 76, 98, 175)  # upper billow highlight
                else:
                    col = (44, 50, 68, 185)
            else:
                # Outer translucent wisp edge with faint crimson/amber backlit rim
                if norm_y > 0.62:
                    col = (146, 54, 64, 118) if variant != 1 else (168, 96, 52, 115)
                elif norm_y < 0.36:
                    col = (84, 92, 118, 112)
                else:
                    col = (54, 60, 82, 128)
            surf.set_at((x, y), col)

    return surf


def build_chat_bubble_panel() -> pygame.Surface:
    """48x48 9-sliceable crisp 16-bit beveled speech bubble panel."""
    s = 48
    surf = new_surface(s, s)
    # Outer dark outline (rounded 2px chamfer corners)
    for y in range(s):
        for x in range(s):
            if (x in (0, s - 1) and y in (0, 1, s - 2, s - 1)) or (y in (0, s - 1) and x in (0, 1, s - 2, s - 1)):
                continue
            if x in (0, 1, s - 2, s - 1) or y in (0, 1, s - 2, s - 1):
                surf.set_at((x, y), OUTLINE)
            elif x == 2 or y == 2:
                surf.set_at((x, y), (118, 134, 174, 255))  # crisp top-left inner bevel
            elif x == s - 3 or y == s - 3:
                surf.set_at((x, y), (14, 18, 28, 255))     # bottom-right shadow bevel
            elif x == 3 or y == 3:
                surf.set_at((x, y), (66, 78, 110, 245))
            else:
                surf.set_at((x, y), (20, 24, 38, 240))
    # Subtle metallic corner rivets
    for rx, ry in ((5, 5), (s - 6, 5), (5, s - 6), (s - 6, s - 6)):
        px(surf, rx, ry, (158, 174, 212, 255))
    return surf


def build_chat_bubble_tail() -> pygame.Surface:
    """16x12 crisp dark-outlined beveled downward pointer tail for speech bubbles."""
    surf = new_surface(16, 12)
    for y in range(11):
        half = max(0, 7 - int(y * 0.72))
        x0 = 7 - half
        x1 = 8 + half
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y >= 9:
                col = OUTLINE
            elif x == x0 + 1:
                col = (118, 134, 174, 255)
            elif x == x1 - 1:
                col = (14, 18, 28, 255)
            else:
                col = (20, 24, 38, 240)
            px(surf, x, y, col)
    px(surf, 7, 11, OUTLINE)
    px(surf, 8, 11, OUTLINE)
    return surf


def build_boss_aura_flare() -> pygame.Surface:
    """96x96 dramatic layered crimson/gold energy surge & mask-glint flare."""
    s = 96
    surf = new_surface(s, s)
    cx, cy = (s - 1) * 0.5, (s - 1) * 0.5

    # 1. Layered crimson-to-gold radial surge rings
    for y in range(s):
        dy = y - cy
        for x in range(s):
            dx = x - cx
            d = math.hypot(dx, dy)
            if d > 44.0:
                continue
            ang = math.atan2(dy, dx)
            wave_r = 38.0 + math.sin(ang * 8.0) * 4.5 + math.cos(ang * 4.0) * 2.5
            if d < wave_r:
                t = 1.0 - (d / wave_r)
                if t > 0.65:
                    col = (255, 224, 120, int(195 * t))
                elif t > 0.35:
                    col = (255, 78, 86, int(165 * t))
                elif _bayer_pass(x, y, t * 2.4):
                    col = (210, 28, 68, int(140 * t))
                else:
                    continue
                _blend_px(surf, x, y, col)

    # 2. Sharp 4-point & diagonal golden-white star glint beams
    for length, width, col in (
        (42, 3, (255, 72, 92, 180)),
        (36, 2, (255, 202, 56, 225)),
        (26, 1, WHITE),
    ):
        _draw_pixel_line(surf, int(cx - length), int(cy), int(cx + length), int(cy), col, width)
        _draw_pixel_line(surf, int(cx), int(cy - length), int(cx), int(cy + length), col, width)
    for dlen, col in ((24, (255, 176, 32, 185)), (16, WHITE)):
        _draw_pixel_line(surf, int(cx - dlen), int(cy - dlen), int(cx + dlen), int(cy + dlen), col, 1)
        _draw_pixel_line(surf, int(cx - dlen), int(cy + dlen), int(cx + dlen), int(cy - dlen), col, 1)

    circle_px(surf, cx, cy, 5.0, (255, 228, 145, 240))
    circle_px(surf, cx, cy, 2.5, WHITE)
    return surf


def build_vessel_indicator_arrow() -> pygame.Surface:
    """16x16 crisp glowing cyan/gold downward bouncing chevron pointer."""
    surf = new_surface(16, 16)
    _draw_soft_glow(surf, 7.5, 8.0, 7.5, (56, 242, 255), 105)
    body = new_surface(16, 16)
    # Downward chevron / pointer arrow
    rect_px(body, 6, 2, 4, 5, GUARD_ACC)
    rect_px(body, 7, 2, 2, 5, WHITE)
    for row_i in range(6):
        hw = 5 - row_i
        y = 7 + row_i
        rect_px(body, 7 - hw, y, hw * 2 + 2, 1, GUARD_ACC)
        if hw >= 2:
            rect_px(body, 7 - (hw - 2), y, (hw - 2) * 2 + 2, 1, HERO_VISOR)
        if hw >= 3:
            rect_px(body, 7, y, 2, 1, WHITE)
    body = add_outline(body, OUTLINE, min_alpha=180)
    surf.blit(body, (0, 0))
    return surf


def build_ground_shadow(width: int, height: int) -> pygame.Surface:
    """Multi-ring soft elliptical contact shadow with dense dark core & dithered penumbra."""
    surf = new_surface(width, height)
    cx = (width - 1) * 0.5
    cy = (height - 1) * 0.5
    rx = max(1.0, width * 0.47)
    ry = max(1.0, height * 0.45)

    for y in range(height):
        ny = (y - cy) / ry
        for x in range(width):
            nx = (x - cx) / rx
            d = math.hypot(nx, ny)
            if d > 1.0:
                continue
            if d < 0.48:
                alpha = 188
            elif d < 0.72:
                alpha = 132
            elif d < 0.88:
                alpha = 74 if _bayer_pass(x, y, 0.82) else 46
            else:
                fade = max(0.0, (1.0 - d) / 0.12)
                alpha = int(44 * fade) if _bayer_pass(x, y, fade) else 0
            if alpha > 0:
                surf.set_at((x, y), (8, 10, 18, alpha))
    return surf


# ---------------------------------------------------------------------------
# 15. True 10-Frame Animated Cutscene, Vessel Close-Up, Ending & VFX Sheets
#     (Every sheet has 10 distinct animated frames — ZERO static slideshows!)
# ---------------------------------------------------------------------------
def _draw_mini_vessel_portrait(
    surf: pygame.Surface,
    char_id: str,
    cx: int,
    cy: int,
    eyes_lit: bool,
    scale: int = 1,
    arm_raise: int = 0,
    holding_mask: bool = False,
) -> None:
    """Draw a high-detail pixel-art close-up / full bust of Harold, MJ, Bai, or Dale."""
    # Draw onto a clean 48x58 bust surface, outline, then blit scaled at (cx, cy)
    bw, bh = 52, 62
    bust = new_surface(bw, bh)
    bx = 26

    if char_id == "harold":
        skin, skin_sh, skin_hi = SKIN_MAIN, SKIN_SHADE, SKIN_HI
        jacket, jacket_lt, jacket_dk = HAROLD_JACKET, HAROLD_JACKET_LT, HAROLD_JACKET_DK
        eye_col = HAROLD_EYE
        accent = GUARD_ACC
    elif char_id == "mj":
        skin, skin_sh, skin_hi = SKIN_MAIN, SKIN_SHADE, SKIN_HI
        jacket, jacket_lt, jacket_dk = MJ_HOODIE, MJ_HOODIE_LT, MJ_HOODIE_DK
        eye_col = MJ_EYE
        accent = MJ_TRIM
    elif char_id == "bai":
        skin, skin_sh, skin_hi = SKIN_MAIN, SKIN_SHADE, SKIN_HI
        jacket, jacket_lt, jacket_dk = BAI_VEST, BAI_VEST_LT, BAI_VEST_DK
        eye_col = BAI_EYE
        accent = LAVA_ORANGE
    else:  # dale
        skin, skin_sh, skin_hi = (224, 214, 228, 255), (178, 168, 188, 255), (242, 236, 248, 255)
        jacket, jacket_lt, jacket_dk = DALE_COAT, DALE_COAT_LT, DALE_COAT_DK
        eye_col = DALE_EYE
        accent = DALE_TRIM

    # Shoulders & Torso (y=32..60)
    rect_px(bust, bx - 16, 34, 32, 26, jacket)
    rect_px(bust, bx - 14, 32, 28, 5, jacket_lt)
    rect_px(bust, bx - 16, 52, 32, 8, jacket_dk)
    # Arms
    rect_px(bust, bx - 20, 36, 5, 20, jacket_dk)
    if arm_raise > 0:
        rect_px(bust, bx + 15, 24 - arm_raise, 6, 18 + arm_raise, jacket)
        rect_px(bust, bx + 15, 20 - arm_raise, 6, 5, skin)
    else:
        rect_px(bust, bx + 15, 36, 5, 20, jacket_dk)

    # Signature character outfit details
    if char_id == "harold":
        # Olive military tactical vest, inner charcoal armor plate, gold trim & brass rank badge
        rect_px(bust, bx - 9, 34, 18, 24, (40, 44, 54, 255))
        rect_px(bust, bx - 7, 37, 14, 7, (54, 60, 74, 255))
        rect_px(bust, bx - 13, 33, 5, 2, GUARD_ACC)   # gold shoulder tab
        rect_px(bust, bx + 8, 33, 5, 2, GUARD_ACC)
        rect_px(bust, bx + 4, 39, 4, 4, GUARD_ACC)    # brass chest badge
        px(bust, bx + 5, 40, WHITE)
        rect_px(bust, bx - 10, 49, 20, 3, (28, 30, 38, 255))
        rect_px(bust, bx - 2, 49, 4, 3, GUARD_ACC)
    elif char_id == "mj":
        # Sleek blue/teal streetwear jacket over crisp white shirt + cyan tie/zip accent
        rect_px(bust, bx - 7, 33, 14, 25, WHITE)
        rect_px(bust, bx - 7, 50, 14, 8, (198, 212, 228, 255))
        rect_px(bust, bx - 2, 34, 4, 18, MJ_HOODIE_DK)  # crisp tie
        rect_px(bust, bx - 1, 35, 2, 16, MJ_TRIM)
        rect_px(bust, bx - 11, 34, 4, 24, MJ_HOODIE_LT)
        rect_px(bust, bx + 7, 34, 4, 24, MJ_HOODIE_LT)
        rect_px(bust, bx - 14, 40, 3, 2, MJ_TRIM)
        rect_px(bust, bx + 11, 40, 3, 2, MJ_TRIM)
    elif char_id == "bai":
        # Heavy crimson-and-dark brawler jacket over dark tactical tee + fiery collar accents
        rect_px(bust, bx - 7, 34, 14, 24, (32, 34, 44, 255))
        rect_px(bust, bx - 15, 34, 8, 24, BAI_VEST)
        rect_px(bust, bx + 7, 34, 8, 24, BAI_VEST)
        rect_px(bust, bx - 14, 35, 3, 20, BAI_VEST_LT)
        rect_px(bust, bx + 11, 35, 3, 20, BAI_VEST_LT)
        rect_px(bust, bx - 10, 52, 20, 3, BAI_DENIM_DK)
        rect_px(bust, bx - 2, 52, 4, 3, LAVA_YELLOW)
    else:  # dale
        # Dark violet/black hooded high-collar stealth cloak + neon-violet seams
        rect_px(bust, bx - 18, 30, 36, 8, DALE_COAT_DK)
        rect_px(bust, bx - 16, 32, 32, 4, (58, 44, 84, 255))
        rect_px(bust, bx - 8, 35, 16, 24, (22, 20, 34, 255))
        rect_px(bust, bx - 1, 35, 2, 24, DALE_TRIM)
        rect_px(bust, bx - 10, 42, 4, 2, DALE_TRIM)
        rect_px(bust, bx + 6, 42, 4, 2, DALE_TRIM)

    # Neck & Head (x=bx-10..bx+10, y=8..32)
    rect_px(bust, bx - 4, 28, 8, 6, skin_sh)
    rect_px(bust, bx - 9, 12, 18, 17, skin)
    rect_px(bust, bx - 8, 26, 16, 3, skin_sh)
    rect_px(bust, bx - 7, 14, 5, 4, skin_hi)

    # Character-specific Headgear / Hairstyles (matching in-game sprites!)
    if char_id == "harold":
        rect_px(bust, bx - 10, 7, 20, 7, HAROLD_HAIR)
        rect_px(bust, bx - 11, 10, 3, 9, HAROLD_HAIR)
        rect_px(bust, bx + 8, 10, 3, 7, HAROLD_HAIR)
        rect_px(bust, bx - 6, 8, 9, 2, HAROLD_HAIR_HI)
        rect_px(bust, bx - 4, 24, 8, 2, skin_sh)  # determined mouth
    elif char_id == "mj":
        rect_px(bust, bx - 10, 7, 20, 6, MJ_HAIR)
        rect_px(bust, bx - 11, 10, 4, 10, MJ_HAIR)
        rect_px(bust, bx + 7, 10, 4, 9, MJ_HAIR)
        rect_px(bust, bx - 6, 8, 10, 2, MJ_HAIR_HI)
        px(bust, bx + 3, 13, MJ_HAIR)
        px(bust, bx + 5, 14, MJ_HAIR_HI)
        rect_px(bust, bx - 3, 24, 6, 1, skin_sh)
    elif char_id == "bai":
        # Signature Bright RED CAP / visor brim + spiky dark hair peeking beneath!
        rect_px(bust, bx - 10, 6, 20, 7, BAI_VEST)
        rect_px(bust, bx - 8, 5, 16, 3, BAI_VEST_LT)
        rect_px(bust, bx - 12, 11, 24, 3, BAI_VEST_DK)  # cap brim
        rect_px(bust, bx - 11, 11, 22, 1, BAI_VEST_LT)
        rect_px(bust, bx - 2, 7, 4, 3, LAVA_YELLOW)     # cap emblem
        rect_px(bust, bx - 10, 14, 2, 5, BAI_HAIR)
        rect_px(bust, bx + 8, 14, 2, 5, BAI_HAIR)
        rect_px(bust, bx - 4, 24, 8, 2, skin_sh)
    else:  # dale
        # Dark violet-black stealth hood enveloping head + sleek half-mask over chin!
        rect_px(bust, bx - 13, 5, 26, 24, DALE_COAT_DK)
        rect_px(bust, bx - 11, 4, 22, 4, (64, 48, 92, 255))
        rect_px(bust, bx - 12, 7, 2, 20, DALE_TRIM)
        rect_px(bust, bx + 10, 7, 2, 20, DALE_TRIM)
        # Pale face peeking inside hood
        rect_px(bust, bx - 8, 12, 16, 13, skin)
        rect_px(bust, bx - 7, 11, 14, 3, DALE_HAIR)
        # Stealth half-mask covering mouth/jaw
        rect_px(bust, bx - 8, 22, 16, 7, (28, 24, 42, 255))
        rect_px(bust, bx - 5, 24, 10, 2, (56, 44, 78, 255))

    # Eyes (dormant closed -> flickering online bright neon!)
    if not eyes_lit:
        rect_px(bust, bx - 6, 18, 4, 1, EYE_DORMANT)
        rect_px(bust, bx + 2, 18, 4, 1, EYE_DORMANT)
    else:
        rect_px(bust, bx - 6, 17, 4, 3, eye_col)
        rect_px(bust, bx + 2, 17, 4, 3, eye_col)
        px(bust, bx - 4, 17, WHITE)
        px(bust, bx + 4, 17, WHITE)

    # Optional glowing Jared's Mask held in raised hand for Victory Endings!
    if holding_mask:
        mx, my = bx + 18, 12 - arm_raise
        rect_px(bust, mx - 5, my - 5, 10, 10, OUTLINE)
        rect_px(bust, mx - 4, my - 4, 8, 8, GUARD_ACC)
        rect_px(bust, mx - 3, my - 3, 6, 2, LAVA_YELLOW)
        px(bust, mx - 2, my - 1, TROOPER_ACC)
        px(bust, mx + 2, my - 1, TROOPER_ACC)

    bust = add_outline(bust, OUTLINE, min_alpha=140)
    if scale > 1:
        bust = pygame.transform.scale(bust, (bw * scale, bh * scale))
    surf.blit(bust, bust.get_rect(center=(cx, cy)))


def build_cutscene_space_sheet(num_frames: int = 45, cols: int = 10) -> pygame.Surface:
    """Packed 10-column grid of 240x116 frames: Starship under Jaredian ambush (t = 0.0 -> 1.0)."""
    fw, fh = 240, 116
    count = max(24, int(num_frames))
    sheet = _create_cutscene_grid(fw, fh, count, cols)

    # Pre-bake deep space gradient base once
    base = new_surface(fw, fh)
    for y in range(fh):
        t_y = y / float(fh)
        pygame.draw.line(base, (int(8 + 10 * t_y), int(10 + 12 * t_y), int(22 + 20 * t_y), 255), (0, y), (fw - 1, y))
    rng = random.Random(5011)
    stars = [(rng.randint(0, fw - 1), rng.randint(2, fh - 3), rng.randint(1, 3), rng.random()) for _ in range(95)]

    for f in range(count):
        t = f / float(max(1, count - 1))
        cell = base.copy()
        # 1. Steadily scrolling & twinkling starfield
        for sx, sy, spd, ph in stars:
            x = int(round(sx - t * spd * 42.0)) % fw
            tw = ((f // 2) + int(ph * 10)) % 3 != 0
            col = (210, 240, 255, 255) if (spd == 3 and tw) else ((155, 178, 215, 255) if tw else (82, 96, 130, 255))
            px(cell, x, sy, col)
            if spd == 3 and tw:
                px(cell, (x + 1) % fw, sy, (120, 185, 230, 255))

        # Subtle crimson warp glow top-right intensifying steadily as Jaredian warships close in
        warp_r = int(round(24 + t * 28))
        warp_x = int(round(208 - t * 22))
        pygame.draw.circle(cell, (140, 22, 46, min(140, int(48 + t * 65))), (warp_x, 26), warp_r)
        pygame.draw.circle(cell, (220, 42, 72, min(120, int(38 + t * 48))), (warp_x, 26), max(4, warp_r // 2))

        # 2. Sanctuary Dreadnought gliding with smoothly pulsing cyan ion thrusters
        ship_x = int(round(16 + t * 6.0))
        ship_y = 58 + int(round(math.sin(t * math.tau * 2.5) * 1.5))
        plume_len = int(round(16 + (math.sin(t * math.tau * 5.5) + 1.0) * 5.5))
        for ty_off in (-9, 0, 9):
            ty = ship_y + ty_off
            pygame.draw.polygon(cell, (38, 128, 224, 180), [
                (ship_x + 4, ty - 3), (ship_x - plume_len, ty), (ship_x + 4, ty + 3)
            ])
            pygame.draw.polygon(cell, HERO_VISOR, [
                (ship_x + 5, ty - 2), (ship_x - plume_len // 2, ty), (ship_x + 5, ty + 2)
            ])
            rect_px(cell, ship_x + 1, ty - 1, 5, 2, WHITE)

        # Main armored starship hull
        hull = [
            (ship_x + 8, ship_y - 12), (ship_x + 34, ship_y - 17), (ship_x + 86, ship_y - 15),
            (ship_x + 126, ship_y - 4), (ship_x + 138, ship_y + 2), (ship_x + 122, ship_y + 11),
            (ship_x + 76, ship_y + 16), (ship_x + 26, ship_y + 15), (ship_x + 8, ship_y + 10),
        ]
        pygame.draw.polygon(cell, OUTLINE, [(x - 1, y - 1) for x, y in hull])
        pygame.draw.polygon(cell, WALL_FRONT, hull)
        pygame.draw.polygon(cell, WALL_TOP, [
            (ship_x + 10, ship_y - 11), (ship_x + 34, ship_y - 16),
            (ship_x + 86, ship_y - 14), (ship_x + 122, ship_y - 4), (ship_x + 20, ship_y - 1),
        ])
        # Bridge tower + glowing viewport
        rect_px(cell, ship_x + 28, ship_y - 28, 28, 12, OUTLINE)
        rect_px(cell, ship_x + 29, ship_y - 27, 26, 10, WALL_TOP)
        rect_px(cell, ship_x + 34, ship_y - 33, 15, 6, WALL_TOP_HI)
        rect_px(cell, ship_x + 41, ship_y - 31, 7, 2, HERO_VISOR)
        # Cyan stripe & 4 pod status windows
        rect_px(cell, ship_x + 20, ship_y + 1, 96, 2, HERO_VISOR)
        for idx, c_v in enumerate((HAROLD_EYE, MJ_EYE, BAI_EYE, DALE_EYE)):
            rect_px(cell, ship_x + 56 + idx * 6, ship_y - 4, 4, 2, c_v)
        for wx in range(ship_x + 22, ship_x + 112, 8):
            rect_px(cell, wx, ship_y + 6, 3, 2, GUARD_ACC if (wx + (f // 2)) % 16 == 0 else HERO_VISOR)

        # 3. Advancing Jaredian Dreadnought Fleet closing in steadily from right
        adv = int(round(t * 24.0))
        ships = [
            (188 - adv, 20, 0.72),
            (208 - adv, 34, 1.05),
            (226 - adv, 52, 0.68),
        ]
        for jx, jy, sc in ships:
            pts = [
                (jx - int(22 * sc), jy + 2), (jx - int(8 * sc), jy - int(6 * sc)),
                (jx + int(14 * sc), jy - int(7 * sc)), (jx + int(22 * sc), jy),
                (jx + int(16 * sc), jy + int(6 * sc)), (jx - int(14 * sc), jy + int(5 * sc)),
            ]
            pygame.draw.polygon(cell, OUTLINE, pts)
            pygame.draw.polygon(cell, (44, 30, 52, 255), [(int(jx + (x - jx) * 0.88), int(jy + (y - jy) * 0.82)) for x, y in pts])
            rect_px(cell, jx - int(6 * sc), jy - 1, max(3, int(9 * sc)), 2, TROOPER_ACC)
            rect_px(cell, jx + int(16 * sc), jy - 1, 3, 2, TROOPER_ACC if f % 2 == 0 else LAVA_YELLOW)

        # 4. Crimson beams: charge (0.0-0.24) -> fire & strike (0.24-0.40) -> explosions & debris (0.32-1.0)
        src1 = (208 - adv - 22, 35)
        src2 = (188 - adv - 15, 22)
        hit1 = (ship_x + 96, ship_y - 10)
        hit2 = (ship_x + 74, ship_y - 14)
        hit3 = (ship_x + 110, ship_y - 4)

        if t < 0.24:
            u = t / 0.24
            r_c = max(2, int(round(2 + u * 6)))
            pygame.draw.circle(cell, TROOPER_ACC, src1, r_c)
            pygame.draw.circle(cell, WHITE, src1, max(1, r_c // 2))
            pygame.draw.circle(cell, TROOPER_ACC, src2, max(2, r_c - 1))
        else:
            b1_u = min(1.0, (t - 0.24) / 0.08)
            end1 = (
                int(round(src1[0] + (hit1[0] - src1[0]) * b1_u)),
                int(round(src1[1] + (hit1[1] - src1[1]) * b1_u)),
            )
            beam_t = 4 if t < 0.72 else (3 if f % 2 == 0 else 2)
            pygame.draw.line(cell, (220, 28, 60, 175), src1, end1, beam_t + 2)
            pygame.draw.line(cell, TROOPER_ACC, src1, end1, beam_t)
            pygame.draw.line(cell, WHITE, src1, end1, 1)

            if t >= 0.36:
                b2_u = min(1.0, (t - 0.36) / 0.08)
                end2 = (
                    int(round(src2[0] + (hit2[0] - src2[0]) * b2_u)),
                    int(round(src2[1] + (hit2[1] - src2[1]) * b2_u)),
                )
                pygame.draw.line(cell, (220, 28, 60, 175), src2, end2, beam_t + 1)
                pygame.draw.line(cell, TROOPER_ACC, src2, end2, max(1, beam_t - 1))
                pygame.draw.line(cell, WHITE, src2, end2, 1)

            # Expanding pixel explosions & scattering hull debris through t = 1.0!
            bursts = [
                (hit1[0], hit1[1], (t - 0.31) / 0.69),
                (hit2[0], hit2[1], (t - 0.43) / 0.57),
                (hit3[0], hit3[1], (t - 0.62) / 0.38),
            ]
            for b_idx, (hx, hy, bu) in enumerate(bursts):
                if bu <= 0.0:
                    continue
                bu_c = min(1.0, bu)
                pulse_r = math.sin(bu_c * math.pi * 2.5 + b_idx) * 2.0
                rad = max(3, min(15, int(round(3 + bu_c * 11 + pulse_r))))
                pygame.draw.circle(cell, LAVA_RED, (hx, hy), rad)
                pygame.draw.circle(cell, LAVA_ORANGE, (hx, hy), max(2, rad - 3))
                pygame.draw.circle(cell, LAVA_YELLOW if (f + b_idx) % 2 == 0 else WHITE, (hx, hy), max(1, rad // 2))
                for k in range(7):
                    ang = k * (math.tau / 7.0) + b_idx * 0.7 + bu_c * 1.4
                    dist = 4.0 + bu_c * 24.0 + (k % 3) * 3.0
                    dx_p = int(round(hx + math.cos(ang) * dist))
                    dy_p = int(round(hy + math.sin(ang) * dist))
                    px(cell, dx_p, dy_p, LAVA_YELLOW if k % 2 == 0 else TROOPER_ACC)
                    if k % 3 == 0:
                        px(cell, dx_p + 1, dy_p, WALL_TOP)

        _blit_cutscene_frame(sheet, cell, f, fw, fh, cols)
    return sheet


def build_cutscene_breach_sheet(num_frames: int = 42, cols: int = 10) -> pygame.Surface:
    """Packed 10-column grid of 240x116 frames: Corridor breach, strobes, troopers & General (t = 0.0 -> 1.0)."""
    fw, fh = 240, 116
    count = max(24, int(num_frames))
    sheet = _create_cutscene_grid(fw, fh, count, cols)

    # Pre-bake sci-fi metal corridor static structure once
    base = new_surface(fw, fh)
    rect_px(base, 0, 0, fw, 30, (16, 20, 32, 255))
    rect_px(base, 0, 30, fw, 46, (34, 40, 58, 255))
    rect_px(base, 0, 76, fw, 40, FLOOR_BASE)
    for yr in (84, 94, 106):
        rect_px(base, 0, yr, fw, 1, FLOOR_DARK)
    for lx in range(-20, fw + 40, 32):
        pygame.draw.line(base, FLOOR_DARK, (lx, 76), (int(lx + (lx - 120) * 0.6), fh - 1), 1)
    # Hazard deck stripe
    rect_px(base, 0, 75, fw, 3, OUTLINE)
    for hx in range(0, fw, 10):
        rect_px(base, hx, 76, 5, 1, GUARD_ACC)
    # Ribbed metallic bulkheads
    for bx in (12, 64, 116, 214):
        rect_px(base, bx, 6, 12, 70, OUTLINE)
        rect_px(base, bx + 1, 7, 10, 68, WALL_FRONT)
        rect_px(base, bx + 2, 7, 3, 68, WALL_TOP)
    # Cracked cyan bulkhead terminal on left
    rect_px(base, 30, 42, 26, 16, OUTLINE)
    rect_px(base, 32, 44, 22, 12, (16, 28, 44, 255))
    rect_px(base, 34, 46, 14, 2, HERO_VISOR)
    rect_px(base, 34, 50, 10, 2, TROOPER_ACC)
    # Blasted hull breach archway on right
    breach_pts = [(146, 24), (176, 20), (204, 28), (208, 76), (140, 76), (138, 46)]
    pygame.draw.polygon(base, LAVA_RED, breach_pts)
    pygame.draw.polygon(base, (22, 10, 22, 255), [(int(174 + (x - 174) * 0.86), int(50 + (y - 50) * 0.86)) for x, y in breach_pts])

    for f in range(count):
        t = f / float(max(1, count - 1))
        cell = base.copy()
        strobe = (math.sin(t * math.tau * 4.5) + 1.0) * 0.5

        # 1. Steadily pulsing red emergency overhead beacons + crimson light cones
        for lx in (42, 96, 168):
            rect_px(cell, lx - 4, 5, 8, 3, TROOPER_ACC if strobe > 0.35 else (110, 22, 36, 255))
            if strobe > 0.20:
                cone = pygame.Surface((48, 86), pygame.SRCALPHA)
                pygame.draw.polygon(cone, (240, 32, 62, int(56 * strobe)), [(24, 0), (0, 86), (48, 86)])
                cell.blit(cone, (lx - 24, 8))

        # 2. Molten breach rim pulsing + continuously sparking hanging power cable
        rim_col = LAVA_YELLOW if (f // 2) % 2 == 0 else LAVA_ORANGE
        pygame.draw.polygon(cell, rim_col, breach_pts, 2)
        for sp_i in range(6):
            sp_u = (t * 3.2 + sp_i * 0.19) % 1.0
            spx = int(146 - sp_u * 26 + math.sin(sp_i * 2.1) * 6)
            spy = int(34 + sp_i * 7 + sp_u * sp_u * 22)
            px(cell, spx, spy, LAVA_YELLOW if (sp_i + f) % 2 == 0 else LAVA_ORANGE)

        cable_sway = int(round(math.sin(t * math.tau * 2.5) * 4.0))
        pygame.draw.line(cell, OUTLINE, (132, 6), (136 + cable_sway, 34), 2)
        if f % 3 != 0:
            sx, sy = 136 + cable_sway, 35
            for ox, oy in ((-3, 2), (3, 1), (0, 4), (-2, -2)):
                px(cell, sx + ox, sy + oy, HERO_VISOR if f % 2 == 0 else WHITE)

        # 3. Swirling smoke billows rolling left steadily from the breach
        for s_i in range(4):
            smx = 194 - int((t * 175.0 + s_i * 44.0) % 184)
            smy = 62 - (s_i % 2) * 14
            pygame.draw.circle(cell, (46, 42, 62, 135), (smx, smy), 14 + (s_i % 2) * 4)
            pygame.draw.circle(cell, (118, 40, 58, 90), (smx - 4, smy + 4), 10)

        # 4. Marching Jaredian Boarding Troopers advancing left & firing plasma bolts!
        for t_idx, (tx_base, ty_base) in enumerate(((158, 86), (196, 88))):
            tx = int(round(tx_base - t * 34.0))
            step = 1 if ((f // 2) + t_idx) % 2 == 0 else -1
            rect_px(cell, tx - 5, ty_base - 14, 4, 12 + step, (24, 18, 34, 255))
            rect_px(cell, tx + 1, ty_base - 14, 4, 12 - step, (24, 18, 34, 255))
            rect_px(cell, tx - 7, ty_base - 30, 14, 18, (30, 24, 44, 255))
            rect_px(cell, tx - 5, ty_base - 40, 10, 10, (22, 18, 32, 255))
            rect_px(cell, tx - 4, ty_base - 36, 7, 2, TROOPER_ACC)
            bolt_u = (t * 4.0 + t_idx * 0.45) % 1.0
            bx = int(tx - 14 - bolt_u * 116.0)
            if bx > 4:
                rect_px(cell, bx, ty_base - 24, 10, 2, TROOPER_ACC)
                rect_px(cell, bx + 2, ty_base - 24, 5, 1, WHITE)

        # 5. Towering Horned Jaredian General stepping progressively closer to the foreground!
        gx = int(round(180 - t * 44.0))
        gy = int(round(88 + t * 8.0 + math.sin(t * math.tau * 5.0) * 1.3))
        pygame.draw.polygon(cell, (16, 12, 24, 255), [
            (gx - 22, gy - 44), (gx + 22, gy - 44), (gx + 26, gy + 10), (gx - 26, gy + 10)
        ])
        rect_px(cell, gx - 16, gy - 44, 32, 26, (30, 22, 46, 255))
        rect_px(cell, gx - 22, gy - 45, 10, 3, GUARD_ACC)
        rect_px(cell, gx + 12, gy - 45, 10, 3, GUARD_ACC)
        rect_px(cell, gx - 8, gy - 60, 16, 16, (22, 16, 32, 255))
        pygame.draw.line(cell, GUARD_ACC, (gx - 7, gy - 58), (gx - 12, gy - 68), 2)
        pygame.draw.line(cell, GUARD_ACC, (gx + 7, gy - 58), (gx + 12, gy - 68), 2)
        rect_px(cell, gx - 6, gy - 59, 12, 2, GUARD_ACC)
        eye_c = WHITE if (t > 0.75 or f % 5 == 0) else TROOPER_ACC
        rect_px(cell, gx - 6, gy - 53, 4, 2, eye_c)
        rect_px(cell, gx + 2, gy - 53, 4, 2, eye_c)
        rect_px(cell, gx - 26, gy - 32, 14, 4, STEEL_DK)
        rect_px(cell, gx - 25, gy - 31, 9, 1, HERO_VISOR)
        if t > 0.45 or f % 3 == 1:
            muzzle_r = 2 + int(round(t * 2.5))
            pygame.draw.circle(cell, TROOPER_ACC, (gx - 27, gy - 30), muzzle_r)
            if t > 0.70:
                px(cell, gx - 27, gy - 30, WHITE)

        _blit_cutscene_frame(sheet, cell, f, fw, fh, cols)
    return sheet


def build_vessel_closeup_sheet(char_id: str, num_frames: int = 44, cols: int = 10) -> pygame.Surface:
    """Packed 10-column grid of 240x116 frames: Dormant Vessel cryo-pod close-up (t = 0.0 -> 1.0)."""
    fw, fh = 240, 116
    count = max(24, int(num_frames))
    sheet = _create_cutscene_grid(fw, fh, count, cols)

    cfg_map = {
        "harold": (HAROLD_EYE, (186, 134, 34, 255), "UNIT-01 // HAROLD", "TACTICAL COMMAND"),
        "mj": (MJ_EYE, (34, 152, 206, 255), "UNIT-02 // MJ", "WIND DUELIST"),
        "bai": (BAI_EYE, (206, 78, 28, 255), "UNIT-03 // BAI", "HEAVY BRAWLER"),
        "dale": (DALE_EYE, (132, 56, 206, 255), "UNIT-04 // DALE", "STEALTH OPS"),
    }
    accent, accent_dk, _unit_tag, _role_tag = cfg_map[char_id]

    for f in range(count):
        t = f / float(max(1, count - 1))
        cell = new_surface(fw, fh)
        # 1. Dark sci-fi stasis chamber interior backdrop
        cell.fill((12, 16, 28, 255))
        for y in range(0, fh, 4):
            pygame.draw.line(cell, (16, 22, 36, 255), (0, y), (fw - 1, y), 1)
        for rx in (14, 44, 194, 224):
            rect_px(cell, rx, 0, 8, fh, (22, 28, 44, 255))
            rect_px(cell, rx + 1, 0, 2, fh, (36, 44, 68, 255))

        # 2. Central Cylindrical Cryo/Stasis Pod Frame (x=66..174, y=6..110)
        pod_rect = pygame.Rect(68, 8, 104, 100)
        pygame.draw.rect(cell, OUTLINE, pod_rect.inflate(8, 8))
        pygame.draw.rect(cell, (18, 24, 40, 255), pod_rect)
        # Glowing interior stasis column backlight intensifying smoothly across t = 0.0 -> 1.0
        glow_a = int(round(24 + t * 108))
        glow_col = (accent[0], accent[1], accent[2], min(145, glow_a))
        glow_surf = pygame.Surface((92, 92), pygame.SRCALPHA)
        glow_surf.fill(glow_col)
        cell.blit(glow_surf, (74, 12))

        # Signature background silhouettes / VFX inside the stasis pod
        if char_id == "harold":
            for gy in range(20, 100, 16):
                pygame.draw.line(cell, (255, 202, 56, 55), (74, gy), (166, gy), 1)
            for gx in (86, 120, 154):
                pygame.draw.line(cell, (255, 202, 56, 45), (gx, 14), (gx, 102), 1)
        elif char_id == "mj":
            for k in range(3):
                wy = 22 + int((k * 26 + t * 72) % 74)
                wx = 82 + int(math.sin(t * math.tau * 2.0 + k) * 18)
                pygame.draw.line(cell, HERO_VISOR, (wx, wy), (wx + 24, wy - 4), 1)
            kx, ky = 152, 34 + int(round(math.sin(t * math.tau * 3.0) * 3.0))
            rect_px(cell, kx, ky, 8, 2, HERO_VISOR)
            px(cell, kx + 7, ky, WHITE)
        elif char_id == "bai":
            rect_px(cell, 76, 30, 5, 48, (30, 34, 46, 255))
            rect_px(cell, 77, 36, 3, 28, STEEL_MD)
            rect_px(cell, 74, 48, 4, 8, STEEL_DK)
            for e_i in range(8):
                ex = 82 + int((e_i * 19 + t * 28) % 76)
                ey = 100 - int((e_i * 13 + t * 88) % 82)
                rect_px(cell, ex, ey, 2, 2, LAVA_YELLOW if (e_i + f) % 2 == 0 else LAVA_ORANGE)
        else:  # dale
            for w_i in range(5):
                ang = t * math.tau * 2.0 + w_i * 1.25
                wx = int(120 + math.cos(ang) * 34)
                wy = int(58 + math.sin(ang * 1.3) * 30)
                pygame.draw.circle(cell, (148, 52, 224, 125), (wx, wy), 5 + (w_i % 2) * 2)
                px(cell, wx, wy, WHITE if (w_i + f) % 3 == 0 else DALE_TRIM)

        # 3. High-Detail Vessel Bust Portrait (dormant -> flicker online -> full glowing eyes by t=1.0)
        eyes_lit = (t >= 0.72) or (0.64 <= t < 0.72 and f % 2 == 0)
        bob = 0 if t < 0.72 else int(round(math.sin((t - 0.72) * math.tau * 3.0) * 1.0))
        _draw_mini_vessel_portrait(cell, char_id, 120, 62 + bob, eyes_lit=eyes_lit, scale=1)

        # Eye flare sparkle & online aura when awakening at t >= 0.76
        if t >= 0.76:
            aw_u = min(1.0, (t - 0.76) / 0.24)
            flare_w = int(round(4 + aw_u * 7))
            for ex_p in (116, 124):
                pygame.draw.line(cell, accent, (ex_p - flare_w, 49 + bob), (ex_p + flare_w, 49 + bob), 1)
                px(cell, ex_p, 49 + bob, WHITE)

        # 4. Cryo frost mist steadily clearing from heavy mist (t=0.0) to crystal-clear portrait (t=0.80)
        mist_ratio = max(0.0, 1.0 - t / 0.80)
        if mist_ratio > 0.03:
            mist = pygame.Surface((100, 96), pygame.SRCALPHA)
            mist.fill((176, 218, 240, int(102 * mist_ratio)))
            for my in range(0, 96, 6):
                pygame.draw.line(mist, (220, 242, 255, int(72 * mist_ratio)), (0, my), (99, my), 1)
            cell.blit(mist, (70, 10))

        # 5. Vertical biometric scanline sweeping cleanly down across the visor
        if t <= 0.88:
            scan_y = 12 + int(round((t / 0.88) * 90.0))
            pygame.draw.line(cell, accent, (70, scan_y), (170, scan_y), 2)
            pygame.draw.line(cell, WHITE, (72, scan_y), (168, scan_y), 1)

        # Glass vertical specular reflection highlights + Heavy Top/Bottom Stasis Caps
        pygame.draw.rect(cell, (180, 232, 255, 68), (72, 12, 4, 92))
        pygame.draw.rect(cell, (180, 232, 255, 42), (164, 12, 3, 92))
        rect_px(cell, 62, 4, 116, 10, OUTLINE)
        rect_px(cell, 64, 6, 112, 6, WALL_TOP)
        rect_px(cell, 84, 8, 72, 2, accent if t >= 0.20 else accent_dk)
        rect_px(cell, 62, 102, 116, 10, OUTLINE)
        rect_px(cell, 64, 104, 112, 6, WALL_FRONT)
        rect_px(cell, 84, 106, 72, 2, accent if t >= 0.45 else accent_dk)

        # 6. Animated Left & Right Cryo Biometric Telemetry HUD Panels
        rect_px(cell, 10, 20, 44, 74, OUTLINE)
        rect_px(cell, 12, 22, 40, 70, (16, 22, 36, 255))
        pygame.draw.rect(cell, accent_dk, (12, 22, 40, 70), 1)
        for seg in range(7):
            lit = t >= ((seg + 1) / 8.0)
            sy = 78 - seg * 8
            rect_px(cell, 16, sy, 32, 5, accent if lit else (30, 36, 52, 255))
            if lit:
                rect_px(cell, 16, sy, 32, 1, WHITE)

        rect_px(cell, 186, 20, 44, 74, OUTLINE)
        rect_px(cell, 188, 22, 40, 70, (16, 22, 36, 255))
        pygame.draw.rect(cell, accent_dk, (188, 22, 40, 70), 1)
        pts = []
        for ix in range(192, 225, 3):
            phase = (ix - 192) * 0.35 + t * math.tau * 3.5
            amp = 8 if t >= 0.65 else 4
            iy = 46 + int(math.sin(phase) * amp)
            pts.append((ix, iy))
        if len(pts) >= 2:
            pygame.draw.lines(cell, accent, False, pts, 1)
        for l_idx in range(3):
            led_on = t >= (0.20 + l_idx * 0.28)
            ly = 64 + l_idx * 8
            rect_px(cell, 193, ly, 6, 4, accent if led_on else (38, 42, 56, 255))
            rect_px(cell, 202, ly + 1, 20, 2, (110, 128, 162, 255) if led_on else (32, 38, 52, 255))

        _blit_cutscene_frame(sheet, cell, f, fw, fh, cols)
    return sheet


def build_cutscene_lobby_sheet(num_frames: int = 55, cols: int = 10) -> pygame.Surface:
    """Packed 10-column grid of 240x116 frames: Sanctuary Lobby reveal & Ghost glide (t = 0.0 -> 1.0)."""
    fw, fh = 240, 116
    count = max(24, int(num_frames))
    sheet = _create_cutscene_grid(fw, fh, count, cols)

    # Pre-bake Sanctuary chamber base geometry once
    base = new_surface(fw, fh)
    rect_px(base, 0, 0, fw, 26, (14, 18, 30, 255))
    rect_px(base, 0, 26, fw, 44, (28, 34, 50, 255))
    rect_px(base, 0, 70, fw, 46, LOBBY_FLOOR)
    for yr in (80, 92, 106):
        rect_px(base, 0, yr, fw, 1, LOBBY_FLOOR_DK)
    for wx in range(10, fw, 32):
        rect_px(base, wx, 14, 6, 56, WALL_FRONT_DK)
    # Central royal red-and-gold carpet runner
    pygame.draw.polygon(base, RUG_GOLD, [(102, 70), (138, 70), (156, 116), (84, 116)])
    pygame.draw.polygon(base, RUG_MAIN, [(105, 70), (135, 70), (150, 116), (90, 116)])
    pygame.draw.polygon(base, RUG_DARK, [(109, 70), (131, 70), (144, 116), (96, 116)])

    pods = [
        (32, 74, HAROLD_EYE, HAROLD_JACKET, HAROLD_HAIR, "harold"),
        (74, 72, MJ_EYE, MJ_HOODIE, MJ_HAIR, "mj"),
        (166, 72, BAI_EYE, BAI_VEST, BAI_VEST, "bai"),
        (208, 74, DALE_EYE, DALE_COAT, DALE_COAT_DK, "dale"),
    ]

    for f in range(count):
        t = f / float(max(1, count - 1))
        cell = base.copy()

        # 1. Swirling Multi-Frame Sector Portal Archway at back center
        rect_px(cell, 98, 22, 44, 48, OUTLINE)
        rect_px(cell, 100, 24, 40, 46, WALL_TOP)
        rect_px(cell, 104, 28, 32, 42, (14, 22, 38, 255))
        for ring_i, col_r in ((14, HERO_DARK), (10, HERO_MAIN), (6, HERO_VISOR)):
            r_mod = ring_i + int(round(math.sin(t * math.tau * 3.0 + ring_i) * 1.2))
            pygame.draw.ellipse(cell, col_r, (120 - r_mod, 49 - int(r_mod * 1.25), r_mod * 2, int(r_mod * 2.5)), 1)
        for sp_i in range(4):
            ang = t * math.tau * 3.0 + sp_i * (math.pi * 0.5)
            px(cell, int(120 + math.cos(ang) * 9), int(49 + math.sin(ang) * 12), WHITE)
        rune_c = WHITE if (f // 2) % 2 == 0 else HERO_VISOR
        for rx, ry in ((101, 34), (101, 48), (101, 62), (137, 34), (137, 48), (137, 62)):
            rect_px(cell, rx, ry, 2, 3, rune_c)

        # 2. Energy pulses travel sequentially from portal cables into all 4 pods
        for p_idx, (px_c, py_b, accent, outfit, head_top, cid) in enumerate(pods):
            c_end_x = 104 if px_c < 120 else 136
            pygame.draw.line(cell, (32, 40, 58, 255), (c_end_x, py_b + 8), (px_c, py_b + 4), 2)
            pulse_start = p_idx * 0.16
            pulse_end = pulse_start + 0.22
            if t >= pulse_start:
                u_p = min(1.0, (t - pulse_start) / max(0.01, pulse_end - pulse_start))
                sx = int(round(c_end_x + (px_c - c_end_x) * u_p))
                sy = int(round((py_b + 8) + ((py_b + 4) - (py_b + 8)) * u_p))
                pygame.draw.line(cell, accent, (c_end_x, py_b + 8), (sx, sy), 1)
                if u_p < 1.0:
                    rect_px(cell, sx - 2, sy - 1, 4, 2, WHITE)
                else:
                    sh_u = ((t - pulse_end) * 2.2) % 1.0
                    sh_x = int(round(c_end_x + (px_c - c_end_x) * sh_u))
                    sh_y = int(round((py_b + 8) + ((py_b + 4) - (py_b + 8)) * sh_u))
                    rect_px(cell, sh_x - 1, sh_y - 1, 3, 2, WHITE)

            pod_lit = t >= pulse_end
            beam = pygame.Surface((22, 46), pygame.SRCALPHA)
            beam.fill((accent[0], accent[1], accent[2], 46 if pod_lit else 16))
            cell.blit(beam, (px_c - 11, py_b - 42))

            rect_px(cell, px_c - 13, py_b - 3, 26, 7, OUTLINE)
            rect_px(cell, px_c - 12, py_b - 2, 24, 5, WALL_FRONT)
            rect_px(cell, px_c - 8, py_b, 16, 2, accent if pod_lit else WALL_TOP)
            rect_px(cell, px_c - 13, py_b - 42, 26, 6, OUTLINE)
            rect_px(cell, px_c - 12, py_b - 41, 24, 4, WALL_TOP)
            rect_px(cell, px_c - 7, py_b - 39, 14, 1, accent if pod_lit else WALL_FRONT)
            rect_px(cell, px_c - 10, py_b - 36, 20, 33, (18, 26, 42, 220))

            rect_px(cell, px_c - 4, py_b - 13, 3, 9, (26, 30, 44, 255))
            rect_px(cell, px_c + 1, py_b - 13, 3, 9, (26, 30, 44, 255))
            rect_px(cell, px_c - 6, py_b - 24, 12, 12, outfit)
            if cid == "mj":
                rect_px(cell, px_c - 2, py_b - 23, 4, 10, WHITE)
                rect_px(cell, px_c - 1, py_b - 23, 2, 8, MJ_TRIM)
            elif cid == "harold":
                rect_px(cell, px_c - 3, py_b - 23, 6, 9, (40, 44, 54, 255))
                px(cell, px_c + 2, py_b - 21, GUARD_ACC)
            elif cid == "bai":
                rect_px(cell, px_c - 2, py_b - 23, 4, 10, (32, 34, 44, 255))
            elif cid == "dale":
                rect_px(cell, px_c - 7, py_b - 34, 14, 12, DALE_COAT_DK)
                px(cell, px_c, py_b - 22, DALE_TRIM)
            rect_px(cell, px_c - 4, py_b - 32, 8, 8, (224, 214, 228, 255) if cid == "dale" else SKIN_MAIN)
            rect_px(cell, px_c - 5, py_b - 34, 10, 3, head_top)
            if cid == "bai":
                rect_px(cell, px_c - 6, py_b - 32, 12, 2, BAI_VEST_LT)
            if pod_lit:
                px(cell, px_c - 2, py_b - 29, accent)
                px(cell, px_c + 2, py_b - 29, accent)
            pygame.draw.line(cell, (170, 225, 255, 110), (px_c - 9, py_b - 35), (px_c - 9, py_b - 4), 1)

        # 3. Luminous Cyan Ghost gliding smoothly along the red-and-gold carpet toward the pods!
        gx = 120 + int(round(math.sin(t * math.tau * 2.0) * 3.0))
        gy = int(round(106 - t * 24.0 + math.sin(t * math.tau * 5.0) * 1.2))
        pygame.draw.circle(cell, (56, 242, 255, 85), (gx, gy), 13)
        circle_px(cell, gx, gy - 3, 6.0, GHOST_EDGE)
        circle_px(cell, gx, gy - 3, 4.6, GHOST_BODY)
        circle_px(cell, gx, gy - 4, 3.0, GHOST_CORE)
        rect_px(cell, gx - 5, gy - 1, 10, 6, GHOST_BODY)
        for ox in (-4, 0, 3):
            rect_px(cell, gx + ox, gy + 5, 2, 2 + ((f + ox) % 2), GHOST_TAIL)
        px(cell, gx - 2, gy - 4, OUTLINE)
        px(cell, gx + 2, gy - 4, OUTLINE)

        _blit_cutscene_frame(sheet, cell, f, fw, fh, cols)
    return sheet


def build_ending_sheet(char_id: str, scene_num: int, num_frames: int = 54, cols: int = 10) -> pygame.Surface:
    """
    Packed 10-column grid of 240x116 frames: Unique 2-scene animated Ending Cutscene
    tailored specifically for Harold, MJ, Bai, or Dale across t = 0.0 -> 1.0!
    """
    fw, fh = 240, 116
    count = max(24, int(num_frames))
    sheet = _create_cutscene_grid(fw, fh, count, cols)
    accent_map = {
        "harold": HAROLD_EYE,
        "mj": MJ_EYE,
        "bai": BAI_EYE,
        "dale": DALE_EYE,
    }
    accent = accent_map[char_id]
    rng = random.Random(8100 + hash((char_id, scene_num)) % 997)
    stars = [(rng.randint(4, fw - 5), rng.randint(4, 72), rng.randint(1, 2)) for _ in range(55)]

    for f in range(count):
        cell = new_surface(fw, fh)
        t = f / float(max(1, count - 1))

        if scene_num == 1:
            # --- SCENE 1 PER VESSEL: Triumphant Reclamation Moment ---
            if char_id == "harold":
                cell.fill((18, 24, 38, 255))
                rect_px(cell, 0, 74, fw, 42, FLOOR_BASE)
                rect_px(cell, 16, 10, 208, 48, OUTLINE)
                rect_px(cell, 18, 12, 204, 44, (10, 14, 28, 255))
                for sx, sy, sz in stars:
                    if 18 <= sx <= 218 and 14 <= sy <= 52:
                        rect_px(cell, int(sx - t * 28.0) % 200 + 18, sy, sz, sz, (190, 232, 255, 255))
                beacon_c = TROOPER_ACC if t < 0.34 else (GUARD_ACC if t < 0.66 else HERO_VISOR)
                for lx in (42, 120, 198):
                    rect_px(cell, lx - 6, 4, 12, 4, beacon_c)
                    pygame.draw.circle(cell, (beacon_c[0], beacon_c[1], beacon_c[2], 64), (lx, 12), 18)
                for idx, ax in enumerate((56, 168, 194)):
                    ay = 84 - int(round((math.sin(t * math.tau * 3.0 + idx) + 1.0) * 0.7))
                    rect_px(cell, ax - 5, ay - 22, 10, 14, NPA_OLIVE)
                    rect_px(cell, ax - 4, ay - 30, 8, 8, SKIN_MAIN)
                    rect_px(cell, ax - 5, ay - 30, 10, 2, NPA_RED)
                    rect_px(cell, ax - 4, ay - 8, 3, 8, NPA_OLIVE_DK)
                    rect_px(cell, ax + 1, ay - 8, 3, 8, NPA_OLIVE_DK)
                arm_raise = int(round(min(6.0, t * 8.0)))
                _draw_mini_vessel_portrait(cell, "harold", 116, 76, eyes_lit=True, arm_raise=arm_raise, holding_mask=True)
                for k in range(8):
                    px(cell, 134 + int(math.cos(t * math.tau * 2.0 + k) * 14),
                       48 - int((t * 48.0 + k * 5.0) % 36), GUARD_ACC if k % 2 == 0 else WHITE)

            elif char_id == "mj":
                cell.fill((12, 16, 30, 255))
                rect_px(cell, 0, 76, fw, 40, FLOOR_BASE)
                rect_px(cell, 12, 8, 216, 56, OUTLINE)
                rect_px(cell, 14, 10, 212, 52, (10, 12, 24, 255))
                for sx, sy, sz in stars:
                    if 16 <= sx <= 220 and 12 <= sy <= 58:
                        rect_px(cell, sx, sy, sz, sz, (180, 232, 255, 255))
                rx_ship = int(round(134 + t * 92.0))
                if rx_ship < 224:
                    pygame.draw.polygon(cell, (46, 32, 54, 255), [
                        (rx_ship, 30), (rx_ship + 24, 26), (rx_ship + 28, 34), (rx_ship + 4, 36)
                    ])
                    pygame.draw.circle(cell, LAVA_ORANGE if f % 2 == 0 else (84, 78, 96, 180), (rx_ship - 4, 33), 5)
                dash_u = min(1.0, t * 1.45)
                ease_dash = 1.0 - (1.0 - dash_u) ** 2
                mj_x = int(round(64 + ease_dash * 56.0))
                for g_i in (2, 1):
                    gx = mj_x - g_i * 18
                    if gx > 20 and t < 0.85:
                        ghost = pygame.Surface((40, 56), pygame.SRCALPHA)
                        ghost.fill((56, 242, 255, int((58 // g_i) * max(0.25, 1.0 - t * 0.7))))
                        cell.blit(ghost, (gx - 20, 48))
                _draw_mini_vessel_portrait(cell, "mj", mj_x, 76, eyes_lit=True, arm_raise=int(round(min(5.0, t * 7.0))), holding_mask=True)
                for k in range(4):
                    ang = t * math.tau * 3.2 + k * (math.pi * 0.5)
                    kx = int(mj_x + math.cos(ang) * 32)
                    ky = int(64 + math.sin(ang) * 14)
                    rect_px(cell, kx - 3, ky - 1, 7, 2, HERO_VISOR)
                    px(cell, kx + 2, ky - 1, WHITE)

            elif char_id == "bai":
                cell.fill((22, 16, 26, 255))
                rect_px(cell, 0, 74, fw, 42, (40, 34, 48, 255))
                for cx_f in (44, 188):
                    pygame.draw.ellipse(cell, (58, 26, 28, 255), (cx_f - 24, 86, 48, 16))
                    pygame.draw.ellipse(cell, LAVA_ORANGE if (f // 2) % 2 == 0 else LAVA_RED, (cx_f - 16, 90, 32, 9), 2)
                pygame.draw.polygon(cell, ROCK_DARK, [(92, 74), (114, 42), (126, 42), (148, 74)])
                pygame.draw.circle(cell, (255, 134, 48, 95), (120, 42), 8 + int(round((math.sin(t * math.tau * 3.0) + 1.0) * 2.5)))
                pygame.draw.line(cell, STEEL_DK, (88, 60), (144, 86), 5)
                pygame.draw.line(cell, STEEL_LT, (90, 59), (142, 84), 2)
                _draw_mini_vessel_portrait(cell, "bai", 118, 74, eyes_lit=True, arm_raise=int(round(min(6.0, t * 8.0))), holding_mask=True)
                for e_i in range(16):
                    ex = int(e_i * 17 + t * 28.0) % (fw - 16) + 8
                    ey = 108 - int((e_i * 11 + t * 115.0) % 98)
                    rect_px(cell, ex, ey, 2, 2, LAVA_YELLOW if (e_i + f) % 2 == 0 else LAVA_ORANGE)

            else:  # dale
                cell.fill((14, 12, 26, 255))
                rect_px(cell, 0, 76, fw, 40, (24, 24, 38, 255))
                core_col = TROOPER_ACC if t < 0.34 else (DALE_TRIM if t < 0.68 else HERO_VISOR)
                rect_px(cell, 98, 8, 44, 68, OUTLINE)
                rect_px(cell, 102, 10, 36, 64, (24, 20, 40, 255))
                rect_px(cell, 110, 12, 20, 60, core_col)
                rect_px(cell, 116, 12, 8, 60, WHITE)
                for t_i in range(6):
                    ang = t * math.tau * 2.6 + t_i * (math.tau / 6.0)
                    r_outer = max(10.0, 60.0 - t * 48.0)
                    x0 = int(120 + math.cos(ang) * r_outer)
                    y0 = int(56 + math.sin(ang) * (r_outer * 0.55))
                    col_t = TROOPER_ACC if (t < 0.48 and t_i % 2 == 0) else DALE_TRIM
                    pygame.draw.line(cell, col_t, (x0, y0), (120, 56), 2)
                    pygame.draw.circle(cell, WHITE if t >= 0.62 else col_t, (x0, y0), 2)
                _draw_mini_vessel_portrait(cell, "dale", 118, 78, eyes_lit=True, arm_raise=int(round(min(6.0, t * 8.0))), holding_mask=True)

        else:
            # --- SCENE 2 PER VESSEL: Ship Restored & Ghost Spirit Finds Peace ---
            for y in range(fh):
                ty = y / float(fh)
                pygame.draw.line(cell, (int(10 + 12 * ty), int(14 + 16 * ty), int(28 + 24 * ty), 255), (0, y), (fw - 1, y))
            for sx, sy, sz in stars:
                rect_px(cell, int(sx + t * 24.0) % fw, sy, sz, sz, WHITE if (sx + f) % 4 == 0 else (180, 224, 255, 255))

            if char_id == "mj":
                ship_x = int(round(28 + t * 56.0))
                ship_y = 48
                plume_l = 28 + int(round((math.sin(t * math.tau * 5.0) + 1.0) * 6.0))
                for ty_o in (-6, 0, 6):
                    pygame.draw.polygon(cell, HERO_VISOR, [(ship_x, ship_y + ty_o - 2), (ship_x - plume_l, ship_y + ty_o), (ship_x, ship_y + ty_o + 2)])
                pygame.draw.polygon(cell, WALL_TOP, [
                    (ship_x, ship_y - 9), (ship_x + 56, ship_y - 10), (ship_x + 86, ship_y),
                    (ship_x + 58, ship_y + 10), (ship_x, ship_y + 9),
                ])
                rect_px(cell, ship_x + 12, ship_y - 1, 58, 2, HERO_VISOR)
            elif char_id == "bai":
                rect_px(cell, 0, 66, fw, 50, LOBBY_FLOOR)
                pygame.draw.polygon(cell, RUG_GOLD, [(96, 66), (144, 66), (166, 116), (74, 116)])
                pygame.draw.polygon(cell, RUG_MAIN, [(100, 66), (140, 66), (158, 116), (82, 116)])
                pygame.draw.circle(cell, (255, 186, 62, min(140, int(68 + t * 62))), (120, 42), 54)
            else:
                rect_px(cell, 0, 74, fw, 42, (20, 26, 42, 255))
                pygame.draw.line(cell, accent, (0, 74), (fw - 1, 74), 2)
                pygame.draw.circle(cell, (accent[0], accent[1], accent[2], min(125, int(52 + t * 54))), (146, 40), 46)

            _draw_mini_vessel_portrait(cell, char_id, 78, 80, eyes_lit=True, arm_raise=2 if char_id == "harold" else 0, holding_mask=(char_id != "harold"))

            # Luminous Cyan Ghost rising smoothly and dissolving gently into peaceful starlight (t=0.0..1.0)!
            gx = 154 + int(round(math.sin(t * math.tau * 1.5) * 3.0))
            gy = int(round(68 - t * 38.0))
            ghost_alpha = max(0, int(round(235.0 * (1.0 - max(0.0, (t - 0.28) / 0.68)))))
            if ghost_alpha > 10:
                gsurf = new_surface(40, 40)
                circle_px(gsurf, 20, 16, 8.5, GHOST_EDGE)
                circle_px(gsurf, 20, 16, 6.8, GHOST_BODY)
                circle_px(gsurf, 20, 15, 4.5, GHOST_CORE)
                rect_px(gsurf, 13, 18, 14, 9, GHOST_BODY)
                rect_px(gsurf, 16, 15, 2, 3, OUTLINE)
                rect_px(gsurf, 22, 15, 2, 3, OUTLINE)
                gsurf.set_alpha(ghost_alpha)
                cell.blit(gsurf, gsurf.get_rect(center=(gx, gy)))

            for m_i in range(14):
                mx = gx + int(math.sin(m_i * 1.3 + t * math.tau * 2.0) * (10 + t * 26))
                my = max(4, gy + 12 - int((m_i * 7 + t * 62.0) % 64))
                c_m = WHITE if (m_i + f) % 3 == 0 else (GUARD_ACC if char_id in ("harold", "bai") else HERO_VISOR)
                rect_px(cell, mx, my, 2, 2, c_m)

        _blit_cutscene_frame(sheet, cell, f, fw, fh, cols)
    return sheet


def build_smoke_plume_sheet() -> pygame.Surface:
    """960x64 (10 seamless animated frames of 96x64) billowing dithered volumetric smoke."""
    fw, fh, count = 96, 64, 10
    sheet = new_surface(fw * count, fh)
    base_lobes = [(28, 36, 21), (46, 28, 24), (66, 35, 20), (38, 44, 17), (58, 44, 17)]

    for f in range(count):
        ang = f * (math.tau / float(count))
        cell = new_surface(fw, fh)
        lobes = [
            (
                lx + math.cos(ang + i * 1.3) * 3.2,
                ly + math.sin(ang + i * 1.1) * 2.4,
                lr + math.sin(ang + i * 0.9) * 1.6,
            )
            for i, (lx, ly, lr) in enumerate(base_lobes)
        ]
        for y in range(4, fh - 4):
            norm_y = y / float(fh)
            for x in range(4, fw - 4):
                density = 0.0
                for lx, ly, lr in lobes:
                    dx = (x - lx) * 0.92
                    dy = (y - ly) * 1.12
                    d2 = dx * dx + dy * dy
                    if d2 < lr * lr:
                        t = 1.0 - math.sqrt(d2) / lr
                        density += t * t * 1.35
                if density <= 0.16:
                    continue
                edge_ratio = min(1.0, (density - 0.16) / 0.46)
                if not _bayer_pass(x, y, edge_ratio):
                    continue
                if density > 1.02:
                    col = (22, 24, 34, 202)
                elif density > 0.64:
                    if norm_y > 0.64 and _bayer_pass(x, y, 0.52):
                        col = (104, 42, 58, 175)
                    elif norm_y < 0.38:
                        col = (72, 80, 104, 172)
                    else:
                        col = (44, 50, 68, 182)
                else:
                    if norm_y > 0.62:
                        col = (156, 56, 66, 118) if (f % 2 == 0) else (174, 96, 52, 114)
                    elif norm_y < 0.36:
                        col = (88, 96, 122, 110)
                    else:
                        col = (54, 60, 82, 126)
                cell.set_at((x, y), col)
        sheet.blit(cell, (f * fw, 0))
    return sheet


def build_boss_aura_flare_sheet() -> pygame.Surface:
    """960x96 (10 smooth animated frames of 96x96): Pulsing rotating crimson/gold surge & glint."""
    s, count = 96, 10
    sheet = new_surface(s * count, s)
    cx, cy = 48, 48

    for f in range(count):
        cell = new_surface(s, s)
        ang_off = f * (math.tau / float(count))
        pulse = 0.86 + 0.16 * math.sin(ang_off * 2.0)

        # Pulsing radial crimson -> gold aura rings
        for rad, col in (
            (int(40 * pulse), (210, 26, 64, 72)),
            (int(30 * pulse), (255, 68, 86, 108)),
            (int(19 * pulse), (255, 196, 64, 152)),
            (int(10 * pulse), (255, 240, 168, 210)),
        ):
            pygame.draw.circle(cell, col, (cx, cy), max(4, rad))

        # Rotating 8-point energy rays & mask-glint beams
        for ray_i in range(8):
            a = ang_off * 0.5 + ray_i * (math.pi / 4.0)
            r_len = (42 if ray_i % 2 == 0 else 28) * pulse
            ex = int(cx + math.cos(a) * r_len)
            ey = int(cy + math.sin(a) * r_len)
            col_r = (255, 72, 92, 185) if ray_i % 2 == 0 else (255, 198, 56, 200)
            pygame.draw.line(cell, col_r, (cx, cy), (ex, ey), 3 if ray_i % 2 == 0 else 2)
            ex2 = int(cx + math.cos(a) * (r_len * 0.65))
            ey2 = int(cy + math.sin(a) * (r_len * 0.65))
            pygame.draw.line(cell, WHITE, (cx, cy), (ex2, ey2), 1)

        # Crackling pixel sparks orbiting the surge
        for sp in range(8):
            sa = -ang_off + sp * (math.tau / 8.0)
            sr = 22 + ((sp + f) % 3) * 7
            sx = int(cx + math.cos(sa) * sr)
            sy = int(cy + math.sin(sa) * sr)
            rect_px(cell, sx, sy, 2, 2, WHITE if (sp + f) % 2 == 0 else GUARD_ACC)

        pygame.draw.circle(cell, WHITE, (cx, cy), 4)
        sheet.blit(cell, (f * s, 0))
    return sheet


def build_vessel_indicator_arrow_sheet() -> pygame.Surface:
    """160x16 (10 animated frames of 16x16): Shimmering gold/cyan downward pointer chevron."""
    s, count = 16, 10
    sheet = new_surface(s * count, s)
    for f in range(count):
        cell = new_surface(s, s)
        glow_r = 6.5 + 1.2 * math.sin(f * math.tau / float(count))
        _draw_soft_glow(cell, 7.5, 8.0, glow_r, (56, 242, 255), 110)
        body = new_surface(s, s)
        shimmer_row = (f * 2) % 12
        rect_px(body, 6, 2, 4, 5, GUARD_ACC)
        rect_px(body, 7, 2, 2, 5, WHITE if shimmer_row < 5 else HERO_VISOR)
        for row_i in range(6):
            hw = 5 - row_i
            y = 7 + row_i
            is_sheen = abs((y - 2) - shimmer_row) <= 1
            rect_px(body, 7 - hw, y, hw * 2 + 2, 1, WHITE if is_sheen else GUARD_ACC)
            if hw >= 2:
                rect_px(body, 7 - (hw - 2), y, (hw - 2) * 2 + 2, 1, WHITE if is_sheen else HERO_VISOR)
            if hw >= 3:
                rect_px(body, 7, y, 2, 1, WHITE)
        body = add_outline(body, OUTLINE, min_alpha=180)
        cell.blit(body, (0, 0))
        sheet.blit(cell, (f * s, 0))
    return sheet


def build_duration_matched_cutscene_outputs(cutscene_dir: str, cutscene_sheets: dict) -> list[tuple[str, str, pygame.Surface]]:
    """Build ONLY the duration-matched animated cutscene grid sheets defined in core.settings."""
    builders = {
        "space": lambda n, c: build_cutscene_space_sheet(num_frames=n, cols=c),
        "breach": lambda n, c: build_cutscene_breach_sheet(num_frames=n, cols=c),
        "hero_fall": lambda n, c: build_cutscene_hero_fall_sheet(num_frames=n, cols=c),
        "vessel_harold": lambda n, c: build_vessel_closeup_sheet("harold", num_frames=n, cols=c),
        "vessel_mj": lambda n, c: build_vessel_closeup_sheet("mj", num_frames=n, cols=c),
        "vessel_bai": lambda n, c: build_vessel_closeup_sheet("bai", num_frames=n, cols=c),
        "vessel_dale": lambda n, c: build_vessel_closeup_sheet("dale", num_frames=n, cols=c),
        "lobby": lambda n, c: build_cutscene_lobby_sheet(num_frames=n, cols=c),
        "ending_harold_1": lambda n, c: build_ending_sheet("harold", 1, num_frames=n, cols=c),
        "ending_harold_2": lambda n, c: build_ending_sheet("harold", 2, num_frames=n, cols=c),
        "ending_mj_1": lambda n, c: build_ending_sheet("mj", 1, num_frames=n, cols=c),
        "ending_mj_2": lambda n, c: build_ending_sheet("mj", 2, num_frames=n, cols=c),
        "ending_bai_1": lambda n, c: build_ending_sheet("bai", 1, num_frames=n, cols=c),
        "ending_bai_2": lambda n, c: build_ending_sheet("bai", 2, num_frames=n, cols=c),
        "ending_dale_1": lambda n, c: build_ending_sheet("dale", 1, num_frames=n, cols=c),
        "ending_dale_2": lambda n, c: build_ending_sheet("dale", 2, num_frames=n, cols=c),
    }

    results: list[tuple[str, str, pygame.Surface]] = []
    for key, meta in cutscene_sheets.items():
        builder = builders[key]
        surf = builder(meta["num_frames"], meta["cols"])
        label = (
            f"{meta['filename']} ({meta['frame_w']}x{meta['frame_h']}, "
            f"{meta['num_frames']}f in {meta['cols']}x{meta['rows']})"
        )
        results.append((label, os.path.join(cutscene_dir, meta["filename"]), surf))
    return results


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Offline Pixel-Art Asset Baker for Rise and Shoot.")
    parser.add_argument(
        "--cutscenes-only",
        action="store_true",
        help="ONLY regenerate duration-matched cutscene sheets in assets/cutscene/ and skip all other assets.",
    )
    args = parser.parse_args(argv)

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()

    tools_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(tools_dir)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from core import settings as game_settings

    assets_dir = os.path.join(project_root, "assets")
    cutscene_dir = os.path.join(assets_dir, "cutscene")
    os.makedirs(cutscene_dir, exist_ok=True)

    # Fast, isolated path: ONLY regenerate animated cutscene sheets in assets/cutscene/
    if args.cutscenes_only:
        cutscene_outputs = build_duration_matched_cutscene_outputs(cutscene_dir, game_settings.CUTSCENE_SHEETS)
        for label, path, surf in cutscene_outputs:
            pygame.image.save(surf, path)
            print(f"Saved {os.path.relpath(path, project_root)} ({surf.get_width()}x{surf.get_height()}) [{label}]")
        pygame.quit()
        return

    sprites_dir = os.path.join(assets_dir, "sprites")
    tiles_dir = os.path.join(assets_dir, "tiles")
    vfx_dir = os.path.join(assets_dir, "vfx")
    sfx_dir = os.path.join(assets_dir, "sfx")

    for d in (sprites_dir, tiles_dir, vfx_dir, sfx_dir, cutscene_dir):
        os.makedirs(d, exist_ok=True)

    outputs: list[tuple[str, str, pygame.Surface]] = [
        ("ghost_sheet.png (24x24, 4x3)", os.path.join(sprites_dir, "ghost_sheet.png"),
         build_grid_sheet(24, 24, 4, 3, draw_ghost_24)),
        ("harold_sheet.png (24x24, 4x6)", os.path.join(sprites_dir, "harold_sheet.png"),
         build_grid_sheet(24, 24, 4, 6, lambda r, c: draw_playable_24("harold", r, c))),
        ("mj_sheet.png (24x24, 4x6)", os.path.join(sprites_dir, "mj_sheet.png"),
         build_grid_sheet(24, 24, 4, 6, lambda r, c: draw_playable_24("mj", r, c))),
        ("bai_sheet.png (24x24, 4x6)", os.path.join(sprites_dir, "bai_sheet.png"),
         build_grid_sheet(24, 24, 4, 6, lambda r, c: draw_playable_24("bai", r, c))),
        ("dale_sheet.png (24x24, 4x6: stealth-ops)", os.path.join(sprites_dir, "dale_sheet.png"),
         build_grid_sheet(24, 24, 4, 6, lambda r, c: draw_playable_24("dale", r, c))),
        ("weapons.png (24x12, 2x9: +glock17/sniper)", os.path.join(sprites_dir, "weapons.png"),
         build_weapons_sheet()),
        ("summon_npa_soldier.png (24x24, 4x3)", os.path.join(sprites_dir, "summon_npa_soldier.png"),
         build_grid_sheet(24, 24, 4, 3, draw_npa_soldier_24)),
        ("summon_jett.png (24x24, 4x4)", os.path.join(sprites_dir, "summon_jett.png"),
         build_grid_sheet(24, 24, 4, 4, draw_jett_24)),
        ("summon_kanlaon.png (48x48, 4x2)", os.path.join(sprites_dir, "summon_kanlaon.png"),
         build_grid_sheet(48, 48, 4, 2, draw_kanlaon_48)),
        ("hero_sheet.png (24x24, 4x4)", os.path.join(sprites_dir, "hero_sheet.png"),
         build_grid_sheet(24, 24, 4, 4, lambda r, c: draw_enemy_24("hero", r, c))),
        ("jaredian_scout.png (24x24, 4x4)", os.path.join(sprites_dir, "jaredian_scout.png"),
         build_grid_sheet(24, 24, 4, 4, lambda r, c: draw_enemy_24("scout", r, c))),
        ("jaredian_trooper.png (24x24, 4x4)", os.path.join(sprites_dir, "jaredian_trooper.png"),
         build_grid_sheet(24, 24, 4, 4, lambda r, c: draw_enemy_24("trooper", r, c))),
        ("jaredian_guard.png (24x24, 4x4)", os.path.join(sprites_dir, "jaredian_guard.png"),
         build_grid_sheet(24, 24, 4, 4, lambda r, c: draw_enemy_24("guard", r, c))),
        ("jaredian_brute.png (32x32, 4x4)", os.path.join(sprites_dir, "jaredian_brute.png"),
         build_grid_sheet(32, 32, 4, 4, draw_brute_32)),
        ("jared_human_sheet.png (32x32, 4x5: P1 Human)", os.path.join(sprites_dir, "jared_human_sheet.png"),
         build_grid_sheet(32, 32, 4, 5, draw_jared_human_32)),
        ("jaredian_general_p2.png (48x48, 4x4: P2 Mech w/ Jared)", os.path.join(sprites_dir, "jaredian_general_p2.png"),
         build_grid_sheet(48, 48, 4, 4, lambda r, c: draw_general_48(2, r, c))),
        ("jaredian_general_p3.png (48x48, 4x4: P3 Overdrive)", os.path.join(sprites_dir, "jaredian_general_p3.png"),
         build_grid_sheet(48, 48, 4, 4, lambda r, c: draw_general_48(3, r, c))),
        ("jared_cutscene_sheet.png (64x64, 4x2: Intro Talk)", os.path.join(sprites_dir, "jared_cutscene_sheet.png"),
         build_grid_sheet(64, 64, 4, 2, draw_jared_cutscene_64)),
        ("jareds_mask.png (24x24, 4x1: Boss Drop & Trophy)", os.path.join(sprites_dir, "jareds_mask.png"),
         build_grid_sheet(24, 24, 4, 1, lambda r, c: draw_jareds_mask_24(c))),
        ("dungeon_tileset.png (24x24, 8x4)", os.path.join(tiles_dir, "dungeon_tileset.png"),
         build_dungeon_tileset_24()),
        ("dungeon_props.png (24x24, 4x5: Mach/Crate/Barrel/Heart)", os.path.join(tiles_dir, "dungeon_props.png"),
         build_dungeon_props_sheet()),
        ("lobby_tileset.png (24x24x10x6: AutoCarpet/Props/Portal)", os.path.join(tiles_dir, "lobby_tileset.png"),
         build_lobby_tileset()),
        ("projectiles.png (12x12, 4x10: +Sniper/BossPistol/Missile)", os.path.join(vfx_dir, "projectiles.png"),
         build_projectiles_sheet()),
        ("effects.png (24x24, 4x6: +CrateBreak/BarrelExplode)", os.path.join(vfx_dir, "effects.png"),
         build_effects_sheet_24()),
        ("ability_vfx.png (24x24, 4x5)", os.path.join(vfx_dir, "ability_vfx.png"),
         build_ability_vfx_sheet()),
        ("portal_glow.png (112x112, 8x1)", os.path.join(assets_dir, "portal_glow.png"),
         build_portal_glow_sheet()),
        # Upgraded 10-Frame Animated VFX Sheets + Legacy Compatibility + Ground Shadows
        ("smoke_plume_0.png (96x64)", os.path.join(vfx_dir, "smoke_plume_0.png"), build_smoke_plume(0)),
        ("smoke_plume_1.png (96x64)", os.path.join(vfx_dir, "smoke_plume_1.png"), build_smoke_plume(1)),
        ("smoke_plume_2.png (96x64)", os.path.join(vfx_dir, "smoke_plume_2.png"), build_smoke_plume(2)),
        ("smoke_plume_sheet.png (96x64, 10x1)", os.path.join(vfx_dir, "smoke_plume_sheet.png"), build_smoke_plume_sheet()),
        ("boss_aura_flare.png (96x96)", os.path.join(vfx_dir, "boss_aura_flare.png"), build_boss_aura_flare()),
        ("boss_aura_flare_sheet.png (96x96, 10x1)", os.path.join(vfx_dir, "boss_aura_flare_sheet.png"), build_boss_aura_flare_sheet()),
        ("vessel_indicator_arrow.png (16x16)", os.path.join(vfx_dir, "vessel_indicator_arrow.png"), build_vessel_indicator_arrow()),
        ("vessel_indicator_arrow_sheet.png (16x16, 10x1)", os.path.join(vfx_dir, "vessel_indicator_arrow_sheet.png"), build_vessel_indicator_arrow_sheet()),
        ("shadow_small.png (36x16)", os.path.join(vfx_dir, "shadow_small.png"), build_ground_shadow(36, 16)),
        ("shadow_medium.png (54x22)", os.path.join(vfx_dir, "shadow_medium.png"), build_ground_shadow(54, 22)),
        ("shadow_large.png (78x28)", os.path.join(vfx_dir, "shadow_large.png"), build_ground_shadow(78, 28)),
        ("shadow_boss.png (104x34)", os.path.join(vfx_dir, "shadow_boss.png"), build_ground_shadow(104, 34)),
        # Speech Bubble Assets
        ("chat_bubble_panel.png (48x48)", os.path.join(cutscene_dir, "chat_bubble_panel.png"), build_chat_bubble_panel()),
        ("chat_bubble_tail.png (16x12)", os.path.join(cutscene_dir, "chat_bubble_tail.png"), build_chat_bubble_tail()),
    ]

    cutscene_wide_outputs: list[tuple[str, str, pygame.Surface]] = [
        ("ship_hull_exterior.png (360x180)", os.path.join(cutscene_dir, "ship_hull_exterior.png"), build_cutscene_ship_hull()),
        ("ship_breach_corridor.png (360x180)", os.path.join(cutscene_dir, "ship_breach_corridor.png"), build_cutscene_breach_corridor()),
        ("jaredian_invader_silhouette.png (240x140)", os.path.join(cutscene_dir, "jaredian_invader_silhouette.png"), build_cutscene_invader_silhouette()),
        ("sanctuary_lobby_reveal.png (360x180)", os.path.join(cutscene_dir, "sanctuary_lobby_reveal.png"), build_cutscene_sanctuary_reveal()),
    ] + build_duration_matched_cutscene_outputs(cutscene_dir, game_settings.CUTSCENE_SHEETS)

    for label, path, surf in outputs + cutscene_wide_outputs:
        pygame.image.save(surf, path)
        print(f"Saved {os.path.relpath(path, project_root)} ({surf.get_width()}x{surf.get_height()})")

    icon_base = build_app_icon()
    icon_png_path = os.path.join(assets_dir, "app_icon.png")
    icon_256 = pygame.transform.scale(icon_base, (256, 256))
    pygame.image.save(icon_256, icon_png_path)
    print(f"Saved {os.path.relpath(icon_png_path, project_root)} (256x256)")

    icon_ico_path = os.path.join(assets_dir, "app_icon.ico")
    save_multi_size_ico(icon_base, icon_ico_path, [16, 32, 48, 64, 256])
    print(f"Saved {os.path.relpath(icon_ico_path, project_root)} (multi-size ICO)")

    preview_path = os.path.join(tools_dir, "preview_all_assets.png")
    preview = build_preview_contact_sheet([(lbl, s) for lbl, _, s in outputs], scale=3)
    pygame.image.save(preview, preview_path)
    print(f"Saved {os.path.relpath(preview_path, project_root)} ({preview.get_width()}x{preview.get_height()})")

    pygame.quit()


if __name__ == "__main__":
    main()

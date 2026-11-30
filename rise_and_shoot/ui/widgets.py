"""
Shared 16-bit beveled arcade UI widgets and drawing helpers for Rise and Shoot.

Contains corner brackets, beveled panels, HUD plates, arcade buttons, and the
optional pixel crosshair. Zero per-frame Surface or Font allocations.
"""

import math
import pygame

from core import settings


# ---------------------------------------------------------------------------
# Reusable 16-Bit Beveled Arcade UI Drawing Primitives
# ---------------------------------------------------------------------------
def draw_corner_brackets(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    length: int = 10,
    thickness: int = 2,
    pad: int = 4,
) -> None:
    """Draw crisp pixel-art [ ] corner brackets around a rect."""
    l = rect.left - pad
    r = rect.right + pad
    t = rect.top - pad
    b = rect.bottom + pad

    # Top-left
    pygame.draw.rect(surface, color, (l, t, length, thickness))
    pygame.draw.rect(surface, color, (l, t, thickness, length))
    # Top-right
    pygame.draw.rect(surface, color, (r - length, t, length, thickness))
    pygame.draw.rect(surface, color, (r - thickness, t, thickness, length))
    # Bottom-left
    pygame.draw.rect(surface, color, (l, b - thickness, length, thickness))
    pygame.draw.rect(surface, color, (l, b - length, thickness, length))
    # Bottom-right
    pygame.draw.rect(surface, color, (r - length, b - thickness, length, thickness))
    pygame.draw.rect(surface, color, (r - thickness, b - length, thickness, length))


def draw_beveled_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill_color: tuple[int, int, int],
    border_color: tuple[int, int, int],
    highlight_color: tuple[int, int, int],
    shadow_color: tuple[int, int, int],
    corner_accents: bool = False,
    accent_color: tuple[int, int, int] | None = None,
) -> None:
    """Draw a chunky 16-bit arcade panel with 2px outer border, 2px top/left highlight, and 4px bottom ledge."""
    # Outer 4px drop-shadow ledge beneath the panel
    drop_rect = pygame.Rect(rect.x, rect.y + 4, rect.w, rect.h)
    pygame.draw.rect(surface, settings.COLOR_BEVEL_SHADOW, drop_rect)

    # Outer 2px dark silhouette border
    pygame.draw.rect(surface, settings.COLOR_OUTLINE, rect.inflate(4, 4))

    # Main interior fill
    pygame.draw.rect(surface, fill_color, rect)

    # Bottom 4px darker 3D ledge inside panel
    pygame.draw.rect(surface, shadow_color, (rect.x, rect.bottom - 4, rect.w, 4))
    # Right 2px inner shadow
    pygame.draw.rect(surface, shadow_color, (rect.right - 2, rect.y, 2, rect.h))

    # Top & left 2px bright inner bevel highlight
    pygame.draw.rect(surface, highlight_color, (rect.x, rect.y, rect.w, 2))
    pygame.draw.rect(surface, highlight_color, (rect.x, rect.y, 2, rect.h - 4))

    # Crisp colored outer rim
    pygame.draw.rect(surface, border_color, rect, 2)

    if corner_accents:
        acc = accent_color if accent_color is not None else border_color
        # Chunky 4x4 pixel corner rivets/caps
        for cx, cy in (
            (rect.left + 3, rect.top + 3),
            (rect.right - 7, rect.top + 3),
            (rect.left + 3, rect.bottom - 9),
            (rect.right - 7, rect.bottom - 9),
        ):
            pygame.draw.rect(surface, acc, (cx, cy, 4, 4))


def draw_hud_plate(
    surface: pygame.Surface,
    rect: pygame.Rect,
    border_color: tuple[int, int, int] = settings.COLOR_WALL_TOP,
) -> None:
    """Draw a compact beveled metallic plate for the 64px top HUD bar."""
    pygame.draw.rect(surface, settings.COLOR_OUTLINE, rect.inflate(4, 4))
    pygame.draw.rect(surface, settings.COLOR_PLATE_BG, rect)
    pygame.draw.rect(surface, settings.COLOR_BEVEL_SHADOW, (rect.x, rect.bottom - 3, rect.w, 3))
    pygame.draw.rect(surface, settings.COLOR_WALL_TOP, (rect.x, rect.y, rect.w, 2))
    pygame.draw.rect(surface, settings.COLOR_WALL_TOP, (rect.x, rect.y, 2, rect.h - 3))
    pygame.draw.rect(surface, border_color, rect, 1)


def draw_arcade_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    font: pygame.font.Font,
    selected: bool,
    timer: float = 0.0,
    accent_color: tuple[int, int, int] = settings.COLOR_CYAN,
    nudge: int = 6,
) -> pygame.Rect:
    """Draw a chunky beveled arcade button and return its visual rect (for hit-testing)."""
    draw_rect = rect.move(nudge, 0) if selected else rect.copy()

    if selected:
        fill = (38, 52, 84)
        border = accent_color
        hi = (118, 178, 224)
        sh = (20, 28, 48)
        txt_col = settings.COLOR_WHITE
    else:
        fill = settings.COLOR_CARD_UNLOCKED
        border = settings.COLOR_WALL_TOP
        hi = settings.COLOR_BEVEL_LIGHT
        sh = (26, 32, 48)
        txt_col = settings.COLOR_TEXT_DIM

    draw_beveled_panel(
        surface,
        draw_rect,
        fill_color=fill,
        border_color=border,
        highlight_color=hi,
        shadow_color=sh,
        corner_accents=selected,
        accent_color=accent_color,
    )

    txt = font.render(label, True, txt_col)
    surface.blit(txt, txt.get_rect(center=(draw_rect.centerx, draw_rect.centery - 1)))

    if selected:
        pulse = int(round((math.sin(timer * 7.5) + 1.0) * 1.5))
        draw_corner_brackets(surface, draw_rect, accent_color, length=10, thickness=2, pad=4 + pulse)
        arrow_shift = int(math.sin(timer * 8.0) * 3)
        arrow = font.render(">", True, accent_color)
        surface.blit(arrow, arrow.get_rect(midright=(draw_rect.left - 14 + arrow_shift, draw_rect.centery - 1)))

    return draw_rect


# ---------------------------------------------------------------------------
# Combat Aiming Reticle
# ---------------------------------------------------------------------------
def draw_pixel_crosshair(surface: pygame.Surface, pos: tuple[int, int]) -> None:
    """Draw a crisp 16-bit cyan pixel crosshair for optional mouse aiming."""
    mx, my = int(pos[0]), int(pos[1])
    # Dark backing outline
    for rx, ry, rw, rh in (
        (mx - 10, my - 2, 7, 4),
        (mx + 4, my - 2, 7, 4),
        (mx - 2, my - 10, 4, 7),
        (mx - 2, my + 4, 4, 7),
    ):
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, (rx, ry, rw, rh))
    # Bright cyan crosshair arms + white center pixel
    for rx, ry, rw, rh in (
        (mx - 9, my - 1, 5, 2),
        (mx + 5, my - 1, 5, 2),
        (mx - 1, my - 9, 2, 5),
        (mx - 1, my + 5, 2, 5),
    ):
        pygame.draw.rect(surface, settings.COLOR_CYAN, (rx, ry, rw, rh))
    pygame.draw.rect(surface, settings.COLOR_WHITE, (mx - 1, my - 1, 2, 2))


# ---------------------------------------------------------------------------
# Stacked HP & Silver Shield Bars (Shared by Level & BossFight Top-Left HUD)
# ---------------------------------------------------------------------------
def format_stat(value: float) -> str:
    """Show whole values as integers ('10') and fractional ones with 1 decimal ('8.5')."""
    rounded = round(float(value), 1)
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.1f}"


def draw_hp_shield_bars(
    surface: pygame.Surface,
    plate_rect: pygame.Rect,
    hp: float,
    max_hp: int,
    shield: float,
    max_shield: int,
    accent_color: tuple[int, int, int],
    font_small: pygame.font.Font,
) -> None:
    """Draw stacked crimson HP bar & metallic silver Shield bar inside the top-left HUD plate."""
    draw_hud_plate(surface, plate_rect, accent_color)
    bar_x = plate_rect.x + 10
    bar_w = plate_rect.w - 20

    # Top Bar: Rich Crimson HP Bar
    hp_rect = pygame.Rect(bar_x, plate_rect.y + 6, bar_w, 16)
    pygame.draw.rect(surface, settings.COLOR_OUTLINE, hp_rect.inflate(2, 2))
    pygame.draw.rect(surface, (36, 18, 24), hp_rect)
    hp_ratio = max(0.0, min(1.0, hp / float(max(1, max_hp))))
    hp_fill = int(round(bar_w * hp_ratio))
    if hp_fill > 0:
        pygame.draw.rect(surface, settings.COLOR_HP_FILL, (hp_rect.x, hp_rect.y, hp_fill, hp_rect.h))
        pygame.draw.rect(surface, settings.COLOR_HP_HI, (hp_rect.x, hp_rect.y, hp_fill, 3))
    hp_txt = font_small.render(f"HP  {format_stat(hp)}/{max_hp}", True, settings.COLOR_WHITE)
    surface.blit(hp_txt, hp_txt.get_rect(center=hp_rect.center))

    # Bottom Bar: Metallic Silver Shield Bar (refills between levels)
    sh_rect = pygame.Rect(bar_x, plate_rect.y + 25, bar_w, 15)
    pygame.draw.rect(surface, settings.COLOR_OUTLINE, sh_rect.inflate(2, 2))
    pygame.draw.rect(surface, (20, 24, 34), sh_rect)
    sh_ratio = max(0.0, min(1.0, shield / float(max(1, max_shield))))
    sh_fill = int(round(bar_w * sh_ratio))
    if sh_fill > 0:
        pygame.draw.rect(surface, settings.COLOR_SHIELD_FILL, (sh_rect.x, sh_rect.y, sh_fill, sh_rect.h))
        pygame.draw.rect(surface, settings.COLOR_SHIELD_HI, (sh_rect.x, sh_rect.y, sh_fill, 3))
        pygame.draw.rect(surface, settings.COLOR_SHIELD_DARK, (sh_rect.x, sh_rect.bottom - 3, sh_fill, 3))
    sh_txt_col = settings.COLOR_OUTLINE if sh_ratio > 0.45 else settings.COLOR_WHITE
    sh_txt = font_small.render(f"SHD {format_stat(shield)}/{max_shield}", True, sh_txt_col)
    surface.blit(sh_txt, sh_txt.get_rect(center=sh_rect.center))


# ---------------------------------------------------------------------------
# Off-Screen Enemy Directional Indicators (Shared by Level & BossFight)
# ---------------------------------------------------------------------------
def draw_offscreen_indicators(
    surface: pygame.Surface,
    camera,
    targets: list[tuple[float, float, bool]],
    hud_height: int = settings.HUD_HEIGHT,
) -> None:
    """
    Draw crisp beveled directional chevrons at the playfield edges pointing to
    off-screen enemies or Boss. `targets` is a list of (world_x, world_y, is_boss).
    """
    ox, oy = camera.get_offset()
    left = 0
    right = settings.LOGICAL_W
    top = hud_height
    bottom = settings.LOGICAL_H
    cx = (left + right) * 0.5
    cy = (top + bottom) * 0.5

    margin = 22.0
    half_w = (right - left) * 0.5 - margin
    half_h = (bottom - top) * 0.5 - margin

    for wx, wy, is_boss in targets:
        sx = wx + ox
        sy = wy + oy
        if (left + 8 <= sx <= right - 8) and (top + 8 <= sy <= bottom - 8):
            continue

        dx = sx - cx
        dy = sy - cy
        if abs(dx) < 0.001 and abs(dy) < 0.001:
            continue

        # Project ray from playfield center onto clamped inner margin box
        scale_x = half_w / abs(dx) if abs(dx) > 0.001 else 9999.0
        scale_y = half_h / abs(dy) if abs(dy) > 0.001 else 9999.0
        t = min(scale_x, scale_y)
        ix = cx + dx * t
        iy = cy + dy * t

        ang = math.atan2(dy, dx)
        tip_len = 13.0 if is_boss else 10.0
        wing_back = 9.0 if is_boss else 7.0
        wing_half = 8.0 if is_boss else 6.0

        cos_a, sin_a = math.cos(ang), math.sin(ang)
        px_a, py_a = -sin_a, cos_a

        p_tip = (ix + cos_a * tip_len, iy + sin_a * tip_len)
        p_left = (ix - cos_a * wing_back + px_a * wing_half, iy - sin_a * wing_back + py_a * wing_half)
        p_right = (ix - cos_a * wing_back - px_a * wing_half, iy - sin_a * wing_back - py_a * wing_half)
        p_notch = (ix - cos_a * (wing_back * 0.4), iy - sin_a * (wing_back * 0.4))

        poly = [p_tip, p_left, p_notch, p_right]
        fill_col = settings.COLOR_AMBER if is_boss else (255, 68, 102)
        rim_col = (255, 51, 85) if is_boss else settings.COLOR_WHITE

        pygame.draw.polygon(surface, settings.COLOR_OUTLINE, poly, 4)
        pygame.draw.polygon(surface, fill_col, poly)
        pygame.draw.polygon(surface, rim_col, poly, 1)


# ---------------------------------------------------------------------------
# Animated Level / Boss Intro Badge (Zero Per-Frame Allocations)
# ---------------------------------------------------------------------------
class LevelIntroBadge:
    """Pre-rendered animated level/boss intro badge (fade-in -> hold -> fade-out)."""

    FADE_IN_TIME = 0.30
    HOLD_END_TIME = 1.65
    TOTAL_DURATION = 2.30

    def __init__(
        self,
        tag: str,
        title: str,
        subtitle: str,
        fonts: dict[str, pygame.font.Font],
        accent_color: tuple[int, int, int] = settings.COLOR_AMBER,
        center_y: int = 166,
    ) -> None:
        self.center_y = center_y
        self.timer = 0.0
        self.is_done = False
        self._alpha = 0
        self._y_offset = 10.0

        tag_surf = fonts["small"].render(tag.upper(), True, accent_color)
        title_surf = fonts["menu"].render(title.upper(), True, settings.COLOR_WHITE)
        sub_surf = fonts["body"].render(subtitle, True, (196, 212, 232))

        panel_w = max(360, tag_surf.get_width() + 64, title_surf.get_width() + 64, sub_surf.get_width() + 64)
        panel_h = 92
        pad_x, pad_y = 10, 10

        # Pre-render complete beveled badge once onto a single SRCALPHA surface
        self._surface = pygame.Surface((panel_w + pad_x * 2, panel_h + pad_y * 2), pygame.SRCALPHA)
        panel_rect = pygame.Rect(pad_x, pad_y, panel_w, panel_h)

        draw_beveled_panel(
            self._surface,
            panel_rect,
            fill_color=(18, 22, 36),
            border_color=accent_color,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=settings.COLOR_BEVEL_SHADOW,
            corner_accents=True,
            accent_color=accent_color,
        )
        draw_corner_brackets(self._surface, panel_rect, accent_color, length=12, thickness=2, pad=5)

        cx = panel_rect.centerx
        self._surface.blit(tag_surf, tag_surf.get_rect(center=(cx, panel_rect.y + 18)))

        rule_w = min(panel_w - 48, max(180, title_surf.get_width() + 24))
        rule_y = panel_rect.y + 30
        pygame.draw.line(self._surface, accent_color, (cx - rule_w // 2, rule_y), (cx + rule_w // 2, rule_y), 1)

        self._surface.blit(title_surf, title_surf.get_rect(center=(cx, panel_rect.y + 49)))
        self._surface.blit(sub_surf, sub_surf.get_rect(center=(cx, panel_rect.y + 73)))

    def update(self, dt: float) -> None:
        """Advance intro badge animation by dt (freezes cleanly when game is paused)."""
        if self.is_done:
            return
        self.timer += dt
        if self.timer < self.FADE_IN_TIME:
            t = self.timer / self.FADE_IN_TIME
            self._alpha = int(round(255.0 * t))
            self._y_offset = 10.0 * (1.0 - t)
        elif self.timer < self.HOLD_END_TIME:
            self._alpha = 255
            self._y_offset = 0.0
        elif self.timer < self.TOTAL_DURATION:
            t = (self.timer - self.HOLD_END_TIME) / (self.TOTAL_DURATION - self.HOLD_END_TIME)
            self._alpha = max(0, int(round(255.0 * (1.0 - t))))
            self._y_offset = -8.0 * t
        else:
            self._alpha = 0
            self.is_done = True

    def draw(self, surface: pygame.Surface) -> None:
        """Blit the pre-rendered badge with its current alpha and vertical offset."""
        if self.is_done or self._alpha <= 0:
            return
        self._surface.set_alpha(self._alpha)
        rect = self._surface.get_rect(center=(settings.SCREEN_WIDTH // 2, int(round(self.center_y + self._y_offset))))
        surface.blit(self._surface, rect)


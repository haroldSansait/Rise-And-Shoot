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
    portal_target: tuple[float, float] | None = None,
    font_small: pygame.font.Font | None = None,
    pulse: float = 0.0,
) -> None:
    """
    Draw crisp beveled directional chevrons at the playfield edges pointing to
    off-screen enemies, Boss, or unlocked Exit Portal.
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

    def _project_edge(wx: float, wy: float) -> tuple[float, float, float] | None:
        sx = wx + ox
        sy = wy + oy
        if (left + 8 <= sx <= right - 8) and (top + 8 <= sy <= bottom - 8):
            return None
        dx = sx - cx
        dy = sy - cy
        if abs(dx) < 0.001 and abs(dy) < 0.001:
            return None
        scale_x = half_w / abs(dx) if abs(dx) > 0.001 else 9999.0
        scale_y = half_h / abs(dy) if abs(dy) > 0.001 else 9999.0
        t = min(scale_x, scale_y)
        return cx + dx * t, cy + dy * t, math.atan2(dy, dx)

    def _draw_chevron(ix: float, iy: float, ang: float, tip_len: float, wing_back: float, wing_half: float,
                      fill_col: tuple[int, int, int], rim_col: tuple[int, int, int]) -> None:
        cos_a, sin_a = math.cos(ang), math.sin(ang)
        px_a, py_a = -sin_a, cos_a
        poly = [
            (ix + cos_a * tip_len, iy + sin_a * tip_len),
            (ix - cos_a * wing_back + px_a * wing_half, iy - sin_a * wing_back + py_a * wing_half),
            (ix - cos_a * (wing_back * 0.4), iy - sin_a * (wing_back * 0.4)),
            (ix - cos_a * wing_back - px_a * wing_half, iy - sin_a * wing_back - py_a * wing_half),
        ]
        pygame.draw.polygon(surface, settings.COLOR_OUTLINE, poly, 4)
        pygame.draw.polygon(surface, fill_col, poly)
        pygame.draw.polygon(surface, rim_col, poly, 1)

    for wx, wy, is_boss in targets:
        proj = _project_edge(wx, wy)
        if proj is None:
            continue
        ix, iy, ang = proj
        _draw_chevron(
            ix, iy, ang,
            tip_len=13.0 if is_boss else 10.0,
            wing_back=9.0 if is_boss else 7.0,
            wing_half=8.0 if is_boss else 6.0,
            fill_col=settings.COLOR_AMBER if is_boss else (255, 68, 102),
            rim_col=(255, 51, 85) if is_boss else settings.COLOR_WHITE,
        )

    if portal_target is not None:
        proj = _project_edge(portal_target[0], portal_target[1])
        if proj is not None:
            ix, iy, ang = proj
            p_boost = (math.sin(pulse * 7.0) + 1.0) * 1.5
            _draw_chevron(
                ix, iy, ang,
                tip_len=14.0 + p_boost,
                wing_back=10.0 + p_boost * 0.5,
                wing_half=9.0 + p_boost * 0.5,
                fill_col=settings.COLOR_CYAN,
                rim_col=settings.COLOR_AMBER,
            )
            if font_small is not None:
                lbl = font_small.render("PORTAL", True, settings.COLOR_AMBER)
                lx = max(36.0, min(settings.LOGICAL_W - 36.0, ix - math.cos(ang) * 26.0))
                ly = max(top + 18.0, min(settings.LOGICAL_H - 16.0, iy - math.sin(ang) * 24.0))
                lbl_rect = lbl.get_rect(center=(int(round(lx)), int(round(ly))))
                pygame.draw.rect(surface, (14, 18, 30), lbl_rect.inflate(8, 4))
                pygame.draw.rect(surface, settings.COLOR_CYAN, lbl_rect.inflate(8, 4), 1)
                surface.blit(lbl, lbl_rect)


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


# ---------------------------------------------------------------------------
# Compact Top-Center Level 1 Tutorial Banner (Zero Per-Frame Allocations)
# ---------------------------------------------------------------------------
class TutorialBanner:
    """Slim single-line top-center Level 1 tutorial strip with pre-rendered surfaces."""

    BAR_HEIGHT = 38
    TOP_OFFSET = settings.HUD_HEIGHT + 10

    def __init__(
        self,
        steps: list[tuple[str, float]],
        clear_text: str,
        fonts: dict[str, pygame.font.Font],
    ) -> None:
        self.steps = steps
        self.step_idx = 0
        self.step_timer = 0.0
        self.active = bool(steps)
        self.precombat_done = not bool(steps)
        self.showing_clear = False
        self._surfaces: list[pygame.Surface] = []
        self._rects: list[pygame.Rect] = []

        total = len(steps)
        small_f = fonts["small"]
        body_f = fonts["body"]
        hud_f = fonts["hud"]
        skip_surf = small_f.render("[TAB] Skip", True, settings.COLOR_TEXT_DIM)

        for idx, (text, _dur) in enumerate(steps):
            num_surf = small_f.render(f"{idx + 1}/{total}", True, settings.COLOR_CYAN)
            msg_surf = body_f.render(text, True, settings.COLOR_WHITE)
            w = min(
                settings.SCREEN_WIDTH - 40,
                16 + num_surf.get_width() + 12 + msg_surf.get_width() + 20 + skip_surf.get_width() + 16,
            )
            h = self.BAR_HEIGHT
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            surf.fill((16, 21, 34, 215))
            pygame.draw.rect(surf, settings.COLOR_CYAN, (0, 0, w, h), 2)
            pygame.draw.line(surf, (120, 236, 255, 160), (2, 2), (w - 3, 2), 1)

            cy = h // 2
            surf.blit(num_surf, num_surf.get_rect(midleft=(16, cy)))
            surf.blit(msg_surf, msg_surf.get_rect(midleft=(16 + num_surf.get_width() + 12, cy)))
            surf.blit(skip_surf, skip_surf.get_rect(midright=(w - 16, cy)))

            self._surfaces.append(surf)
            self._rects.append(surf.get_rect(midtop=(settings.SCREEN_WIDTH // 2, self.TOP_OFFSET)))

        # Pre-rendered gold-bordered post-combat clear prompt
        c_surf = hud_f.render(clear_text, True, settings.COLOR_AMBER)
        cw = min(settings.SCREEN_WIDTH - 40, c_surf.get_width() + 40)
        ch = self.BAR_HEIGHT
        self._clear_surf = pygame.Surface((cw, ch), pygame.SRCALPHA)
        self._clear_surf.fill((22, 20, 18, 220))
        pygame.draw.rect(self._clear_surf, settings.COLOR_AMBER, (0, 0, cw, ch), 2)
        pygame.draw.line(self._clear_surf, (255, 226, 130, 180), (2, 2), (cw - 3, 2), 1)
        self._clear_surf.blit(c_surf, c_surf.get_rect(center=(cw // 2, ch // 2)))
        self._clear_rect = self._clear_surf.get_rect(midtop=(settings.SCREEN_WIDTH // 2, self.TOP_OFFSET))

    @property
    def current_rect(self) -> pygame.Rect | None:
        if not self.active:
            return None
        if self.showing_clear:
            return self._clear_rect
        if 0 <= self.step_idx < len(self._rects):
            return self._rects[self.step_idx]
        return None

    def advance(self) -> bool:
        """Advance to next step. Returns True when the pre-combat tutorial finishes."""
        if not self.active or self.showing_clear or self.precombat_done:
            return False
        if self.step_idx + 1 < len(self.steps):
            self.step_idx += 1
            self.step_timer = 0.0
            return False
        self.finish_precombat()
        return True

    def finish_precombat(self) -> None:
        """End pre-combat tutorial (completed or skipped via TAB)."""
        self.precombat_done = True
        if not self.showing_clear:
            self.active = False

    def show_clear_prompt(self) -> None:
        """Show the gold Sector Clear prompt until player enters the glowing portal."""
        self.precombat_done = True
        self.showing_clear = True
        self.active = True

    def update(self, dt: float) -> bool:
        """Advance timed steps; returns True if the final pre-combat step just completed."""
        if not self.active or self.showing_clear or self.precombat_done:
            return False
        duration = self.steps[self.step_idx][1]
        if duration <= 0.0:
            return False
        self.step_timer += dt
        if self.step_timer >= duration:
            return self.advance()
        return False

    def draw(self, surface: pygame.Surface) -> None:
        """Blit the pre-rendered surface for the active tutorial step or clear prompt."""
        if not self.active:
            return
        if self.showing_clear:
            surface.blit(self._clear_surf, self._clear_rect)
        elif 0 <= self.step_idx < len(self._surfaces):
            surface.blit(self._surfaces[self.step_idx], self._rects[self.step_idx])


# ---------------------------------------------------------------------------
# Low-Health Pixel Vignette & One-Time Red Pulse (Zero Per-Frame Allocations)
# ---------------------------------------------------------------------------
class LowHealthOverlay:
    """Retro stepped pixel-art crimson-black vignette + one-time red surge pulse."""

    PULSE_DURATION = 0.55
    PULSE_SURGE_TIME = 0.08
    VIGNETTE_MAX_ALPHA = 185.0

    def __init__(self, initial_hp: float = 10.0, initial_max_hp: float = 10.0) -> None:
        grid_w, grid_h = 160, 90
        vig_low = pygame.Surface((grid_w, grid_h), pygame.SRCALPHA)
        pulse_low = pygame.Surface((grid_w, grid_h), pygame.SRCALPHA)

        cx = (grid_w - 1) * 0.5
        cy = (grid_h - 1) * 0.5
        for y in range(grid_h):
            ny = (y - cy) / cy
            for x in range(grid_w):
                nx = (x - cx) / cx
                dist = math.hypot(nx, ny)  # 0.0 center, ~1.0 edge, ~1.414 corner
                # Stepped pixel-art vignette rings + subtle overall dimming
                if dist < 0.38:
                    vig_a = 18
                elif dist < 0.58:
                    vig_a = 52
                elif dist < 0.78:
                    vig_a = 105
                elif dist < 0.98:
                    vig_a = 168
                elif dist < 1.18:
                    vig_a = 215
                else:
                    vig_a = 248
                # Blend from deep dark crimson-black at edges toward dark shadow
                red = 26 if dist >= 0.78 else 14
                vig_low.set_at((x, y), (red, 4, 10, vig_a))

                # Crisp stepped crimson pulse concentrated at screen perimeter
                if dist >= 0.55:
                    p_step = 95 if dist < 0.80 else (165 if dist < 1.05 else 225)
                    pulse_low.set_at((x, y), (210, 22, 42, p_step))
                else:
                    pulse_low.set_at((x, y), (180, 16, 32, 30))

        self._vignette_surf = pygame.transform.scale(
            vig_low, (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)
        ).convert_alpha()
        self._pulse_surf = pygame.transform.scale(
            pulse_low, (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)
        ).convert_alpha()

        initially_low = 0.0 < initial_hp <= (initial_max_hp * settings.LOW_HP_THRESHOLD)
        self._was_low = initially_low
        self._pulse_armed = not initially_low
        self._vignette_alpha = self.VIGNETTE_MAX_ALPHA if initially_low else 0.0
        self._pulse_timer = 0.0

    def update(self, dt: float, hp: float, max_hp: float) -> bool:
        """Update vignette fade and one-time pulse; returns True while low-HP active."""
        threshold = max_hp * settings.LOW_HP_THRESHOLD
        is_low = 0.0 < hp <= threshold

        if is_low:
            self._vignette_alpha = min(self.VIGNETTE_MAX_ALPHA, self._vignette_alpha + dt * 420.0)
            if not self._was_low and self._pulse_armed:
                self._pulse_timer = self.PULSE_DURATION
                self._pulse_armed = False
            self._was_low = True
        else:
            self._vignette_alpha = max(0.0, self._vignette_alpha - dt * 380.0)
            if hp > threshold:
                self._was_low = False
                self._pulse_armed = True

        if self._pulse_timer > 0.0:
            self._pulse_timer = max(0.0, self._pulse_timer - dt)

        return is_low

    def draw(self, surface: pygame.Surface) -> None:
        """Draw pre-rendered pixel vignette and optional one-time red pulse."""
        if self._vignette_alpha > 1.0:
            self._vignette_surf.set_alpha(int(round(self._vignette_alpha)))
            surface.blit(self._vignette_surf, (0, 0))

        if self._pulse_timer > 0.0:
            elapsed = self.PULSE_DURATION - self._pulse_timer
            if elapsed < self.PULSE_SURGE_TIME:
                ratio = elapsed / self.PULSE_SURGE_TIME
            else:
                ratio = max(0.0, self._pulse_timer / (self.PULSE_DURATION - self.PULSE_SURGE_TIME))
            pulse_alpha = int(round(170.0 * ratio))
            if pulse_alpha > 0:
                self._pulse_surf.set_alpha(pulse_alpha)
                surface.blit(self._pulse_surf, (0, 0))


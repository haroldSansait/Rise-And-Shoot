"""
Reusable pure-Pygame visual polish systems for Rise and Shoot:
- MotionTrail: lightweight ring-buffer afterimage / velocity motion blur system
- HitBlurController: fast downscale/upscale impact blur + 40ms hit-stop + chromatic echo
- Architectural wall drop-shadow precomputation & rendering
- Dynamic grounded contact shadow drawing
- 9-slice beveled pixel-art speech bubble helper for in-world cutscene dialogue

Strict one-way architecture: imports Python stdlib, pygame, and core.settings ONLY.
"""

import math
import pygame

from core import settings


# ---------------------------------------------------------------------------
# Lightweight Ring-Buffer Motion Blur / Afterimage Trail
# ---------------------------------------------------------------------------
class MotionTrail:
    """Bounded afterimage trail with smooth exponential alpha decay behind fast movers."""

    def __init__(self, max_ghosts: int = 6) -> None:
        self.max_ghosts = max(1, max_ghosts)
        # Each entry: [world_x, world_y, tinted_surface, age, max_age, base_alpha]
        self._ghosts: list[list] = []
        self._emit_cooldown = 0.0

    def clear(self) -> None:
        self._ghosts.clear()
        self._emit_cooldown = 0.0

    def update(self, dt: float) -> None:
        if self._emit_cooldown > 0.0:
            self._emit_cooldown = max(0.0, self._emit_cooldown - dt)
        if not self._ghosts:
            return
        alive: list[list] = []
        for entry in self._ghosts:
            entry[3] += dt
            if entry[3] < entry[4]:
                alive.append(entry)
        self._ghosts = alive

    def emit(
        self,
        world_x: float,
        world_y: float,
        source_surf: pygame.Surface,
        tint: tuple[int, int, int] = (110, 240, 255),
        base_alpha: int = 98,
        max_age: float = 0.20,
        interval: float = 0.036,
        force: bool = False,
    ) -> None:
        """Record a tinted afterimage frame when interval has elapsed (or force=True)."""
        if not force and self._emit_cooldown > 0.0:
            return
        self._emit_cooldown = max(0.01, interval)
        ghost = source_surf.copy()
        ghost.fill((tint[0], tint[1], tint[2], 255), special_flags=pygame.BLEND_RGBA_MULT)
        self._ghosts.append([float(world_x), float(world_y), ghost, 0.0, max(0.04, max_age), base_alpha])
        if len(self._ghosts) > self.max_ghosts:
            self._ghosts.pop(0)

    def draw(
        self,
        surface: pygame.Surface,
        offset: tuple[int, int],
        y_pad: int = 4,
    ) -> None:
        """Draw ghosts oldest-to-newest with smooth exponential alpha decay."""
        ox, oy = offset
        for gx, gy, surf, age, max_age, base_alpha in self._ghosts:
            remain = max(0.0, 1.0 - (age / max_age))
            alpha = int(round(base_alpha * (remain ** 1.65)))
            if alpha <= 4:
                continue
            surf.set_alpha(alpha)
            rect = surf.get_rect(midbottom=(int(round(gx)) + ox, int(round(gy)) + y_pad + oy))
            surface.blit(surf, rect)

    @property
    def active_count(self) -> int:
        return len(self._ghosts)


# ---------------------------------------------------------------------------
# Fast Pure-Pygame Impact Hit Blur + 40ms Hit-Stop + Chromatic Echo
# ---------------------------------------------------------------------------
class HitBlurController:
    """
    Visceral player-damage feedback:
    - 40ms impact hit-stop
    - Fast 1/5-res smoothscale downscale/upscale box blur over world viewport
    - Brief 0.12s horizontal 2-4px chromatic/radial echo + soft crimson rim pulse
    - Zero per-frame Surface allocations; leaves top HUD crisp!
    """

    DURATION = 0.32
    ECHO_DURATION = 0.12
    HITSTOP_DURATION = 0.04
    PEAK_BLUR_ALPHA = 178

    def __init__(self, view_w: int = settings.SCREEN_WIDTH, view_h: int = settings.SCREEN_HEIGHT - settings.HUD_HEIGHT) -> None:
        self.view_w = max(20, view_w)
        self.view_h = max(20, view_h)
        self.small_w = max(16, self.view_w // 5)
        self.small_h = max(16, self.view_h // 5)

        self._small_surf = pygame.Surface((self.small_w, self.small_h)).convert()
        self._blur_surf = pygame.Surface((self.view_w, self.view_h)).convert()
        self._edge_surf = self._build_crimson_edge_pulse(self.view_w, self.view_h)

        self.blur_timer = 0.0
        self.hitstop_timer = 0.0
        self._intensity = 1.0

    @staticmethod
    def _build_crimson_edge_pulse(w: int, h: int) -> pygame.Surface:
        """Pre-bake lightweight crimson edge impact ring once at init."""
        gw, gh = 160, 96
        low = pygame.Surface((gw, gh), pygame.SRCALPHA)
        cx, cy = (gw - 1) * 0.5, (gh - 1) * 0.5
        for y in range(gh):
            ny = (y - cy) / cy
            for x in range(gw):
                nx = (x - cx) / cx
                d = math.hypot(nx, ny)
                if d >= 0.68:
                    t = min(1.0, (d - 0.68) / 0.72)
                    a = int(round(175 * (t * t)))
                    low.set_at((x, y), (235, 34, 62, a))
        return pygame.transform.scale(low, (w, h)).convert_alpha()

    @property
    def active(self) -> bool:
        return self.blur_timer > 0.0

    def trigger(self, intensity: float = 1.0) -> None:
        """Trigger hit blur, chromatic echo, and 40ms impact hit-stop."""
        self.blur_timer = self.DURATION
        self.hitstop_timer = self.HITSTOP_DURATION
        self._intensity = max(0.6, min(1.25, intensity))

    def step_timers(self, dt: float) -> float:
        """
        Advance blur & hit-stop timers.
        Returns effective simulation dt (0.0 during the 40ms hit-stop freeze).
        """
        if self.blur_timer > 0.0:
            self.blur_timer = max(0.0, self.blur_timer - dt)
        if self.hitstop_timer > 0.0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - dt)
            return 0.0
        return dt

    def draw(self, surface: pygame.Surface, viewport_rect: pygame.Rect) -> None:
        """Apply fast downscale/upscale impact blur over viewport_rect (HUD drawn after stays crisp)."""
        if self.blur_timer <= 0.0:
            return
        if viewport_rect.size != (self.view_w, self.view_h):
            return

        ratio = max(0.0, min(1.0, self.blur_timer / self.DURATION))
        elapsed = self.DURATION - self.blur_timer

        # 1. Fast pure-Pygame box blur via 1/5 smoothscale down + smoothscale up
        view_sub = surface.subsurface(viewport_rect)
        pygame.transform.smoothscale(view_sub, (self.small_w, self.small_h), self._small_surf)
        pygame.transform.smoothscale(self._small_surf, (self.view_w, self.view_h), self._blur_surf)

        blur_alpha = int(round(self.PEAK_BLUR_ALPHA * self._intensity * (ratio ** 1.15)))
        blur_alpha = max(0, min(200, blur_alpha))

        prev_clip = surface.get_clip()
        surface.set_clip(viewport_rect)

        if blur_alpha > 2:
            self._blur_surf.set_alpha(blur_alpha)
            surface.blit(self._blur_surf, viewport_rect.topleft)

        # 2. Subtle 2-4px horizontal chromatic/radial echo during first 0.12s
        if elapsed < self.ECHO_DURATION:
            echo_t = 1.0 - (elapsed / self.ECHO_DURATION)
            shift = max(2, int(round(4.0 * echo_t)))
            echo_alpha = int(round(56 * echo_t * self._intensity))
            if echo_alpha > 2:
                self._blur_surf.set_alpha(echo_alpha)
                surface.blit(self._blur_surf, (viewport_rect.x - shift, viewport_rect.y))
                surface.blit(self._blur_surf, (viewport_rect.x + shift, viewport_rect.y))

        # 3. Brief crimson edge impact pulse
        edge_alpha = int(round(118 * (ratio * ratio) * self._intensity))
        if edge_alpha > 2:
            self._edge_surf.set_alpha(min(150, edge_alpha))
            surface.blit(self._edge_surf, viewport_rect.topleft)

        surface.set_clip(prev_clip)


# ---------------------------------------------------------------------------
# Architectural Wall Drop Shadows (Precomputed Once Per Map)
# ---------------------------------------------------------------------------
def compute_wall_drop_shadows(
    grid: list[str],
    wall_chars: tuple[str, ...] = ("#",),
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """
    Precompute world-space (x, y) top-left coordinates for southern overhang
    and eastern rim shadows cast by wall tiles onto adjacent walkable floors.
    """
    ts = settings.TILE_SIZE
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0
    south_shadows: list[tuple[int, int]] = []
    east_shadows: list[tuple[int, int]] = []

    for r in range(rows):
        row_s = grid[r]
        for c in range(cols):
            if row_s[c] not in wall_chars:
                continue
            # Southern cast shadow onto walkable floor directly below
            if r + 1 < rows and grid[r + 1][c] not in wall_chars:
                south_shadows.append((c * ts, settings.HUD_HEIGHT + (r + 1) * ts))
            # Subtle eastern rim shadow onto walkable floor directly right
            if c + 1 < cols and row_s[c + 1] not in wall_chars:
                east_shadows.append(((c + 1) * ts, settings.HUD_HEIGHT + r * ts))

    return south_shadows, east_shadows


def draw_wall_drop_shadows(
    surface: pygame.Surface,
    assets,
    south_shadows: list[tuple[int, int]],
    east_shadows: list[tuple[int, int]],
    offset: tuple[int, int] = (0, 0),
    view_rect: pygame.Rect | None = None,
) -> None:
    """Blit pre-baked wall drop shadow strips onto floor tiles for 2.5D depth."""
    ox, oy = offset
    ts = settings.TILE_SIZE
    s_img = assets.wall_shadow_south
    e_img = assets.wall_shadow_east

    for wx, wy in south_shadows:
        if view_rect is not None:
            if wx + ts < view_rect.left or wx > view_rect.right or wy + 16 < view_rect.top or wy > view_rect.bottom:
                continue
        surface.blit(s_img, (wx + ox, wy + oy))

    for wx, wy in east_shadows:
        if view_rect is not None:
            if wx + 10 < view_rect.left or wx > view_rect.right or wy + ts < view_rect.top or wy > view_rect.bottom:
                continue
        surface.blit(e_img, (wx + ox, wy + oy))


# ---------------------------------------------------------------------------
# Dynamic Grounded Contact Shadow Helper
# ---------------------------------------------------------------------------
def draw_contact_shadow(
    surface: pygame.Surface,
    shadow_surf: pygame.Surface,
    cx: int,
    cy: int,
    scale: float = 1.0,
    alpha: int = 255,
) -> None:
    """Blit a pre-baked multi-ring contact shadow with optional subtle scale/alpha modulation."""
    img = shadow_surf
    if abs(scale - 1.0) > 0.02:
        nw = max(4, int(round(shadow_surf.get_width() * scale)))
        nh = max(4, int(round(shadow_surf.get_height() * scale)))
        img = pygame.transform.scale(shadow_surf, (nw, nh))
    if alpha < 252:
        if img is shadow_surf:
            img = shadow_surf.copy()
        img.set_alpha(max(0, min(255, alpha)))
    surface.blit(img, img.get_rect(center=(cx, cy)))


# ---------------------------------------------------------------------------
# 9-Slice Beveled Pixel-Art Speech Bubble Renderer (Boss Intro Cutscene)
# ---------------------------------------------------------------------------
def draw_speech_bubble(
    surface: pygame.Surface,
    assets,
    rect: pygame.Rect,
    tail_target_x: int,
    border_accent: tuple[int, int, int] | None = None,
) -> None:
    """Render a crisp 9-sliced pixel-art chat bubble with directional downward tail."""
    panel = assets.cutscene["chat_bubble_panel"]
    tail = assets.cutscene["chat_bubble_tail"]
    c = 12  # corner slice size on 48x48 panel
    pw, ph = panel.get_size()
    mid_src_w = pw - c * 2
    mid_src_h = ph - c * 2

    dst_mid_w = max(1, rect.w - c * 2)
    dst_mid_h = max(1, rect.h - c * 2)

    # Corners (unscaled crisp pixels)
    surface.blit(panel, (rect.x, rect.y), (0, 0, c, c))
    surface.blit(panel, (rect.right - c, rect.y), (pw - c, 0, c, c))
    surface.blit(panel, (rect.x, rect.bottom - c), (0, ph - c, c, c))
    surface.blit(panel, (rect.right - c, rect.bottom - c), (pw - c, ph - c, c, c))

    # Edges & center fill
    top_edge = pygame.transform.scale(panel.subsurface((c, 0, mid_src_w, c)), (dst_mid_w, c))
    bot_edge = pygame.transform.scale(panel.subsurface((c, ph - c, mid_src_w, c)), (dst_mid_w, c))
    lft_edge = pygame.transform.scale(panel.subsurface((0, c, c, mid_src_h)), (c, dst_mid_h))
    rgt_edge = pygame.transform.scale(panel.subsurface((pw - c, c, c, mid_src_h)), (c, dst_mid_h))
    center_fill = pygame.transform.scale(panel.subsurface((c, c, mid_src_w, mid_src_h)), (dst_mid_w, dst_mid_h))

    surface.blit(top_edge, (rect.x + c, rect.y))
    surface.blit(bot_edge, (rect.x + c, rect.bottom - c))
    surface.blit(lft_edge, (rect.x, rect.y + c))
    surface.blit(rgt_edge, (rect.right - c, rect.y + c))
    surface.blit(center_fill, (rect.x + c, rect.y + c))

    if border_accent is not None:
        pygame.draw.rect(surface, border_accent, rect.inflate(-4, -4), 2)

    # Directional pointer tail anchored cleanly along the bottom edge toward tail_target_x
    tx = max(rect.x + 24, min(rect.right - 24, tail_target_x))
    surface.blit(tail, tail.get_rect(midtop=(tx, rect.bottom - 5)))


"""
Star Wars-Style Slightly-Tilted Perspective End Credits for Rise and Shoot.

Reads directly from core.settings.CREDITS_* (single source of truth shared
with the in-game Credits page). Pre-renders all typography ONCE onto a high-
clarity SRCALPHA canvas, then projects horizontal scanline strips through a
smooth nonlinear perspective warp receding into a twinkling deep-space
starfield with a top horizon alpha fade and strictly clipped footer separation.
"""

import math
import random
import pygame

from core import settings
from ui.widgets import draw_beveled_panel


class ScrollingCredits:
    """Full-screen perspective-tilted post-boss scrolling credits sequence."""

    BASE_SCROLL_SPEED = 56.0  # canvas px/s
    FAST_MULT = 3.0
    FADE_DURATION = 0.75

    # Perspective crawl geometry (strictly clipped ABOVE bottom footer strip)
    CANVAS_W = 840
    FOOTER_H = 42
    Y_TOP = int(settings.SCREEN_HEIGHT * 0.15)              # 96px distant horizon
    Y_BOTTOM = settings.SCREEN_HEIGHT - FOOTER_H - 4        # 594px cleanly above footer
    STRIP_H = 2                                             # 2px strips for crisp legibility
    SCALE_BOTTOM = 1.06                                     # slight-to-moderate readable tilt
    SCALE_TOP = 0.46
    VISIBLE_CANVAS_SPAN = 540.0                             # canvas px spanned across crawl height

    def __init__(self, assets) -> None:
        self.assets = assets
        self.timer = 0.0
        self.scroll_y = 0.0
        self.fade_out_timer = 0.0
        self.state = "scrolling"  # "scrolling" -> "fading_out" -> "done"

        # Strict non-overlapping crawl & footer layout rects
        self.crawl_rect = pygame.Rect(0, self.Y_TOP, settings.SCREEN_WIDTH, self.Y_BOTTOM - self.Y_TOP)
        self.footer_rect = pygame.Rect(0, settings.SCREEN_HEIGHT - self.FOOTER_H, settings.SCREEN_WIDTH, self.FOOTER_H)

        # Pre-render the entire credits layout ONCE onto a high-clarity SRCALPHA canvas
        self._canvas = self._build_credits_canvas()
        self._canvas_h = self._canvas.get_height()

        # Pre-compute scanline perspective strip table ONCE (pure Pygame, 60 FPS)
        self._strips: list[tuple[int, int, int, float, float, int]] = self._build_perspective_strips()

        # Pre-rendered footer hint, vignette & fade surfaces
        self._fade_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._fade_surf.fill((6, 8, 16))
        self._footer_surf = self._build_footer_bar()

        # Deep-space twinkling starfield & subtle drifting space dust
        rng = random.Random(2026)
        self._stars: list[list] = [
            [
                rng.uniform(0, settings.SCREEN_WIDTH),
                rng.uniform(0, settings.SCREEN_HEIGHT - self.FOOTER_H),
                rng.uniform(0.6, 2.3),
                rng.uniform(0.0, math.tau),
                rng.choice([(180, 205, 245), (255, 228, 172), (125, 228, 255), (230, 236, 250)]),
            ]
            for _ in range(115)
        ]
        self._embers: list[list] = [
            [
                rng.uniform(40, settings.SCREEN_WIDTH - 40),
                rng.uniform(0, settings.SCREEN_HEIGHT - self.FOOTER_H),
                rng.uniform(-10.0, 10.0),
                rng.uniform(-24.0, -8.0),
                rng.choice([settings.COLOR_CYAN, settings.COLOR_AMBER, settings.COLOR_WHITE]),
                rng.randint(1, 2),
            ]
            for _ in range(22)
        ]
        self.reset()

    def _build_footer_bar(self) -> pygame.Surface:
        """Pre-render sleek dark footer strip so crawling text never overlaps controls hint."""
        surf = pygame.Surface((self.footer_rect.w, self.footer_rect.h), pygame.SRCALPHA)
        surf.fill((8, 10, 18, 242))
        pygame.draw.line(surf, (44, 54, 82, 220), (0, 0), (self.footer_rect.w, 0), 1)
        hint = self.assets.fonts["small"].render(
            "[HOLD SPACE / DOWN / CLICK] Fast-Forward (3x)   |   [ESC / TAB / ENTER] Main Menu",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surf.blit(hint, hint.get_rect(center=(self.footer_rect.w // 2, self.footer_rect.h // 2 + 1)))
        return surf

    def _build_credits_canvas(self) -> pygame.Surface:
        """Pre-render all credit typography & closing card ONCE onto an offscreen SRCALPHA canvas."""
        # Slightly bolder, larger fonts for maximum legibility after perspective tilt
        f_title = pygame.font.SysFont("consolas", 56, bold=True)
        f_group = pygame.font.SysFont("consolas", 30, bold=True)
        f_head = pygame.font.SysFont("consolas", 24, bold=True)
        f_role = pygame.font.SysFont("consolas", 20, bold=True)
        f_body = pygame.font.SysFont("consolas", 18, bold=True)
        f_close = pygame.font.SysFont("consolas", 24, bold=True)
        f_sub = pygame.font.SysFont("consolas", 16, bold=True)

        items: list[tuple[str, int, pygame.Surface | None, tuple[int, int, int] | None]] = []
        y = 32

        # 1. Title & Group Header
        items.append(("surf", y, f_title.render(settings.CREDITS_TITLE, True, settings.COLOR_AMBER), None))
        y += 66
        items.append(("surf", y, f_group.render(f"A GAME BY {settings.CREDITS_GROUP}", True, settings.COLOR_CYAN), None))
        y += 46
        items.append(("rule", y, None, settings.COLOR_AMBER))
        y += 58

        # 2. All canonical shared sections from core.settings.CREDITS_SECTIONS
        for heading, color, lines in settings.CREDITS_SECTIONS:
            items.append(("surf", y, f_head.render(heading, True, color), None))
            y += 32
            items.append(("rule", y, None, color))
            y += 30
            is_team = heading.startswith("DEVELOPMENT")
            for line in lines:
                font = f_role if (is_team and "—" in line) else f_body
                col = settings.COLOR_WHITE if is_team else (240, 224, 178)
                items.append(("surf", y, font.render(line, True, col), None))
                y += 34 if is_team else 28
            y += 46

        # 3. Closing Card baked directly onto canvas so it glides smoothly into deep space
        y += 36
        closing_y = y
        y += 160

        canvas = pygame.Surface((self.CANVAS_W, y), pygame.SRCALPHA)
        cx = self.CANVAS_W // 2

        for kind, offset_y, surf_obj, color in items:
            if kind == "surf" and surf_obj is not None:
                canvas.blit(surf_obj, surf_obj.get_rect(center=(cx, offset_y)))
            elif kind == "rule" and color is not None:
                pygame.draw.line(canvas, color, (cx - 250, offset_y), (cx + 250, offset_y), 3)

        card = pygame.Rect(0, 0, 620, 118)
        card.center = (cx, closing_y + 52)
        draw_beveled_panel(
            canvas,
            card,
            fill_color=(16, 22, 38),
            border_color=settings.COLOR_AMBER,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(10, 12, 22),
            corner_accents=True,
            accent_color=settings.COLOR_CYAN,
        )
        thanks = f_close.render(settings.CREDITS_CLOSING, True, settings.COLOR_AMBER)
        grp = f_sub.render(f"— {settings.CREDITS_GROUP}  //  ALL SECTORS SECURED —", True, settings.COLOR_CYAN)
        canvas.blit(thanks, thanks.get_rect(center=(cx, card.y + 42)))
        canvas.blit(grp, grp.get_rect(center=(cx, card.y + 82)))

        return canvas

    def _build_perspective_strips(self) -> list[tuple[int, int, int, float, float, int]]:
        """
        Precompute horizontal scanline projection parameters from Y_TOP to Y_BOTTOM:
        Each entry: (screen_y, dst_w, dst_x, u_top, u_bot, alpha)
        using pinhole perspective foreshortening u(s) = ((S_b / scale(s)) - 1) / ((S_b / S_t) - 1).
        """
        strips: list[tuple[int, int, int, float, float, int]] = []
        proj_h = float(max(1, self.Y_BOTTOM - self.Y_TOP))
        inv_ratio_span = (self.SCALE_BOTTOM / self.SCALE_TOP) - 1.0
        cx = settings.SCREEN_WIDTH // 2

        def depth_u(s: float) -> float:
            s_c = max(0.0, min(1.0, s))
            sc = self.SCALE_BOTTOM + (self.SCALE_TOP - self.SCALE_BOTTOM) * s_c
            return ((self.SCALE_BOTTOM / sc) - 1.0) / inv_ratio_span

        for screen_y in range(self.Y_TOP, self.Y_BOTTOM, self.STRIP_H):
            y_mid = screen_y + self.STRIP_H * 0.5
            s_mid = (self.Y_BOTTOM - y_mid) / proj_h
            s_top = (self.Y_BOTTOM - screen_y) / proj_h
            s_bot = (self.Y_BOTTOM - min(self.Y_BOTTOM, screen_y + self.STRIP_H)) / proj_h

            scale = self.SCALE_BOTTOM + (self.SCALE_TOP - self.SCALE_BOTTOM) * s_mid
            dst_w = max(4, int(round(self.CANVAS_W * scale)))
            dst_x = cx - dst_w // 2

            u_top = depth_u(s_top)
            u_bot = depth_u(s_bot)

            # Smooth fade-out across top ~22% toward horizon + gentle bottom edge entry
            if s_mid > 0.78:
                fade_t = max(0.0, (1.0 - s_mid) / 0.22)
                alpha = int(round(255.0 * (fade_t ** 1.35)))
            elif s_mid < 0.03:
                alpha = int(round(255.0 * max(0.0, s_mid / 0.03)))
            else:
                alpha = 255

            if alpha > 3:
                strips.append((screen_y, dst_w, dst_x, u_top, u_bot, alpha))

        return strips

    def reset(self) -> None:
        self.timer = 0.0
        self.scroll_y = 0.0
        self.fade_out_timer = 0.0
        self.state = "scrolling"

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Press ESC / TAB / ENTER at any time to return cleanly to Main Menu."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_TAB, pygame.K_RETURN):
                self.assets.play_sfx("ui_select")
                self.state = "done"
                return "done"
        return None

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper | None = None) -> str | None:
        """Advance starfield, space dust, and perspective crawl. Returns 'done' when finished."""
        if self.state == "done":
            return "done"

        self.timer += dt
        max_star_y = settings.SCREEN_HEIGHT - self.FOOTER_H

        for e in self._embers:
            e[0] += e[2] * dt
            e[1] += e[3] * dt
            if e[1] < -6.0:
                e[1] = max_star_y + 4.0
            if e[0] < 10.0:
                e[0] = settings.SCREEN_WIDTH - 10.0
            elif e[0] > settings.SCREEN_WIDTH - 10.0:
                e[0] = 10.0

        fast = False
        if keys is not None and (keys[pygame.K_SPACE] or keys[pygame.K_DOWN]):
            fast = True
        try:
            if pygame.mouse.get_pressed()[0]:
                fast = True
        except pygame.error:
            pass

        if self.state == "scrolling":
            speed = self.BASE_SCROLL_SPEED * (self.FAST_MULT if fast else 1.0)
            self.scroll_y += speed * dt
            # Auto-finish once the very bottom of the credits canvas vanishes past the upper horizon
            end_scroll = self._canvas_h + self.VISIBLE_CANVAS_SPAN + 30.0
            if self.scroll_y >= end_scroll:
                self.state = "fading_out"
                self.fade_out_timer = self.FADE_DURATION

        elif self.state == "fading_out":
            self.fade_out_timer -= dt * (2.0 if fast else 1.0)
            if self.fade_out_timer <= 0.0:
                self.state = "done"
                return "done"

        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((6, 8, 16))

        # 1. Atmospheric twinkling deep-space starfield + drifting space dust
        for sx, sy, spd, phase, col in self._stars:
            tw = 0.50 + 0.50 * math.sin(self.timer * spd + phase)
            c = (int(col[0] * tw), int(col[1] * tw), int(col[2] * tw))
            sz = 2 if spd > 1.75 else 1
            pygame.draw.rect(surface, c, (int(sx), int(sy), sz, sz))

        for ex, ey, _, _, col, sz in self._embers:
            pygame.draw.rect(surface, col, (int(ex), int(ey), sz, sz))

        # 2. Star Wars slightly-tilted perspective crawl strictly clipped ABOVE footer strip
        surface.set_clip(self.crawl_rect)
        span = self.VISIBLE_CANVAS_SPAN
        canvas = self._canvas
        canvas_h = self._canvas_h
        canvas_w = self.CANVAS_W
        strip_h = self.STRIP_H
        scroll_y = self.scroll_y

        for screen_y, dst_w, dst_x, u_top, u_bot, alpha in self._strips:
            # Top of screen strip maps to farther-ahead canvas row (smaller src_y); bottom to nearer (larger src_y)
            src_y0 = int(round(scroll_y - u_top * span))
            src_y1 = int(round(scroll_y - u_bot * span))
            if src_y1 <= src_y0:
                src_y1 = src_y0 + 1
            if src_y1 <= 0 or src_y0 >= canvas_h:
                continue

            c_y0 = max(0, src_y0)
            c_y1 = min(canvas_h, src_y1)
            src_h = c_y1 - c_y0
            if src_h <= 0:
                continue

            sub = canvas.subsurface((0, c_y0, canvas_w, src_h))
            scaled = pygame.transform.smoothscale(sub, (dst_w, strip_h))
            if alpha < 254:
                scaled.set_alpha(alpha)
            surface.blit(scaled, (dst_x, screen_y))

        surface.set_clip(None)

        # 3. Clean bottom controls footer strip (zero overlap with crawling credits!)
        surface.blit(self._footer_surf, self.footer_rect.topleft)

        # 4. Smooth fade-in at start & fade-out at end
        fade_a = 0
        if self.timer < self.FADE_DURATION:
            fade_a = int(round(255.0 * (1.0 - self.timer / self.FADE_DURATION)))
        elif self.state == "fading_out":
            fade_a = int(round(255.0 * (1.0 - max(0.0, self.fade_out_timer) / self.FADE_DURATION)))
        if fade_a > 2:
            self._fade_surf.set_alpha(max(0, min(255, fade_a)))
            surface.blit(self._fade_surf, (0, 0))

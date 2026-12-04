"""
Post-Boss Scrolling Credits Sequence for Rise and Shoot.

Reads directly from core.settings.CREDITS_* (single source of truth shared
with the in-game Credits page). Features an atmospheric starfield, drifting
cyan/gold embers, movie-style vertical dt scroll, 3x fast-forward hold
(SPACE / DOWN / Left Mouse), instant skip (ESC / TAB / ENTER), and a gentle
pause + fade-out on the closing thank-you card before returning to Main Menu.
"""

import math
import random
import pygame

from core import settings
from ui.widgets import draw_beveled_panel


class ScrollingCredits:
    """Full-screen movie-style post-boss scrolling credits sequence."""

    BASE_SCROLL_SPEED = 48.0  # px/s
    FAST_MULT = 3.0
    END_HOLD_DURATION = 2.5
    FADE_DURATION = 0.75

    def __init__(self, assets) -> None:
        self.assets = assets
        self.timer = 0.0
        self.scroll_y = 0.0
        self.end_hold_timer = 0.0
        self.fade_out_timer = 0.0
        self.state = "scrolling"  # "scrolling" -> "holding" -> "fading_out" -> "done"

        # Build pre-laid-out credit rows from the canonical shared settings registry
        self._items: list[tuple[str, int, pygame.Surface | None, tuple[int, int, int] | None]] = []
        self._closing_center_offset = 0
        self._build_layout()

        # Pre-rendered atmospheric vignette & fade surface
        self._fade_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._fade_surf.fill((6, 8, 16))
        self._vignette = self._build_vignette()

        # Starfield & drifting cyan/gold embers
        rng = random.Random(2026)
        self._stars: list[list] = [
            [
                rng.uniform(0, settings.SCREEN_WIDTH),
                rng.uniform(0, settings.SCREEN_HEIGHT),
                rng.uniform(0.6, 2.2),
                rng.uniform(0.0, math.tau),
                rng.choice([(170, 195, 235), (255, 224, 168), (110, 225, 255)]),
            ]
            for _ in range(95)
        ]
        self._embers: list[list] = [
            [
                rng.uniform(40, settings.SCREEN_WIDTH - 40),
                rng.uniform(0, settings.SCREEN_HEIGHT),
                rng.uniform(-12.0, 12.0),
                rng.uniform(-34.0, -14.0),
                rng.choice([settings.COLOR_CYAN, settings.COLOR_AMBER, settings.COLOR_WHITE]),
                rng.randint(2, 3),
            ]
            for _ in range(28)
        ]
        self.reset()

    @staticmethod
    def _build_vignette() -> pygame.Surface:
        w, h = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for thickness, alpha in ((58, 38), (34, 58), (16, 84)):
            pygame.draw.rect(surf, (6, 8, 16, alpha), (0, 0, w, thickness))
            pygame.draw.rect(surf, (6, 8, 16, alpha), (0, h - thickness, w, thickness))
            pygame.draw.rect(surf, (6, 8, 16, alpha), (0, 0, thickness, h))
            pygame.draw.rect(surf, (6, 8, 16, alpha), (w - thickness, 0, thickness, h))
        return surf

    def _build_layout(self) -> None:
        """Pre-render all credit typography rows ONCE using core.settings.CREDITS_*."""
        self._items.clear()
        y = 0

        # Title & Group Emblem
        title_s = self.assets.fonts["title"].render(settings.CREDITS_TITLE, True, settings.COLOR_CYAN)
        self._items.append(("surf", y, title_s, None))
        y += 62

        grp_s = self.assets.fonts["heading"].render(f"A GAME BY {settings.CREDITS_GROUP}", True, settings.COLOR_AMBER)
        self._items.append(("surf", y, grp_s, None))
        y += 44
        self._items.append(("rule", y, None, settings.COLOR_CYAN))
        y += 58

        # Canonical shared sections (team roles + BGM + SFX + art + thanks)
        for heading, color, lines in settings.CREDITS_SECTIONS:
            h_surf = self.assets.fonts["menu"].render(heading, True, color)
            self._items.append(("surf", y, h_surf, None))
            y += 30
            self._items.append(("rule", y, None, color))
            y += 28
            for line in lines:
                is_role_line = "—" in line and heading.startswith("DEVELOPMENT")
                font = self.assets.fonts["hud"] if is_role_line else self.assets.fonts["body"]
                col = settings.COLOR_WHITE if is_role_line else (196, 206, 226)
                l_surf = font.render(line, True, col)
                self._items.append(("surf", y, l_surf, None))
                y += 30 if is_role_line else 25
            y += 42

        # Final Closing Card (scrolls cleanly to vertical center and holds 2.5s!)
        y += 52
        self._closing_center_offset = y + 36
        self._items.append(("closing", y, None, settings.COLOR_AMBER))

    def reset(self) -> None:
        self.timer = 0.0
        self.scroll_y = 0.0
        self.end_hold_timer = 0.0
        self.fade_out_timer = 0.0
        self.state = "scrolling"

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Press ESC / TAB / ENTER at any time to skip cleanly back to Main Menu."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_TAB, pygame.K_RETURN):
                self.assets.play_sfx("ui_select")
                self.state = "done"
                return "done"
        return None

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper | None = None) -> str | None:
        """Advance starfield, embers, and vertical credits roll. Returns 'done' when finished."""
        if self.state == "done":
            return "done"

        self.timer += dt

        # Update drifting embers
        for e in self._embers:
            e[0] += e[2] * dt
            e[1] += e[3] * dt
            if e[1] < -10.0:
                e[1] = settings.SCREEN_HEIGHT + 10.0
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
            # Stop scroll when the closing card settles dead center vertically
            target_scroll = (settings.SCREEN_HEIGHT + 40) + self._closing_center_offset - (settings.SCREEN_HEIGHT // 2)
            if self.scroll_y >= target_scroll:
                self.scroll_y = float(target_scroll)
                self.state = "holding"
                self.end_hold_timer = self.END_HOLD_DURATION

        elif self.state == "holding":
            self.end_hold_timer -= dt * (2.5 if fast else 1.0)
            if self.end_hold_timer <= 0.0:
                self.state = "fading_out"
                self.fade_out_timer = self.FADE_DURATION

        elif self.state == "fading_out":
            self.fade_out_timer -= dt
            if self.fade_out_timer <= 0.0:
                self.state = "done"
                return "done"

        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((8, 10, 20))
        cx = settings.SCREEN_WIDTH // 2

        # 1. Atmospheric twinkling starfield + drifting cyan/gold embers
        for sx, sy, spd, phase, col in self._stars:
            tw = 0.55 + 0.45 * math.sin(self.timer * spd + phase)
            c = (int(col[0] * tw), int(col[1] * tw), int(col[2] * tw))
            sz = 2 if spd > 1.7 else 1
            pygame.draw.rect(surface, c, (int(sx), int(sy), sz, sz))

        for ex, ey, _, _, col, sz in self._embers:
            pygame.draw.rect(surface, col, (int(ex), int(ey), sz, sz))

        # 2. Scrolling typography & closing emblem
        base_y = settings.SCREEN_HEIGHT + 40 - self.scroll_y
        for kind, offset_y, surf_obj, color in self._items:
            draw_y = int(round(base_y + offset_y))
            if draw_y < -140 or draw_y > settings.SCREEN_HEIGHT + 140:
                continue

            if kind == "surf" and surf_obj is not None:
                surface.blit(surf_obj, surf_obj.get_rect(center=(cx, draw_y)))
            elif kind == "rule" and color is not None:
                pygame.draw.line(surface, color, (cx - 210, draw_y), (cx + 210, draw_y), 2)
            elif kind == "closing":
                card = pygame.Rect(0, 0, 560, 118)
                card.center = (cx, draw_y + 36)
                draw_beveled_panel(
                    surface,
                    card,
                    fill_color=(16, 22, 38),
                    border_color=settings.COLOR_AMBER,
                    highlight_color=settings.COLOR_BEVEL_LIGHT,
                    shadow_color=(10, 12, 22),
                    corner_accents=True,
                    accent_color=settings.COLOR_CYAN,
                )
                thanks = self.assets.fonts["menu"].render(settings.CREDITS_CLOSING, True, settings.COLOR_AMBER)
                grp = self.assets.fonts["small"].render(
                    f"— {settings.CREDITS_GROUP}  //  ALL SECTORS SECURED —",
                    True,
                    settings.COLOR_CYAN,
                )
                surface.blit(thanks, thanks.get_rect(center=(cx, card.y + 42)))
                surface.blit(grp, grp.get_rect(center=(cx, card.y + 82)))

        # 3. Subtle vignette & bottom control hint
        surface.blit(self._vignette, (0, 0))
        hint = self.assets.fonts["small"].render(
            "[HOLD SPACE / DOWN / CLICK] Fast-Forward (3x)   |   [ESC / TAB / ENTER] Main Menu",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(hint, hint.get_rect(center=(cx, settings.SCREEN_HEIGHT - 18)))

        # 4. Smooth fade-in at start & fade-out at end
        fade_a = 0
        if self.timer < self.FADE_DURATION:
            fade_a = int(round(255.0 * (1.0 - self.timer / self.FADE_DURATION)))
        elif self.state == "fading_out":
            fade_a = int(round(255.0 * (1.0 - max(0.0, self.fade_out_timer) / self.FADE_DURATION)))
        if fade_a > 2:
            self._fade_surf.set_alpha(max(0, min(255, fade_a)))
            surface.blit(self._fade_surf, (0, 0))


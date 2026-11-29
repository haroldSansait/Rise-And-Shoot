"""
Modal overlay screens (PauseScreen, GameOverScreen, VictoryScreen) for Rise and Shoot.

Returns action strings ('resume', 'restart', 'retry', 'main_menu') to main.py
rather than mutating global game state directly. Zero per-frame Surface/Font allocations.
"""

import pygame

from core import settings
from ui.widgets import draw_arcade_button, draw_beveled_panel


# ---------------------------------------------------------------------------
# Reusable Modal Overlay Base
# ---------------------------------------------------------------------------
class _OverlayMenu:
    """Reusable keyboard + mouse beveled arcade overlay panel."""

    def __init__(
        self,
        assets,
        title: str,
        subtitle: str,
        options: list[tuple[str, str]],
        veil_rgba: tuple[int, int, int, int],
        accent_color: tuple[int, int, int],
    ) -> None:
        self.assets = assets
        self.title = title
        self.subtitle = subtitle
        self.options = options
        self.veil_rgba = veil_rgba
        self.accent_color = accent_color
        self.selected_index = 0
        self.timer = 0.0

        # Pre-allocate translucent veil once to avoid per-frame allocations
        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill(self.veil_rgba)

        # Pre-compute panel & button rects for deterministic hit-testing
        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        panel_h = 224 + len(self.options) * 64
        self._panel_rect = pygame.Rect(0, 0, 510, panel_h)
        self._panel_rect.center = (cx, cy)

        self._button_rects: list[pygame.Rect] = []
        btn_w, btn_h = 276, 48
        start_y = self._panel_rect.top + 156
        for idx in range(len(self.options)):
            r = pygame.Rect(0, 0, btn_w, btn_h)
            r.center = (cx, start_y + idx * 62)
            self._button_rects.append(r)

    def reset(self) -> None:
        self.selected_index = 0
        self.timer = 0.0

    def update(self, dt: float) -> None:
        self.timer += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % len(self.options)
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % len(self.options)
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.assets.play_sfx("ui_select")
                return self.options[self.selected_index][1]
        elif event.type == pygame.MOUSEMOTION:
            for idx, rect in enumerate(self._button_rects):
                if rect.inflate(16, 4).collidepoint(event.pos):
                    if self.selected_index != idx:
                        self.selected_index = idx
                        self.assets.play_sfx("ui_move")
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self._button_rects):
                if rect.inflate(16, 4).collidepoint(event.pos):
                    self.selected_index = idx
                    self.assets.play_sfx("ui_select")
                    return self.options[idx][1]
        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._veil, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        panel = self._panel_rect

        draw_beveled_panel(
            surface,
            panel,
            fill_color=(22, 26, 42),
            border_color=self.accent_color,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 15, 24),
            corner_accents=True,
            accent_color=self.accent_color,
        )

        # Header accent bar
        header_bar = pygame.Rect(panel.x + 14, panel.y + 14, panel.w - 28, 52)
        pygame.draw.rect(surface, (16, 20, 34), header_bar)
        pygame.draw.rect(surface, self.accent_color, (header_bar.x, header_bar.bottom - 2, header_bar.w, 2))

        title_shadow = self.assets.fonts["heading"].render(self.title, True, settings.COLOR_OUTLINE)
        title_surf = self.assets.fonts["heading"].render(self.title, True, self.accent_color)
        surface.blit(title_shadow, title_shadow.get_rect(center=(cx + 2, header_bar.centery + 2)))
        surface.blit(title_surf, title_surf.get_rect(center=header_bar.center))

        if self.subtitle:
            sub_surf = self.assets.fonts["body"].render(self.subtitle, True, settings.COLOR_TEXT_DIM)
            surface.blit(sub_surf, sub_surf.get_rect(center=(cx, panel.top + 96)))

        for idx, (label, _) in enumerate(self.options):
            draw_arcade_button(
                surface,
                self._button_rects[idx],
                label,
                self.assets.fonts["menu"],
                selected=(idx == self.selected_index),
                timer=self.timer,
                accent_color=self.accent_color,
            )


# ---------------------------------------------------------------------------
# Concrete Overlay Screens
# ---------------------------------------------------------------------------
class PauseScreen(_OverlayMenu):
    """Drawn over frozen gameplay on Esc; Resume restores exact state."""

    def __init__(self, assets) -> None:
        super().__init__(
            assets=assets,
            title="PAUSED",
            subtitle="Press ESC or select Resume to continue",
            options=[
                ("Resume", "resume"),
                ("Restart", "restart"),
                ("Main Menu", "main_menu"),
            ],
            veil_rgba=(10, 12, 20, 185),
            accent_color=settings.COLOR_CYAN,
        )

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.assets.play_sfx("ui_select")
                return "resume"
            if event.key == pygame.K_m:
                self.assets.toggle_mute()
                return None
        return super().handle_event(event)

    def draw(self, surface: pygame.Surface) -> None:
        super().draw(surface)
        mute_label = "[M] SFX: MUTED" if self.assets.muted else "[M] SFX: ON"
        mute_col = settings.COLOR_AMBER if self.assets.muted else settings.COLOR_LIME
        hint_surf = self.assets.fonts["small"].render(f"{mute_label}   |   [F11] FULLSCREEN", True, mute_col)
        surface.blit(
            hint_surf,
            hint_surf.get_rect(center=(self._panel_rect.centerx, self._panel_rect.bottom - 20)),
        )


class GameOverScreen(_OverlayMenu):
    """Triggered when player lives reach 0."""

    def __init__(self, assets) -> None:
        super().__init__(
            assets=assets,
            title="MISSION FAILED",
            subtitle="Your defender fell to the Jaredian forces.",
            options=[
                ("Retry", "retry"),
                ("Main Menu", "main_menu"),
            ],
            veil_rgba=(42, 10, 18, 198),
            accent_color=settings.COLOR_CRIMSON,
        )


class VictoryScreen(_OverlayMenu):
    """Triggered when the Jaredian General is defeated and Jared's Mask is claimed."""

    def __init__(self, assets) -> None:
        super().__init__(
            assets=assets,
            title="VICTORY!",
            subtitle="The Jaredian General has fallen. All sectors secured!",
            options=[
                ("Main Menu", "main_menu"),
            ],
            veil_rgba=(12, 22, 36, 212),
            accent_color=settings.COLOR_AMBER,
        )
        # Slightly taller panel so the Jared's Mask trophy badge fits cleanly above the button
        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 530, 354)
        self._panel_rect.center = (cx, cy)
        self._button_rects[0].center = (cx, self._panel_rect.bottom - 76)

    def draw(self, surface: pygame.Surface, has_jareds_mask: bool = True) -> None:
        super().draw(surface)
        cx = self._panel_rect.centerx

        # Glowing "LOOT OBTAINED: JARED'S MASK" trophy callout badge
        if has_jareds_mask:
            badge_rect = pygame.Rect(0, 0, 390, 62)
            badge_rect.center = (cx, self._panel_rect.top + 166)
            pygame.draw.rect(surface, (28, 22, 36), badge_rect)
            pygame.draw.rect(surface, settings.COLOR_AMBER, badge_rect, 2)

            frames = self.assets.jareds_mask_frames
            m_img = frames[int(self.timer * 6.0) % len(frames)]
            surface.blit(m_img, m_img.get_rect(midleft=(badge_rect.x + 14, badge_rect.centery)))

            l1 = self.assets.fonts["hud"].render("LOOT OBTAINED: JARED'S MASK", True, settings.COLOR_AMBER)
            l2 = self.assets.fonts["small"].render("Now displayed on the Sanctuary Lobby Trophy Stand!", True, settings.COLOR_CYAN)
            surface.blit(l1, (badge_rect.x + 70, badge_rect.y + 10))
            surface.blit(l2, (badge_rect.x + 70, badge_rect.y + 35))

        credits_txt = self.assets.fonts["small"].render(
            "INVASION ENDED  //  All unlocks & trophy preserved in session",
            True,
            settings.COLOR_CYAN,
        )
        surface.blit(
            credits_txt,
            credits_txt.get_rect(center=(cx, self._panel_rect.bottom - 22)),
        )


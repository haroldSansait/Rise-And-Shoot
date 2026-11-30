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
                ("Controls", "controls"),
                ("Settings", "settings"),
                ("Main Menu", "main_menu"),
            ],
            veil_rgba=(10, 12, 20, 185),
            accent_color=settings.COLOR_CYAN,
        )
        # Compact vertical rhythm so all 5 pause buttons fit comfortably
        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 510, 480)
        self._panel_rect.center = (cx, cy)
        self._button_rects = []
        start_y = self._panel_rect.top + 146
        for idx in range(len(self.options)):
            r = pygame.Rect(0, 0, 276, 44)
            r.center = (cx, start_y + idx * 56)
            self._button_rects.append(r)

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
        # Dynamically size loot box & Victory panel so icon + full text fit with zero overflow
        self._loot_title_surf = self.assets.fonts["hud"].render("LOOT OBTAINED: JARED'S MASK", True, settings.COLOR_AMBER)
        self._loot_sub_surf = self.assets.fonts["small"].render(
            "Now displayed on the Sanctuary Lobby Trophy Stand!", True, settings.COLOR_CYAN
        )
        icon_w = self.assets.jareds_mask_frames[0].get_width()
        max_text_w = max(self._loot_title_surf.get_width(), self._loot_sub_surf.get_width())
        badge_w = max(480, icon_w + max_text_w + 56)
        panel_w = max(580, badge_w + 64)

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, panel_w, 360)
        self._panel_rect.center = (cx, cy)
        self._loot_badge_rect = pygame.Rect(0, 0, badge_w, 66)
        self._loot_badge_rect.center = (cx, self._panel_rect.top + 168)
        self._button_rects[0].center = (cx, self._panel_rect.bottom - 76)

    def draw(self, surface: pygame.Surface, has_jareds_mask: bool = True) -> None:
        super().draw(surface)
        cx = self._panel_rect.centerx

        # Glowing "LOOT OBTAINED: JARED'S MASK" trophy callout badge (dynamically sized, zero overflow)
        if has_jareds_mask:
            badge_rect = self._loot_badge_rect
            pygame.draw.rect(surface, (28, 22, 36), badge_rect)
            pygame.draw.rect(surface, settings.COLOR_AMBER, badge_rect, 2)

            frames = self.assets.jareds_mask_frames
            m_img = frames[int(self.timer * 6.0) % len(frames)]
            icon_rect = m_img.get_rect(midleft=(badge_rect.x + 16, badge_rect.centery))
            surface.blit(m_img, icon_rect)

            text_x = icon_rect.right + 16
            surface.blit(self._loot_title_surf, (text_x, badge_rect.y + 11))
            surface.blit(self._loot_sub_surf, (text_x, badge_rect.y + 38))

        credits_txt = self.assets.fonts["small"].render(
            "INVASION ENDED  //  All unlocks & trophy preserved in session",
            True,
            settings.COLOR_CYAN,
        )
        surface.blit(
            credits_txt,
            credits_txt.get_rect(center=(cx, self._panel_rect.bottom - 22)),
        )


# ---------------------------------------------------------------------------
# Settings Overlay Screen (Music Volume, SFX Volume, Fullscreen Toggle)
# ---------------------------------------------------------------------------
class SettingsScreen:
    """Interactive beveled Settings modal with Music/SFX volume sliders & Fullscreen toggle."""

    ROW_MUSIC = 0
    ROW_SFX = 1
    ROW_FULLSCREEN = 2
    ROW_RESET = 3
    ROW_BACK = 4
    TOTAL_ROWS = 5

    def __init__(self, assets) -> None:
        self.assets = assets
        self.selected_index = 0
        self.timer = 0.0
        self._dragging_row: int | None = None
        self._confirm_reset = False
        self._reset_done_timer = 0.0

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill((10, 14, 24, 205))

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 580, 468)
        self._panel_rect.center = (cx, cy)

        # Slider & row geometry
        slider_x = self._panel_rect.x + 228
        slider_w = 248
        self._music_bar = pygame.Rect(slider_x, self._panel_rect.y + 108, slider_w, 22)
        self._sfx_bar = pygame.Rect(slider_x, self._panel_rect.y + 168, slider_w, 22)
        self._fs_rect = pygame.Rect(slider_x, self._panel_rect.y + 226, 160, 34)
        self._reset_rect = pygame.Rect(0, 0, 340, 38)
        self._reset_rect.center = (cx, self._panel_rect.y + 306)
        self._back_rect = pygame.Rect(0, 0, 240, 44)
        self._back_rect.center = (cx, self._panel_rect.bottom - 56)

        self._row_hit_rects = [
            pygame.Rect(self._panel_rect.x + 24, self._panel_rect.y + 94, self._panel_rect.w - 48, 48),
            pygame.Rect(self._panel_rect.x + 24, self._panel_rect.y + 154, self._panel_rect.w - 48, 48),
            pygame.Rect(self._panel_rect.x + 24, self._panel_rect.y + 218, self._panel_rect.w - 48, 48),
            self._reset_rect,
            self._back_rect,
        ]

    def reset(self) -> None:
        self.selected_index = 0
        self.timer = 0.0
        self._dragging_row = None
        self._confirm_reset = False
        self._reset_done_timer = 0.0

    def update(self, dt: float) -> None:
        self.timer += dt
        if self._reset_done_timer > 0.0:
            self._reset_done_timer = max(0.0, self._reset_done_timer - dt)

    def _apply_slider_x(self, row: int, mouse_x: int, play_preview: bool = False) -> None:
        bar = self._music_bar if row == self.ROW_MUSIC else self._sfx_bar
        ratio = max(0.0, min(1.0, (mouse_x - bar.x) / float(max(1, bar.w))))
        snapped = round(ratio * 20) / 20.0  # Clean 5% steps
        if row == self.ROW_MUSIC:
            self.assets.set_music_volume(snapped)
        else:
            prev = self.assets.sfx_volume
            self.assets.set_sfx_volume(snapped)
            if play_preview and abs(snapped - prev) > 0.001:
                self.assets.play_sfx("ui_move")

    def _trigger_reset_click(self) -> str | None:
        """Two-click confirmation for resetting campaign progress."""
        if not self._confirm_reset:
            self._confirm_reset = True
            self.assets.play_sfx("ui_move")
            return None
        self._confirm_reset = False
        self._reset_done_timer = 2.0
        self.assets.play_sfx("ui_select")
        return "reset_progress"

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Return 'toggle_fullscreen', 'reset_progress', 'back', or None."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._confirm_reset = False
                self.assets.play_sfx("ui_select")
                return "back"
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % self.TOTAL_ROWS
                if self.selected_index != self.ROW_RESET:
                    self._confirm_reset = False
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % self.TOTAL_ROWS
                if self.selected_index != self.ROW_RESET:
                    self._confirm_reset = False
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                if self.selected_index == self.ROW_MUSIC:
                    self.assets.set_music_volume(self.assets.music_volume - 0.05)
                elif self.selected_index == self.ROW_SFX:
                    self.assets.set_sfx_volume(self.assets.sfx_volume - 0.05)
                    self.assets.play_sfx("ui_move")
                elif self.selected_index == self.ROW_FULLSCREEN:
                    self.assets.play_sfx("ui_select")
                    return "toggle_fullscreen"
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                if self.selected_index == self.ROW_MUSIC:
                    self.assets.set_music_volume(self.assets.music_volume + 0.05)
                elif self.selected_index == self.ROW_SFX:
                    self.assets.set_sfx_volume(self.assets.sfx_volume + 0.05)
                    self.assets.play_sfx("ui_move")
                elif self.selected_index == self.ROW_FULLSCREEN:
                    self.assets.play_sfx("ui_select")
                    return "toggle_fullscreen"
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.selected_index == self.ROW_FULLSCREEN:
                    self.assets.play_sfx("ui_select")
                    return "toggle_fullscreen"
                if self.selected_index == self.ROW_RESET:
                    return self._trigger_reset_click()
                if self.selected_index == self.ROW_BACK:
                    self._confirm_reset = False
                    self.assets.play_sfx("ui_select")
                    return "back"

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._music_bar.inflate(14, 14).collidepoint(event.pos):
                self._confirm_reset = False
                self.selected_index = self.ROW_MUSIC
                self._dragging_row = self.ROW_MUSIC
                self._apply_slider_x(self.ROW_MUSIC, event.pos[0])
            elif self._sfx_bar.inflate(14, 14).collidepoint(event.pos):
                self._confirm_reset = False
                self.selected_index = self.ROW_SFX
                self._dragging_row = self.ROW_SFX
                self._apply_slider_x(self.ROW_SFX, event.pos[0], play_preview=True)
            elif self._fs_rect.inflate(10, 6).collidepoint(event.pos):
                self._confirm_reset = False
                self.selected_index = self.ROW_FULLSCREEN
                self.assets.play_sfx("ui_select")
                return "toggle_fullscreen"
            elif self._reset_rect.inflate(12, 4).collidepoint(event.pos):
                self.selected_index = self.ROW_RESET
                return self._trigger_reset_click()
            elif self._back_rect.inflate(16, 4).collidepoint(event.pos):
                self._confirm_reset = False
                self.selected_index = self.ROW_BACK
                self.assets.play_sfx("ui_select")
                return "back"

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging_row = None

        elif event.type == pygame.MOUSEMOTION:
            if self._dragging_row is not None:
                self._apply_slider_x(self._dragging_row, event.pos[0], play_preview=(self._dragging_row == self.ROW_SFX))
            else:
                for idx, rect in enumerate(self._row_hit_rects):
                    if rect.collidepoint(event.pos):
                        if self.selected_index != idx:
                            self.selected_index = idx
                            if idx != self.ROW_RESET:
                                self._confirm_reset = False
                            self.assets.play_sfx("ui_move")
                        break
        return None

    def _draw_slider(
        self,
        surface: pygame.Surface,
        row_idx: int,
        label: str,
        bar_rect: pygame.Rect,
        value: float,
        fill_col: tuple[int, int, int],
    ) -> None:
        focused = (self.selected_index == row_idx)
        lbl_col = settings.COLOR_CYAN if focused else settings.COLOR_WHITE
        prefix = "> " if focused else "  "
        lbl_surf = self.assets.fonts["hud"].render(f"{prefix}{label}", True, lbl_col)
        surface.blit(lbl_surf, (self._panel_rect.x + 34, bar_rect.y + 1))

        # Slider trough
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, bar_rect.inflate(4, 4))
        pygame.draw.rect(surface, (16, 20, 34), bar_rect)
        fill_w = int(bar_rect.w * max(0.0, min(1.0, value)))
        if fill_w > 0:
            pygame.draw.rect(surface, fill_col, (bar_rect.x, bar_rect.y, fill_w, bar_rect.h))
            pygame.draw.rect(surface, settings.COLOR_WHITE, (bar_rect.x, bar_rect.y, fill_w, 3))
        pygame.draw.rect(surface, settings.COLOR_CYAN if focused else settings.COLOR_WALL_TOP, bar_rect, 2)

        # Chunky knob handle
        knob_x = bar_rect.x + fill_w
        knob = pygame.Rect(0, 0, 12, bar_rect.h + 8)
        knob.center = (knob_x, bar_rect.centery)
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, knob.inflate(2, 2))
        pygame.draw.rect(surface, settings.COLOR_WHITE if focused else settings.COLOR_SHIELD_FILL, knob)

        pct_surf = self.assets.fonts["hud"].render(f"{int(round(value * 100)):3d}%", True, lbl_col)
        surface.blit(pct_surf, (bar_rect.right + 16, bar_rect.y + 1))

    def draw(self, surface: pygame.Surface, is_fullscreen: bool = False) -> None:
        surface.blit(self._veil, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        panel = self._panel_rect

        draw_beveled_panel(
            surface,
            panel,
            fill_color=(20, 26, 42),
            border_color=settings.COLOR_CYAN,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 15, 24),
            corner_accents=True,
            accent_color=settings.COLOR_AMBER,
        )

        # Header bar
        hdr = pygame.Rect(panel.x + 14, panel.y + 14, panel.w - 28, 52)
        pygame.draw.rect(surface, (14, 18, 32), hdr)
        pygame.draw.rect(surface, settings.COLOR_CYAN, (hdr.x, hdr.bottom - 2, hdr.w, 2))
        t_surf = self.assets.fonts["heading"].render("SETTINGS", True, settings.COLOR_CYAN)
        surface.blit(t_surf, t_surf.get_rect(center=hdr.center))

        # Rows 0 & 1: Music & SFX Volume Sliders
        self._draw_slider(surface, self.ROW_MUSIC, "MUSIC VOL", self._music_bar, self.assets.music_volume, settings.COLOR_CYAN)
        self._draw_slider(surface, self.ROW_SFX, "SFX VOL", self._sfx_bar, self.assets.sfx_volume, settings.COLOR_AMBER)

        # Row 2: Fullscreen Toggle
        fs_focus = (self.selected_index == self.ROW_FULLSCREEN)
        fs_lbl = self.assets.fonts["hud"].render(
            f"{'> ' if fs_focus else '  '}FULLSCREEN",
            True,
            settings.COLOR_CYAN if fs_focus else settings.COLOR_WHITE,
        )
        surface.blit(fs_lbl, (panel.x + 34, self._fs_rect.y + 7))

        fs_col = settings.COLOR_LIME if is_fullscreen else settings.COLOR_TEXT_DIM
        draw_beveled_panel(
            surface,
            self._fs_rect,
            fill_color=(28, 42, 64) if fs_focus else (22, 28, 46),
            border_color=settings.COLOR_CYAN if fs_focus else settings.COLOR_WALL_TOP,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 16, 26),
        )
        fs_txt = self.assets.fonts["hud"].render("ON  [F11]" if is_fullscreen else "OFF  [F11]", True, fs_col)
        surface.blit(fs_txt, fs_txt.get_rect(center=self._fs_rect.center))

        # Row 3: Reset Progress (2-click confirmation)
        rst_focus = (self.selected_index == self.ROW_RESET)
        if self._confirm_reset:
            rst_label = "CLICK AGAIN TO CONFIRM RESET"
            rst_border = settings.COLOR_AMBER
            rst_fill = (66, 28, 32)
            rst_txt_col = settings.COLOR_AMBER
        elif self._reset_done_timer > 0.0:
            rst_label = "PROGRESS RESET!"
            rst_border = settings.COLOR_LIME
            rst_fill = (24, 46, 34)
            rst_txt_col = settings.COLOR_LIME
        else:
            rst_label = "RESET PROGRESS"
            rst_border = settings.COLOR_CRIMSON if rst_focus else (160, 56, 72)
            rst_fill = (46, 22, 30) if rst_focus else (32, 20, 28)
            rst_txt_col = settings.COLOR_WHITE if rst_focus else (255, 130, 148)

        draw_beveled_panel(
            surface,
            self._reset_rect,
            fill_color=rst_fill,
            border_color=rst_border,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 10, 16),
        )
        rst_surf = self.assets.fonts["small"].render(rst_label, True, rst_txt_col)
        surface.blit(rst_surf, rst_surf.get_rect(center=self._reset_rect.center))

        # Row 4: Back Button
        draw_arcade_button(
            surface,
            self._back_rect,
            "Back",
            self.assets.fonts["menu"],
            selected=(self.selected_index == self.ROW_BACK),
            timer=self.timer,
            accent_color=settings.COLOR_CYAN,
        )

        hint = self.assets.fonts["small"].render(
            "Left/Right or Drag Sliders  |  Enter/Click: Toggle  |  Esc: Back",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(hint, hint.get_rect(center=(cx, panel.bottom - 16)))


# ---------------------------------------------------------------------------
# Credits Overlay Screen (Development Team, BGM, SFX & Art Credits)
# ---------------------------------------------------------------------------
class CreditsScreen:
    """Scrollable beveled arcade Credits screen displaying team & asset licenses."""

    SECTIONS = [
        ("DEVELOPMENT TEAM", settings.COLOR_AMBER, [
            "Vinz Avila",
            "Dale Clarence Mago",
            "Harold Kent Sansait",
            "Mark Joseph Songcog",
        ]),
        ("BACKGROUND MUSIC (BGM)", settings.COLOR_CYAN, [
            "8bit Bossa  —  Joth  (CC0)",
            "Battle in the Winter  —  jobromedia  (CC-BY 3.0)",
            "Orbital Colossus  —  Matthew Pablo  (CC-BY 3.0)",
        ]),
        ("SOUND EFFECTS (SFX)", settings.COLOR_LIME, [
            "RPG Pixel SFX Pack (35 cues)  —  Helton Yan  (CC-BY 4.0)",
        ]),
        ("SPRITES, TILES & VFX", settings.COLOR_VIOLET, [
            "16-bit pixel art generated with Gemini (Neon)",
            "Baked offline via tools/generate_assets.py   (CC0)",
        ]),
    ]

    def __init__(self, assets) -> None:
        self.assets = assets
        self.timer = 0.0
        self.scroll_y = 0.0
        self.max_scroll = 90.0

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill((10, 14, 24, 212))

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 680, 500)
        self._panel_rect.center = (cx, cy)
        self._content_rect = pygame.Rect(
            self._panel_rect.x + 22,
            self._panel_rect.y + 76,
            self._panel_rect.w - 44,
            self._panel_rect.h - 156,
        )
        self._back_rect = pygame.Rect(0, 0, 240, 44)
        self._back_rect.center = (cx, self._panel_rect.bottom - 44)
        self._back_hovered = False

    def reset(self) -> None:
        self.timer = 0.0
        self.scroll_y = 0.0
        self._back_hovered = False

    def update(self, dt: float) -> None:
        self.timer += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Return 'back' on Esc/Enter/Space/Click Back, or scroll on Up/Down/Wheel."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.assets.play_sfx("ui_select")
                return "back"
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.scroll_y = min(self.max_scroll, self.scroll_y + 28.0)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.scroll_y = max(0.0, self.scroll_y - 28.0)
        elif event.type == pygame.MOUSEWHEEL:
            self.scroll_y = max(0.0, min(self.max_scroll, self.scroll_y - event.y * 28.0))
        elif event.type == pygame.MOUSEMOTION:
            self._back_hovered = self._back_rect.inflate(16, 4).collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._back_rect.inflate(16, 4).collidepoint(event.pos):
                self.assets.play_sfx("ui_select")
                return "back"
        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._veil, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        panel = self._panel_rect

        draw_beveled_panel(
            surface,
            panel,
            fill_color=(20, 24, 40),
            border_color=settings.COLOR_AMBER,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 14, 24),
            corner_accents=True,
            accent_color=settings.COLOR_CYAN,
        )

        # Header
        hdr = pygame.Rect(panel.x + 14, panel.y + 14, panel.w - 28, 50)
        pygame.draw.rect(surface, (14, 18, 32), hdr)
        pygame.draw.rect(surface, settings.COLOR_AMBER, (hdr.x, hdr.bottom - 2, hdr.w, 2))
        t_surf = self.assets.fonts["heading"].render("CREDITS & LICENSES", True, settings.COLOR_AMBER)
        surface.blit(t_surf, t_surf.get_rect(center=hdr.center))

        # Clipped scrollable credits content box
        pygame.draw.rect(surface, (14, 18, 30), self._content_rect)
        pygame.draw.rect(surface, settings.COLOR_WALL_TOP, self._content_rect, 1)
        surface.set_clip(self._content_rect)

        y = self._content_rect.y + 16 - int(round(self.scroll_y))
        for heading, color, lines in self.SECTIONS:
            h_surf = self.assets.fonts["hud"].render(heading, True, color)
            surface.blit(h_surf, h_surf.get_rect(center=(cx, y + 8)))
            pygame.draw.line(surface, color, (cx - 180, y + 22), (cx + 180, y + 22), 1)
            y += 32
            for line in lines:
                l_surf = self.assets.fonts["body"].render(line, True, settings.COLOR_WHITE)
                surface.blit(l_surf, l_surf.get_rect(center=(cx, y + 6)))
                y += 22
            y += 14

        total_h = (y + int(round(self.scroll_y))) - self._content_rect.y
        self.max_scroll = float(max(0, total_h - self._content_rect.h + 12))
        surface.set_clip(None)

        draw_arcade_button(
            surface,
            self._back_rect,
            "Back",
            self.assets.fonts["menu"],
            selected=True,
            timer=self.timer,
            accent_color=settings.COLOR_CYAN if self._back_hovered else settings.COLOR_AMBER,
            nudge=0,
        )

        hint = self.assets.fonts["small"].render(
            "Up/Down or Wheel: Scroll  |  Esc / Enter / Click: Main Menu",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(hint, hint.get_rect(center=(cx, panel.bottom - 12)))


# ---------------------------------------------------------------------------
# Controls Overlay Screen (Movement & Combat, Lobby, Menus & System)
# ---------------------------------------------------------------------------
class ControlsScreen:
    """Clean beveled arcade Controls reference modal accessible from Main Menu & Pause."""

    GROUPS = [
        ("MOVEMENT & COMBAT", settings.COLOR_CYAN, [
            ("WASD / Arrow Keys", "Move (8-Way)"),
            ("Space", "Fire (Auto-Aim Nearest Enemy)"),
            ("Left Click", "Fire (Manual Mouse Aim)"),
            ("Q / Right Click / Scroll", "Switch Weapon"),
            ("E / Left Shift", "Ability (Shift: MJ Dash)"),
        ]),
        ("SANCTUARY LOBBY", settings.COLOR_AMBER, [
            ("E / Enter / Left Click", "Possess Vessel"),
            ("G", "Eject Back to Ghost"),
        ]),
        ("MENUS & SYSTEM", settings.COLOR_LIME, [
            ("Arrows / WASD + Enter / Mouse", "Navigate & Select"),
            ("Esc", "Pause / Back"),
            ("M", "Toggle Audio Mute"),
            ("F11 / Alt+Enter", "Toggle Fullscreen"),
        ]),
    ]

    def __init__(self, assets) -> None:
        self.assets = assets
        self.timer = 0.0
        self._back_hovered = False

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill((10, 14, 24, 212))

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 700, 540)
        self._panel_rect.center = (cx, cy)
        self._back_rect = pygame.Rect(0, 0, 220, 40)
        self._back_rect.center = (cx, self._panel_rect.bottom - 42)

    def reset(self) -> None:
        self.timer = 0.0
        self._back_hovered = False

    def update(self, dt: float) -> None:
        self.timer += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Return 'back' on Esc/Enter/Space or clicking the Back button."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.assets.play_sfx("ui_select")
                return "back"
        elif event.type == pygame.MOUSEMOTION:
            self._back_hovered = self._back_rect.inflate(16, 4).collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._back_rect.inflate(16, 4).collidepoint(event.pos):
                self.assets.play_sfx("ui_select")
                return "back"
        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._veil, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        panel = self._panel_rect

        draw_beveled_panel(
            surface,
            panel,
            fill_color=(20, 24, 40),
            border_color=settings.COLOR_CYAN,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 14, 24),
            corner_accents=True,
            accent_color=settings.COLOR_AMBER,
        )

        # Header
        hdr = pygame.Rect(panel.x + 14, panel.y + 12, panel.w - 28, 46)
        pygame.draw.rect(surface, (14, 18, 32), hdr)
        pygame.draw.rect(surface, settings.COLOR_CYAN, (hdr.x, hdr.bottom - 2, hdr.w, 2))
        t_surf = self.assets.fonts["heading"].render("CONTROLS", True, settings.COLOR_CYAN)
        surface.blit(t_surf, t_surf.get_rect(center=hdr.center))

        # Grouped keybindings
        y = hdr.bottom + 14
        key_col_x = panel.x + 32
        desc_col_x = panel.x + 318

        for group_title, color, rows in self.GROUPS:
            g_surf = self.assets.fonts["hud"].render(group_title, True, color)
            surface.blit(g_surf, (key_col_x, y))
            pygame.draw.line(surface, color, (key_col_x, y + 21), (panel.right - 32, y + 21), 1)
            y += 27
            for key_label, action_desc in rows:
                pill = pygame.Rect(key_col_x, y - 1, 266, 20)
                pygame.draw.rect(surface, (14, 18, 30), pill)
                pygame.draw.rect(surface, settings.COLOR_WALL_TOP, pill, 1)
                k_surf = self.assets.fonts["small"].render(key_label, True, settings.COLOR_WHITE)
                surface.blit(k_surf, k_surf.get_rect(midleft=(pill.x + 8, pill.centery)))

                d_surf = self.assets.fonts["body"].render(action_desc, True, settings.COLOR_TEXT_DIM)
                surface.blit(d_surf, (desc_col_x, y))
                y += 24
            y += 8

        draw_arcade_button(
            surface,
            self._back_rect,
            "Back",
            self.assets.fonts["menu"],
            selected=True,
            timer=self.timer,
            accent_color=settings.COLOR_AMBER if self._back_hovered else settings.COLOR_CYAN,
            nudge=0,
        )

        hint = self.assets.fonts["small"].render(
            "Esc / Enter / Click Back to return",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(hint, hint.get_rect(center=(cx, panel.bottom - 11)))


"""
Shared 16-bit beveled arcade UI helpers and overlay screens
(PauseScreen, GameOverScreen, VictoryScreen) for Rise and Shoot.

Zero per-frame Surface/Font allocations. Supports primary keyboard navigation
(Arrows / WASD + Enter + Esc) plus additive mouse hover & left-click.
"""

import math
import pygame

import settings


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
# Overlay Modal Screens (Pause, Game Over, Victory)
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
    """Triggered when the Jaredian General is defeated."""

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

    def draw(self, surface: pygame.Surface) -> None:
        super().draw(surface)
        credits_txt = self.assets.fonts["small"].render(
            "INVASION ENDED  //  All unlocks preserved in Level Select",
            True,
            settings.COLOR_CYAN,
        )
        surface.blit(
            credits_txt,
            credits_txt.get_rect(center=(self._panel_rect.centerx, self._panel_rect.bottom - 22)),
        )

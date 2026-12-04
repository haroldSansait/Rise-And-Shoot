"""
Modal overlay screens (PauseScreen, GameOverScreen, VictoryScreen) for Rise and Shoot.

Returns action strings ('resume', 'restart', 'retry', 'main_menu') to main.py
rather than mutating global game state directly. Zero per-frame Surface/Font allocations.
"""

import math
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


# ---------------------------------------------------------------------------
# Shared GTA-Style Slow-Motion "WASTED" Death Sequence Controller
# ---------------------------------------------------------------------------
class WastedSequence:
    """
    Reusable pure-Pygame GTA-style death sequence shared by Level and BossFight:
      Phase A ("slowmo", ~1.40s): slow-motion ramp -> 0.18x, subtle camera zoom -> 1.12x,
        smooth color drain 0.0 -> 0.85, radial vignette fade-in, sfx_wasted_slowmo + BGM duck.
      Phase B ("impact", 0.35s): bright white impact flash (0.22s) + sfx_wasted_sting,
        locked high-contrast B&W (desat = 1.0) + strong radial vignette, horizontal dark
        charcoal band across vertical center with punchy crimson "WASTED" banner (1.18x -> 1.0x).
      Phase C ("prompt"): fades in bottom-center restart / menu prompts with strict input guard
        so keys/clicks held at the moment of death never accidentally skip the sequence.
    """

    SLOWMO_DURATION = 1.40
    FLASH_DURATION = 0.22
    BANNER_SCALE_DURATION = 0.22
    PROMPT_DELAY = 0.35
    PROMPT_FADE_DURATION = 0.35
    ZOOM_TARGET = 1.12

    def __init__(self, assets) -> None:
        self.assets = assets
        self.active = False
        self.phase = "inactive"  # "inactive" | "slowmo" | "impact" | "prompt"
        self.timer = 0.0
        self.phase_timer = 0.0
        self.time_scale = 1.0
        self.desat = 0.0
        self.zoom = 1.0
        self.vignette_alpha = 0.0
        self.flash_alpha = 0.0
        self.banner_scale = 1.0
        self.prompt_alpha = 0.0

        w, h = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        self.world_surf = pygame.Surface((w, h)).convert()
        self._gray_surf = pygame.Surface((w, h)).convert()
        self._vignette_surf = self._build_radial_vignette(w, h)
        self._flash_surf = pygame.Surface((w, h)).convert()
        self._flash_surf.fill((255, 255, 255))
        self._contrast_veil = pygame.Surface((w, h), pygame.SRCALPHA)
        self._contrast_veil.fill((10, 12, 16, 42))

        # Horizontal semi-transparent charcoal band across vertical center
        band_h = 114
        self._band_surf = pygame.Surface((w, band_h), pygame.SRCALPHA)
        self._band_surf.fill((14, 16, 22, 186))
        pygame.draw.rect(self._band_surf, (6, 8, 12, 220), (0, 0, w, 3))
        pygame.draw.rect(self._band_surf, (6, 8, 12, 220), (0, band_h - 3, w, 3))

        # Pre-rendered crisp, high-contrast crimson "WASTED" wordmark with clear letter spacing
        self._wasted_word = self._build_wasted_wordmark()

        # Pre-rendered bottom-center Phase C prompt card (well below center banner)
        self._prompt_surf = self._build_prompt_card()
        self._prompt_rect = self._prompt_surf.get_rect(midbottom=(w // 2, h - 24))

    @staticmethod
    def _build_wasted_wordmark() -> pygame.Surface:
        """Render authentic 16-bit arcade pixel-art 'SKILL ISSUE' wordmark (integer 8x scale)."""
        glyphs = {
            "S": [
                ".###.",
                "#...#",
                "#....",
                ".###.",
                "....#",
                "#...#",
                ".###.",
            ],
            "K": [
                "#...#",
                "#..#.",
                "#.#..",
                "##...",
                "#.#..",
                "#..#.",
                "#...#",
            ],
            "I": [
                ".###.",
                "..#..",
                "..#..",
                "..#..",
                "..#..",
                "..#..",
                ".###.",
            ],
            "L": [
                "#....",
                "#....",
                "#....",
                "#....",
                "#....",
                "#....",
                "#####",
            ],
            "U": [
                "#...#",
                "#...#",
                "#...#",
                "#...#",
                "#...#",
                "#...#",
                ".###.",
            ],
            "E": [
                "#####",
                "#....",
                "#....",
                "####.",
                "#....",
                "#....",
                "#####",
            ],
            " ": [
                "...",
                "...",
                "...",
                "...",
                "...",
                "...",
                "...",
            ],
        }
        text = "SKILL ISSUE"
        spacing = 1
        glyph_h = 7
        total_w = sum(len(glyphs[ch][0]) for ch in text) + spacing * (len(text) - 1)

        pad = 2
        nat_w = total_w + pad * 2
        nat_h = glyph_h + pad * 2 + 1  # +1 for pixel drop shadow
        native = pygame.Surface((nat_w, nat_h), pygame.SRCALPHA)

        # 3-tone 16-bit crimson bevel shading per pixel row
        row_colors = [
            (255, 118, 126, 255),
            (248, 72, 84, 255),
            (232, 40, 54, 255),
            (224, 34, 48, 255),
            (204, 28, 42, 255),
            (182, 22, 36, 255),
            (156, 16, 28, 255),
        ]

        x = pad
        for ch in text:
            rows = glyphs[ch]
            for ry, row_str in enumerate(rows):
                col = row_colors[ry]
                for rx, bit in enumerate(row_str):
                    if bit == "#":
                        native.set_at((x + rx, pad + ry), col)
            x += len(rows[0]) + spacing

        # Bake crisp 1px dark pixel outline + 1px drop shadow at native pixel resolution
        outlined = pygame.Surface((nat_w, nat_h), pygame.SRCALPHA)
        for py in range(nat_h):
            for px in range(nat_w):
                if native.get_at((px, py)).a > 0:
                    if px + 1 < nat_w and py + 2 < nat_h:
                        outlined.set_at((px + 1, py + 2), (8, 6, 10, 235))
        for py in range(nat_h):
            for px in range(nat_w):
                if native.get_at((px, py)).a > 0:
                    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                        nx, ny = px + ox, py + oy
                        if 0 <= nx < nat_w and 0 <= ny < nat_h and native.get_at((nx, ny)).a == 0:
                            outlined.set_at((nx, ny), (14, 10, 14, 255))
        outlined.blit(native, (0, 0))

        # Integer nearest-neighbor 8x upscale -> razor-sharp 8x8 pixel blocks (zero blur!)
        scale = 8
        return pygame.transform.scale(outlined, (nat_w * scale, nat_h * scale)).convert_alpha()

    @staticmethod
    def _build_radial_vignette(w: int, h: int) -> pygame.Surface:
        """Pre-render smooth dark radial edge vignette once at init (pure Pygame, zero numpy)."""
        lw, lh = 160, 108
        low = pygame.Surface((lw, lh), pygame.SRCALPHA)
        cx, cy = (lw - 1) * 0.5, (lh - 1) * 0.5
        for y in range(lh):
            ny = (y - cy) / cy
            for x in range(lw):
                nx = (x - cx) / cx
                d = math.hypot(nx * 0.92, ny * 1.02)
                if d > 0.52:
                    t = min(1.0, (d - 0.52) / 0.82)
                    alpha = int(round(242 * (t ** 1.75)))
                    low.set_at((x, y), (4, 6, 10, min(245, alpha)))
        return pygame.transform.smoothscale(low, (w, h)).convert_alpha()

    def _build_prompt_card(self) -> pygame.Surface:
        line1 = self.assets.fonts["hud"].render("Click anywhere to restart", True, settings.COLOR_WHITE)
        line2 = self.assets.fonts["body"].render("Press [ESC] to go back to menu", True, settings.COLOR_TEXT_DIM)
        pad_x, pad_y = 28, 12
        cw = max(line1.get_width(), line2.get_width()) + pad_x * 2
        ch = line1.get_height() + line2.get_height() + pad_y * 2 + 6
        surf = pygame.Surface((cw, ch), pygame.SRCALPHA)
        pygame.draw.rect(surf, (12, 14, 20, 210), (0, 0, cw, ch))
        pygame.draw.rect(surf, (190, 48, 60, 220), (0, 0, cw, ch), 2)
        surf.blit(line1, line1.get_rect(centerx=cw // 2, top=pad_y))
        surf.blit(line2, line2.get_rect(centerx=cw // 2, top=pad_y + line1.get_height() + 6))
        return surf

    def reset(self) -> None:
        self.active = False
        self.phase = "inactive"
        self.timer = 0.0
        self.phase_timer = 0.0
        self.time_scale = 1.0
        self.desat = 0.0
        self.zoom = 1.0
        self.vignette_alpha = 0.0
        self.flash_alpha = 0.0
        self.banner_scale = 1.0
        self.prompt_alpha = 0.0
        self.assets.set_bgm_duck(1.0)

    def trigger(self) -> None:
        """Enter Phase A slow-mo death drop once when player HP hits 0."""
        if self.active:
            return
        self.active = True
        self.phase = "slowmo"
        self.timer = 0.0
        self.phase_timer = 0.0
        self.time_scale = 0.55
        self.desat = 0.0
        self.zoom = 1.0
        self.vignette_alpha = 0.0
        self.flash_alpha = 0.0
        self.banner_scale = 1.18
        self.prompt_alpha = 0.0
        self.assets.set_low_hp_muffle(False, immediate=True)
        self.assets.set_bgm_duck(0.22)
        self.assets.play_sfx("sfx_wasted_slowmo")

    def update(self, dt: float) -> float:
        """Advance Phase A -> B -> C timers and return effective slow-mo simulation dt."""
        if not self.active:
            return dt

        self.timer += dt
        self.phase_timer += dt

        if self.phase == "slowmo":
            u = min(1.0, self.phase_timer / max(0.01, self.SLOWMO_DURATION))
            ease_out = 1.0 - (1.0 - u) ** 2
            ease_cubic = 1.0 - (1.0 - u) ** 3
            self.time_scale = 0.55 + (0.18 - 0.55) * ease_out
            self.zoom = 1.0 + (self.ZOOM_TARGET - 1.0) * ease_cubic
            self.desat = 0.85 * u
            self.vignette_alpha = 165.0 * u
            self.assets.set_bgm_duck(0.22 - 0.14 * u)

            if self.phase_timer >= self.SLOWMO_DURATION:
                self.phase = "impact"
                self.phase_timer = 0.0
                self.time_scale = 0.04
                self.zoom = self.ZOOM_TARGET
                self.desat = 1.0
                self.vignette_alpha = 235.0
                self.flash_alpha = 235.0
                self.banner_scale = 1.18
                self.assets.set_bgm_duck(0.05)
                self.assets.play_sfx("sfx_wasted_sting")

        elif self.phase == "impact":
            self.time_scale = 0.04
            self.zoom = self.ZOOM_TARGET
            self.desat = 1.0
            self.vignette_alpha = 235.0
            flash_u = min(1.0, self.phase_timer / max(0.01, self.FLASH_DURATION))
            self.flash_alpha = 235.0 * ((1.0 - flash_u) ** 1.6)
            sc_u = min(1.0, self.phase_timer / max(0.01, self.BANNER_SCALE_DURATION))
            self.banner_scale = 1.18 + (1.0 - 1.18) * (1.0 - (1.0 - sc_u) ** 3)

            if self.phase_timer >= self.PROMPT_DELAY:
                self.phase = "prompt"
                self.phase_timer = 0.0
                self.flash_alpha = 0.0
                self.banner_scale = 1.0
                self.time_scale = 0.02

        elif self.phase == "prompt":
            self.time_scale = 0.02
            self.zoom = self.ZOOM_TARGET
            self.desat = 1.0
            self.vignette_alpha = 235.0
            self.flash_alpha = 0.0
            self.banner_scale = 1.0
            self.prompt_alpha = min(255.0, (self.phase_timer / max(0.01, self.PROMPT_FADE_DURATION)) * 255.0)

        return dt * self.time_scale

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Strict input guard: ignores clicks/keys until Phase C prompts are active."""
        if not self.active or self.phase != "prompt":
            return None
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.assets.play_sfx("ui_select")
            self.assets.set_bgm_duck(1.0)
            return "restart"
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.assets.play_sfx("ui_select")
            self.assets.set_bgm_duck(1.0)
            return "main_menu"
        return None

    def draw_composite(
        self,
        dest_surface: pygame.Surface,
        focus_screen_pos: tuple[float, float],
        viewport_rect: pygame.Rect,
    ) -> None:
        """
        Composite `self.world_surf` onto `dest_surface` with clamped zoom on `viewport_rect`,
        smooth pure-Pygame grayscale desaturation, radial vignette, flash, WASTED band & prompts.
        """
        # 1. Blit world (with gentle clamped zoom over playfield viewport, zero black gaps)
        dest_surface.blit(self.world_surf, (0, 0))
        z = max(1.0, float(self.zoom))
        if z > 1.002:
            vw, vh = viewport_rect.w, viewport_rect.h
            crop_w = max(160, int(round(vw / z)))
            crop_h = max(96, int(round(vh / z)))
            fx, fy = focus_screen_pos
            crop_x = int(round(fx - crop_w * 0.5))
            crop_y = int(round(fy - crop_h * 0.5))
            crop_x = max(viewport_rect.left, min(viewport_rect.right - crop_w, crop_x))
            crop_y = max(viewport_rect.top, min(viewport_rect.bottom - crop_h, crop_y))
            crop_rect = pygame.Rect(crop_x, crop_y, crop_w, crop_h)
            zoomed = pygame.transform.scale(self.world_surf.subsurface(crop_rect), (vw, vh))
            dest_surface.blit(zoomed, viewport_rect.topleft)

        # 2. Smooth grayscale desaturation (pure Pygame, zero numpy)
        if self.desat > 0.01:
            if hasattr(pygame.transform, "grayscale"):
                pygame.transform.grayscale(dest_surface, self._gray_surf)
                a = min(255, int(round(self.desat * 255.0)))
                self._gray_surf.set_alpha(a)
                dest_surface.blit(self._gray_surf, (0, 0))
                if self.desat >= 0.99:
                    dest_surface.blit(self._contrast_veil, (0, 0))
            else:
                self._contrast_veil.set_alpha(int(round(self.desat * 150.0)))
                dest_surface.blit(self._contrast_veil, (0, 0))

        # 3. Radial dark vignette around screen edges
        if self.vignette_alpha > 2.0:
            self._vignette_surf.set_alpha(min(255, int(round(self.vignette_alpha))))
            dest_surface.blit(self._vignette_surf, (0, 0))

        # 4. Impact flash (Phase B peak)
        if self.flash_alpha > 2.0:
            self._flash_surf.set_alpha(min(255, int(round(self.flash_alpha))))
            dest_surface.blit(self._flash_surf, (0, 0))

        # 5. Center dark charcoal band + bold crimson "WASTED" wordmark (Phase B & C)
        if self.phase in ("impact", "prompt"):
            cx = settings.SCREEN_WIDTH // 2
            cy = settings.SCREEN_HEIGHT // 2
            dest_surface.blit(self._band_surf, self._band_surf.get_rect(center=(cx, cy)))

            if abs(self.banner_scale - 1.0) > 0.005:
                sw = max(16, int(round(self._wasted_word.get_width() * self.banner_scale)))
                sh = max(16, int(round(self._wasted_word.get_height() * self.banner_scale)))
                word_img = pygame.transform.scale(self._wasted_word, (sw, sh))
            else:
                word_img = self._wasted_word
            dest_surface.blit(word_img, word_img.get_rect(center=(cx, cy)))

        # 6. Bottom-center Phase C prompts (well below center WASTED band, never overlapping)
        if self.phase == "prompt" and self.prompt_alpha > 2.0:
            self._prompt_surf.set_alpha(min(255, int(round(self.prompt_alpha))))
            dest_surface.blit(self._prompt_surf, self._prompt_rect)


class VictoryScreen:
    """
    Cinematic Victory Screen after defeating the Jaredian General & claiming Jared's Mask.
    Displays triumph banner, Jared's Mask badge, and vessel summary with NO manual
    credits button — auto-transitions smoothly after ~3.8s straight into the Vessel Ending!
    """

    AUTO_ADVANCE_SECONDS = 3.8
    FADE_OUT_SECONDS = 0.55

    def __init__(self, assets) -> None:
        self.assets = assets
        self.timer = 0.0
        self.fading_out = False
        self.fade_timer = 0.0
        self.vessel_id = settings.DEFAULT_CHARACTER
        self.run_seconds = 0.0

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill((12, 22, 36, 212))
        self._fade_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._fade_surf.fill((6, 8, 16))

        self._loot_title_surf = self.assets.fonts["hud"].render("LOOT OBTAINED: JARED'S MASK", True, settings.COLOR_AMBER)
        self._loot_sub_surf = self.assets.fonts["small"].render(
            "Now displayed on the Sanctuary Lobby Trophy Stand!", True, settings.COLOR_CYAN
        )
        # Pre-cached bold 15pt font for crisp single-line vessel summary inside inner box
        self._summary_font = pygame.font.SysFont("consolas", 15, bold=True)
        icon_w = self.assets.jareds_mask_frames[0].get_width()
        max_text_w = max(self._loot_title_surf.get_width(), self._loot_sub_surf.get_width())
        badge_w = max(500, icon_w + max_text_w + 56)
        panel_w = max(648, badge_w + 80)

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, panel_w, 352)
        self._panel_rect.center = (cx, cy)
        self._loot_badge_rect = pygame.Rect(0, 0, badge_w, 66)
        self._loot_badge_rect.center = (cx, self._panel_rect.top + 160)
        self._summary_rect = pygame.Rect(self._panel_rect.x + 24, self._panel_rect.top + 212, self._panel_rect.w - 48, 46)

    @property
    def summary_box_rect(self) -> pygame.Rect:
        """Inner summary box rect for layout verification."""
        return self._summary_rect

    def build_summary_lines(
        self, char_id: str | None = None, run_seconds: float | None = None
    ) -> tuple[pygame.font.Font, list[str], int]:
        """Auto-fit vessel summary text strictly inside _summary_rect with >=16px side padding."""
        cid = char_id if char_id in settings.CHARACTER_CONFIGS else self.vessel_id
        secs_val = self.run_seconds if run_seconds is None else max(0.0, float(run_seconds))
        char_cfg = settings.CHARACTER_CONFIGS[cid]
        mins = int(secs_val) // 60
        secs = int(secs_val) % 60
        time_str = f"{mins:02d}:{secs:02d}" if secs_val > 0.5 else "COMPLETED"
        single = f"VESSEL: {char_cfg['name']} ({char_cfg['title']})  |  BOSS TIME: {time_str}"
        max_w = self._summary_rect.w - 32  # >= 16px horizontal padding on both sides

        for cand_font in (self._summary_font, self.assets.fonts["small"]):
            w = cand_font.size(single)[0]
            if w <= max_w:
                return (cand_font, [single], w)

        # Safety two-line fallback if a future long title ever exceeds single-line budget
        small_font = self.assets.fonts["small"]
        line1 = f"VESSEL: {char_cfg['name']} ({char_cfg['title']})"
        line2 = f"BOSS TIME: {time_str}"
        max_line_w = max(small_font.size(line1)[0], small_font.size(line2)[0])
        return (small_font, [line1, line2], max_line_w)

    def reset(self, char_id: str = settings.DEFAULT_CHARACTER, run_seconds: float = 0.0) -> None:
        self.timer = 0.0
        self.fading_out = False
        self.fade_timer = 0.0
        self.vessel_id = char_id if char_id in settings.CHARACTER_CONFIGS else settings.DEFAULT_CHARACTER
        self.run_seconds = max(0.0, float(run_seconds))

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Allow [SPACE / ENTER / CLICK] to trigger the smooth fade to Vessel Ending early."""
        if self.fading_out:
            return None
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.assets.play_sfx("ui_select")
            self.fading_out = True
            self.fade_timer = 0.0
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.assets.play_sfx("ui_select")
            self.fading_out = True
            self.fade_timer = 0.0
        return None

    def update(self, dt: float) -> str | None:
        """Advance celebration timer; returns 'ending' once auto-transition fade finishes."""
        self.timer += dt
        if not self.fading_out and self.timer >= self.AUTO_ADVANCE_SECONDS:
            self.fading_out = True
            self.fade_timer = 0.0
        if self.fading_out:
            self.fade_timer += dt
            if self.fade_timer >= self.FADE_OUT_SECONDS:
                return "ending"
        return None

    def draw(self, surface: pygame.Surface, has_jareds_mask: bool = True) -> None:
        surface.blit(self._veil, (0, 0))
        cx = self._panel_rect.centerx
        panel = self._panel_rect

        draw_beveled_panel(
            surface,
            panel,
            fill_color=(22, 26, 42),
            border_color=settings.COLOR_AMBER,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(12, 15, 24),
            corner_accents=True,
            accent_color=settings.COLOR_AMBER,
        )

        # Header accent bar
        header_bar = pygame.Rect(panel.x + 14, panel.y + 14, panel.w - 28, 52)
        pygame.draw.rect(surface, (16, 20, 34), header_bar)
        pygame.draw.rect(surface, settings.COLOR_AMBER, (header_bar.x, header_bar.bottom - 2, header_bar.w, 2))
        title_shadow = self.assets.fonts["heading"].render("VICTORY!", True, settings.COLOR_OUTLINE)
        title_surf = self.assets.fonts["heading"].render("VICTORY!", True, settings.COLOR_AMBER)
        surface.blit(title_shadow, title_shadow.get_rect(center=(cx + 2, header_bar.centery + 2)))
        surface.blit(title_surf, title_surf.get_rect(center=header_bar.center))

        sub_surf = self.assets.fonts["body"].render(
            "The Jaredian General has fallen. All sectors secured!", True, settings.COLOR_TEXT_DIM
        )
        surface.blit(sub_surf, sub_surf.get_rect(center=(cx, panel.top + 94)))

        # Glowing "LOOT OBTAINED: JARED'S MASK" trophy callout badge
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

        # Run Summary Strip (Vessel Used + Clear Time) — auto-fitted strictly inside inner box
        char_cfg = settings.CHARACTER_CONFIGS[self.vessel_id]
        summary_rect = self._summary_rect
        pygame.draw.rect(surface, (16, 20, 34), summary_rect)
        pygame.draw.rect(surface, char_cfg["accent"], summary_rect, 1)
        sum_font, sum_lines, _ = self.build_summary_lines()
        if len(sum_lines) == 1:
            sum_txt = sum_font.render(sum_lines[0], True, char_cfg["accent"])
            surface.blit(sum_txt, sum_txt.get_rect(center=summary_rect.center))
        else:
            line_h = 18
            start_y = summary_rect.centery - (len(sum_lines) * line_h) // 2 + line_h // 2
            for idx, line in enumerate(sum_lines):
                l_surf = sum_font.render(line, True, char_cfg["accent"])
                surface.blit(l_surf, l_surf.get_rect(center=(summary_rect.centerx, start_y + idx * line_h)))

        # Subtle bottom continue hint + sleek golden auto-advance progress bar
        hint = self.assets.fonts["small"].render(
            "[SPACE / ENTER] Continue",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(hint, hint.get_rect(center=(cx, panel.bottom - 38)))

        prog_w = panel.w - 72
        prog_rect = pygame.Rect(panel.x + 36, panel.bottom - 18, prog_w, 6)
        pygame.draw.rect(surface, (14, 18, 28), prog_rect)
        ratio = min(1.0, self.timer / max(0.01, self.AUTO_ADVANCE_SECONDS))
        fill_w = int(round(prog_w * ratio))
        if fill_w > 0:
            pygame.draw.rect(surface, settings.COLOR_AMBER, (prog_rect.x, prog_rect.y, fill_w, prog_rect.h))

        if self.fading_out:
            fa = int(round(255.0 * min(1.0, self.fade_timer / self.FADE_OUT_SECONDS)))
            self._fade_surf.set_alpha(max(0, min(255, fa)))
            surface.blit(self._fade_surf, (0, 0))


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
    """Scrollable beveled arcade Credits screen reading from settings.CREDITS_SECTIONS."""

    SECTIONS = settings.CREDITS_SECTIONS

    def __init__(self, assets) -> None:
        self.assets = assets
        self.timer = 0.0
        self.scroll_y = 0.0
        self.max_scroll = 90.0

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill((10, 14, 24, 212))

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 760, 520)
        self._panel_rect.center = (cx, cy)
        self._content_rect = pygame.Rect(
            self._panel_rect.x + 22,
            self._panel_rect.y + 74,
            self._panel_rect.w - 44,
            self._panel_rect.h - 178,
        )
        self._back_rect = pygame.Rect(0, 0, 240, 42)
        self._back_rect.center = (cx, self._panel_rect.bottom - 58)
        self._back_hovered = False

    @staticmethod
    def _wrap_line(font: pygame.font.Font, text: str, max_w: int) -> list[str]:
        """Word-wrap any credit line that exceeds the inner content box width."""
        if font.size(text)[0] <= max_w:
            return [text]
        words = text.split()
        lines: list[str] = []
        curr = ""
        for w in words:
            cand = f"{curr} {w}".strip()
            if font.size(cand)[0] <= max_w:
                curr = cand
            else:
                if curr:
                    lines.append(curr)
                curr = w
        if curr:
            lines.append(curr)
        return lines or [""]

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
        max_line_w = self._content_rect.w - 36  # >= 18px horizontal padding on both sides
        body_font = self.assets.fonts["body"]
        for heading, color, lines in self.SECTIONS:
            h_surf = self.assets.fonts["hud"].render(heading, True, color)
            surface.blit(h_surf, h_surf.get_rect(center=(cx, y + 8)))
            pygame.draw.line(surface, color, (cx - 190, y + 22), (cx + 190, y + 22), 1)
            y += 32
            for line in lines:
                for wrapped in self._wrap_line(body_font, line, max_line_w):
                    l_surf = body_font.render(wrapped, True, settings.COLOR_WHITE)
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
        surface.blit(hint, hint.get_rect(center=(cx, panel.bottom - 14)))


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


# ---------------------------------------------------------------------------
# Developer / Cheats Popup Modal (Unlock All, Restore Locks, Boss Warp, God Mode)
# ---------------------------------------------------------------------------
class CheatsPopup:
    """Centered modal popup over dimmed backdrop for level unlock & boss testing."""

    ROW_UNLOCK_ALL = 0
    ROW_LOCK_RESET = 1
    ROW_WARP_BOSS = 2
    ROW_GOD_MODE = 3
    ROW_CLOSE = 4
    TOTAL_ROWS = 5

    def __init__(self, assets) -> None:
        self.assets = assets
        self.is_open = False
        self.selected_index = 0
        self.timer = 0.0
        self.feedback_text = ""
        self.feedback_color = settings.COLOR_LIME
        self.feedback_timer = 0.0

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._veil.fill((8, 10, 20, 205))

        cx = settings.SCREEN_WIDTH // 2
        cy = settings.SCREEN_HEIGHT // 2
        self._panel_rect = pygame.Rect(0, 0, 560, 476)
        self._panel_rect.center = (cx, cy)

        self._button_rects: list[pygame.Rect] = []
        btn_w, btn_h = 392, 44
        start_y = self._panel_rect.top + 148
        for idx in range(self.TOTAL_ROWS):
            r = pygame.Rect(0, 0, btn_w, btn_h)
            r.center = (cx, start_y + idx * 56)
            self._button_rects.append(r)

    def open(self) -> None:
        self.is_open = True
        self.selected_index = 0
        self.timer = 0.0
        self.feedback_text = ""
        self.feedback_timer = 0.0

    def close(self) -> None:
        self.is_open = False

    def set_feedback(self, text: str, color: tuple[int, int, int] = settings.COLOR_LIME, duration: float = 2.6) -> None:
        self.feedback_text = text
        self.feedback_color = color
        self.feedback_timer = duration

    def update(self, dt: float) -> None:
        if not self.is_open:
            return
        self.timer += dt
        if self.feedback_timer > 0.0:
            self.feedback_timer = max(0.0, self.feedback_timer - dt)
            if self.feedback_timer == 0.0:
                self.feedback_text = ""

    def _activate_row(self, idx: int) -> str:
        actions = [
            "unlock_all",
            "restore_locks",
            "warp_boss",
            "toggle_god_mode",
            "close",
        ]
        return actions[idx]

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Return 'unlock_all', 'restore_locks', 'warp_boss', 'toggle_god_mode', 'close', or None."""
        if not self.is_open:
            return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.assets.play_sfx("ui_select")
                self.close()
                return "close"
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % self.TOTAL_ROWS
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % self.TOTAL_ROWS
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.assets.play_sfx("ui_select")
                act = self._activate_row(self.selected_index)
                if act == "close":
                    self.close()
                return act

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
                    act = self._activate_row(idx)
                    if act == "close":
                        self.close()
                    return act
        return None

    def draw(self, surface: pygame.Surface, progression) -> None:
        if not self.is_open:
            return
        surface.blit(self._veil, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        panel = self._panel_rect

        draw_beveled_panel(
            surface,
            panel,
            fill_color=(20, 24, 40),
            border_color=settings.COLOR_AMBER,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(10, 12, 22),
            corner_accents=True,
            accent_color=settings.COLOR_CYAN,
        )

        # Header
        hdr = pygame.Rect(panel.x + 14, panel.y + 14, panel.w - 28, 50)
        pygame.draw.rect(surface, (14, 18, 32), hdr)
        pygame.draw.rect(surface, settings.COLOR_AMBER, (hdr.x, hdr.bottom - 2, hdr.w, 2))
        t_surf = self.assets.fonts["heading"].render("DEVELOPER / CHEATS MENU", True, settings.COLOR_AMBER)
        surface.blit(t_surf, t_surf.get_rect(center=hdr.center))

        sub = self.assets.fonts["small"].render("For testing & boss showcase", True, settings.COLOR_TEXT_DIM)
        surface.blit(sub, sub.get_rect(center=(cx, panel.y + 82)))

        # Status badge (live feedback or current unlock/god-mode status)
        if self.feedback_text:
            badge_txt = self.feedback_text
            badge_col = self.feedback_color
            badge_bg = (18, 38, 28) if badge_col == settings.COLOR_LIME else (42, 28, 18)
        else:
            unlocked_cnt = sum(1 for u in progression.unlocked if u)
            boss_tag = "BOSS READY" if progression.boss_unlocked else "BOSS LOCKED"
            badge_txt = f"STATUS: {unlocked_cnt}/5 SECTORS  |  {boss_tag}"
            badge_col = settings.COLOR_CYAN
            badge_bg = (16, 24, 38)

        b_surf = self.assets.fonts["small"].render(badge_txt, True, badge_col)
        b_rect = pygame.Rect(panel.x + 40, panel.y + 96, panel.w - 80, 24)
        pygame.draw.rect(surface, badge_bg, b_rect)
        pygame.draw.rect(surface, badge_col, b_rect, 1)
        surface.blit(b_surf, b_surf.get_rect(center=b_rect.center))

        god_label = f"INVINCIBILITY: {'ON' if progression.god_mode else 'OFF'}"
        rows = [
            ("UNLOCK ALL LEVELS", settings.COLOR_LIME),
            ("LOCK LEVELS / RESET UNLOCKS", settings.COLOR_AMBER),
            ("WARP TO BOSS FIGHT", settings.COLOR_CRIMSON),
            (god_label, settings.COLOR_VIOLET if progression.god_mode else settings.COLOR_CYAN),
            ("CLOSE [ESC]", settings.COLOR_CYAN),
        ]
        for idx, (label, acc) in enumerate(rows):
            draw_arcade_button(
                surface,
                self._button_rects[idx],
                label,
                self.assets.fonts["hud"],
                selected=(idx == self.selected_index),
                timer=self.timer,
                accent_color=acc,
                nudge=4,
            )

        hint = self.assets.fonts["small"].render(
            "Up/Down + Enter or Click  |  Esc: Close Popup",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(hint, hint.get_rect(center=(cx, panel.bottom - 16)))


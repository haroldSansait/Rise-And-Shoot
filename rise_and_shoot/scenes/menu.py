"""
MainMenu and LevelSelect scenes for Rise and Shoot.

Beveled 16-bit arcade pixel-art UI with primary keyboard navigation
(Arrow Keys / WASD + Enter + Esc) and additive mouse hover/left-click support.
Strictly enforces the canonical Level Lock Rule from Data and Progression System.md.
"""

import math
import pygame

from core import settings
from ui.widgets import draw_arcade_button, draw_beveled_panel, draw_corner_brackets


# ---------------------------------------------------------------------------
# Menu Backdrop & Pedestal Helpers
# ---------------------------------------------------------------------------
def _build_menu_backdrop(assets) -> pygame.Surface:
    """Pre-bake tiled dungeon backdrop + subtle vignette + scanline grid depth ONCE."""
    w, h = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
    surf = pygame.Surface((w, h)).convert()
    floor_tiles = assets.tiles["floors"]
    ts = settings.TILE_SIZE

    for row in range((h // ts) + 1):
        for col in range((w // ts) + 1):
            variant = (row * 7 + col * 13) % len(floor_tiles)
            surf.blit(floor_tiles[variant], (col * ts, row * ts))

    veil = pygame.Surface((w, h), pygame.SRCALPHA)
    veil.fill((12, 16, 28, 178))

    for y in range(0, h, 4):
        pygame.draw.line(veil, (8, 10, 18, 42), (0, y), (w, y), 1)

    for thickness, alpha in ((56, 36), (34, 52), (16, 76)):
        pygame.draw.rect(veil, (8, 10, 18, alpha), (0, 0, w, thickness))
        pygame.draw.rect(veil, (8, 10, 18, alpha), (0, h - thickness, w, thickness))
        pygame.draw.rect(veil, (8, 10, 18, alpha), (0, 0, thickness, h))
        pygame.draw.rect(veil, (8, 10, 18, alpha), (w - thickness, 0, thickness, h))

    surf.blit(veil, (0, 0))
    return surf


def _draw_pedestal(
    surface: pygame.Surface,
    center: tuple[int, int],
    radius_x: int,
    radius_y: int,
    glow_color: tuple[int, int, int],
    pulse: float,
) -> None:
    """Draw a glowing circular 16-bit showcase floor pedestal."""
    cx, cy = center
    base_rect = pygame.Rect(cx - radius_x - 6, cy - radius_y + 4, (radius_x + 6) * 2, radius_y * 2)
    pygame.draw.ellipse(surface, settings.COLOR_OUTLINE, base_rect)
    top_rect = pygame.Rect(cx - radius_x, cy - radius_y, radius_x * 2, radius_y * 2)
    pygame.draw.ellipse(surface, (34, 42, 62), top_rect)
    pygame.draw.ellipse(surface, glow_color, top_rect, 2)

    shrink = int(round(4 + pulse * 3))
    inner = top_rect.inflate(-shrink * 2, -max(2, shrink))
    if inner.w > 8 and inner.h > 4:
        pygame.draw.ellipse(surface, glow_color, inner, 1)


# ---------------------------------------------------------------------------
# Main Menu Scene
# ---------------------------------------------------------------------------
class MainMenu:
    """Beveled arcade title screen with Start, Level Select, and Quit options."""

    OPTIONS = [
        ("Start", "start"),
        ("Level Select", "level_select"),
        ("Controls", "controls"),
        ("Settings", "settings"),
        ("Credits", "credits"),
        ("Quit", "quit"),
    ]

    def __init__(self, assets) -> None:
        self.assets = assets
        self.selected_index = 0
        self.timer = 0.0
        self._backdrop = _build_menu_backdrop(assets)
        self.showcase_char = settings.DEFAULT_CHARACTER

        # Balanced showcase animators: 4x Playable Hero (96x96) vs 2x Jaredian General (96x96)
        self.hero_anim = assets.create_showcase_animator(self.showcase_char)
        self.hero_anim.set_state("idle")
        self.boss_anim = assets.create_animator("general_p1")
        self.boss_anim.set_state("idle")
        self.boss_anim.set_facing(-1)

        cx = settings.SCREEN_WIDTH // 2
        self._button_rects: list[pygame.Rect] = []
        btn_w, btn_h = 288, 42
        start_y = 224
        gap = 55
        for idx in range(len(self.OPTIONS)):
            r = pygame.Rect(0, 0, btn_w, btn_h)
            r.center = (cx, start_y + idx * gap)
            self._button_rects.append(r)

        # Sleek bottom-right CHEATS pill button (keeps Up/Down navigation on the 6 core options intact)
        self._cheats_rect = pygame.Rect(settings.SCREEN_WIDTH - 168, settings.SCREEN_HEIGHT - 94, 138, 36)
        self._cheats_hovered = False

    def set_character(self, char_id: str) -> None:
        if char_id in settings.CHARACTER_CONFIGS and char_id != self.showcase_char:
            self.showcase_char = char_id
            self.hero_anim = self.assets.create_showcase_animator(char_id)
            self.hero_anim.set_state("idle")

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % len(self.OPTIONS)
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % len(self.OPTIONS)
                self.assets.play_sfx("ui_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.assets.play_sfx("ui_select")
                return self.OPTIONS[self.selected_index][1]
            elif event.key == pygame.K_c:
                self.assets.play_sfx("ui_select")
                return "cheats"
            elif event.key == pygame.K_ESCAPE:
                return "quit"

        elif event.type == pygame.MOUSEMOTION:
            self._cheats_hovered = self._cheats_rect.inflate(8, 4).collidepoint(event.pos)
            for idx, rect in enumerate(self._button_rects):
                if rect.inflate(16, 6).collidepoint(event.pos):
                    if self.selected_index != idx:
                        self.selected_index = idx
                        self.assets.play_sfx("ui_move")
                    break

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._cheats_rect.inflate(8, 4).collidepoint(event.pos):
                self.assets.play_sfx("ui_select")
                return "cheats"
            for idx, rect in enumerate(self._button_rects):
                if rect.inflate(16, 6).collidepoint(event.pos):
                    self.selected_index = idx
                    self.assets.play_sfx("ui_select")
                    return self.OPTIONS[idx][1]
        return None

    def update(self, dt: float) -> None:
        self.timer += dt
        self.hero_anim.update(dt)
        self.boss_anim.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._backdrop, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        pulse = (math.sin(self.timer * 4.0) + 1.0) * 0.5

        # 1. Sharp Arcade Emblem Title Banner
        banner_rect = pygame.Rect(0, 0, 620, 126)
        banner_rect.center = (cx, 122)
        draw_beveled_panel(
            surface,
            banner_rect,
            fill_color=(20, 26, 44),
            border_color=settings.COLOR_CYAN,
            highlight_color=(82, 132, 184),
            shadow_color=(12, 15, 26),
            corner_accents=True,
            accent_color=settings.COLOR_AMBER,
        )
        pygame.draw.rect(surface, settings.COLOR_CRIMSON, (banner_rect.x + 24, banner_rect.y + 10, banner_rect.w - 48, 3))
        pygame.draw.rect(surface, settings.COLOR_CYAN, (banner_rect.x + 24, banner_rect.bottom - 38, banner_rect.w - 48, 2))

        title_font = self.assets.fonts["title"]
        title_dark = title_font.render("RISE AND SHOOT", True, settings.COLOR_OUTLINE)
        title_crim = title_font.render("RISE AND SHOOT", True, settings.COLOR_CRIMSON)
        title_main = title_font.render("RISE AND SHOOT", True, settings.COLOR_CYAN)
        surface.blit(title_dark, title_dark.get_rect(center=(cx + 5, banner_rect.y + 52)))
        surface.blit(title_crim, title_crim.get_rect(center=(cx + 3, banner_rect.y + 50)))
        surface.blit(title_main, title_main.get_rect(center=(cx, banner_rect.y + 47)))

        sub_bar = pygame.Rect(banner_rect.x + 44, banner_rect.bottom - 32, banner_rect.w - 88, 22)
        pygame.draw.rect(surface, (14, 18, 30), sub_bar)
        subtitle = self.assets.fonts["small"].render(
            "2D TOP-DOWN DUNGEON SHOOTER  //  HAROLD · MJ · BAI · DALE VS JAREDIANS",
            True,
            settings.COLOR_AMBER,
        )
        surface.blit(subtitle, subtitle.get_rect(center=sub_bar.center))

        # 2. Active Vessel (Left) & Jaredian General (Right) on glowing pedestals
        hero_pos = (166, 422)
        boss_pos = (794, 422)
        char_cfg = settings.CHARACTER_CONFIGS[self.showcase_char]

        _draw_pedestal(surface, (hero_pos[0], hero_pos[1] - 4), 60, 18, char_cfg["accent"], pulse)
        _draw_pedestal(surface, (boss_pos[0], boss_pos[1] - 4), 66, 20, settings.COLOR_CRIMSON, 1.0 - pulse)

        hero_img = self.hero_anim.get_image()
        boss_img = self.boss_anim.get_image()
        surface.blit(self.assets.shadows["medium"], self.assets.shadows["medium"].get_rect(center=(hero_pos[0], hero_pos[1] - 2)))
        surface.blit(hero_img, hero_img.get_rect(midbottom=(hero_pos[0], hero_pos[1] + 2)))
        surface.blit(self.assets.shadows["large"], self.assets.shadows["large"].get_rect(center=(boss_pos[0], boss_pos[1] - 2)))
        surface.blit(boss_img, boss_img.get_rect(midbottom=(boss_pos[0], boss_pos[1] + 2)))

        h_lbl = self.assets.fonts["small"].render(f"VESSEL: {char_cfg['name']}", True, char_cfg["accent"])
        b_lbl = self.assets.fonts["small"].render("JAREDIAN GENERAL", True, settings.COLOR_CRIMSON)
        surface.blit(h_lbl, h_lbl.get_rect(center=(hero_pos[0], hero_pos[1] + 28)))
        surface.blit(b_lbl, b_lbl.get_rect(center=(boss_pos[0], boss_pos[1] + 28)))

        # 3. Chunky Beveled Arcade Buttons (Start / Level Select / Quit)
        for idx, (label, _) in enumerate(self.OPTIONS):
            draw_arcade_button(
                surface,
                self._button_rects[idx],
                label,
                self.assets.fonts["menu"],
                selected=(idx == self.selected_index),
                timer=self.timer,
                accent_color=settings.COLOR_CYAN,
            )

        # 3b. Accessible CHEATS button (bottom-right pill above control bar)
        draw_beveled_panel(
            surface,
            self._cheats_rect,
            fill_color=(48, 34, 24) if self._cheats_hovered else (30, 26, 40),
            border_color=settings.COLOR_AMBER if self._cheats_hovered else (186, 134, 52),
            highlight_color=(214, 162, 82) if self._cheats_hovered else settings.COLOR_BEVEL_LIGHT,
            shadow_color=(14, 12, 20),
            corner_accents=self._cheats_hovered,
            accent_color=settings.COLOR_AMBER,
        )
        c_lbl = self.assets.fonts["small"].render(
            "[C] CHEATS", True, settings.COLOR_AMBER if self._cheats_hovered else settings.COLOR_WHITE
        )
        surface.blit(c_lbl, c_lbl.get_rect(center=self._cheats_rect.center))

        # 4. Clean Beveled Bottom Control Bar
        bar_rect = pygame.Rect(30, settings.SCREEN_HEIGHT - 46, settings.SCREEN_WIDTH - 60, 32)
        draw_beveled_panel(
            surface,
            bar_rect,
            fill_color=(18, 22, 36),
            border_color=settings.COLOR_WALL_TOP,
            highlight_color=(68, 80, 112),
            shadow_color=(10, 12, 20),
        )
        mute_tag = "SFX: MUTED [M]" if self.assets.muted else "SFX: ON [M]"
        footer = self.assets.fonts["small"].render(
            f"Arrows/WASD: Navigate  |  Enter/Click: Select  |  [F11] Fullscreen  |  {mute_tag}",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(footer, footer.get_rect(center=bar_rect.center))


# ---------------------------------------------------------------------------
# Level Select Scene (Enforces Canonical Level Lock Rule)
# ---------------------------------------------------------------------------
class LevelSelect:
    """Beveled tactical Level Select enforcing the canonical Lock Rule + Lobby Vessel swap."""

    TOTAL_SLOTS = 6  # 0..4 = Levels 1..5, 5 = Final Boss

    def __init__(self, assets) -> None:
        self.assets = assets
        self.selected_index = 0
        self.timer = 0.0
        self.toast_message = ""
        self.toast_timer = 0.0
        self.shake_slot = -1
        self.shake_timer = 0.0
        self._backdrop = _build_menu_backdrop(assets)

        cx = settings.SCREEN_WIDTH // 2
        card_w, card_h = 264, 126
        gap_x, gap_y = 26, 24

        row0_x = cx - (card_w * 3 + gap_x * 2) // 2
        row1_x = cx - (card_w * 2 + gap_x) // 2

        self._card_rects: list[pygame.Rect] = []
        for idx in range(5):
            if idx < 3:
                x = row0_x + idx * (card_w + gap_x)
                y = 114
            else:
                x = row1_x + (idx - 3) * (card_w + gap_x)
                y = 114 + card_h + gap_y
            self._card_rects.append(pygame.Rect(x, y, card_w, card_h))

        boss_rect = pygame.Rect(0, 0, 560, 108)
        boss_rect.midtop = (cx, 114 + (card_h + gap_y) * 2 + 12)
        self._card_rects.append(boss_rect)

        self._back_rect = pygame.Rect(28, 24, 130, 36)
        self._back_hovered = False
        self._cheats_rect = pygame.Rect(28, 68, 130, 32)
        self._cheats_hovered = False
        self._lobby_rect = pygame.Rect(settings.SCREEN_WIDTH - 216, 24, 188, 36)
        self._lobby_hovered = False

    def reset_feedback(self) -> None:
        self.toast_message = ""
        self.toast_timer = 0.0
        self.shake_slot = -1
        self.shake_timer = 0.0
        self._back_hovered = False
        self._cheats_hovered = False
        self._lobby_hovered = False

    def _activate_slot(self, slot: int, progression) -> tuple[str, int | None] | None:
        if slot < 5:
            level_num = slot + 1
            if progression.can_select(level_num):
                self.assets.play_sfx("ui_select")
                return ("play_level", level_num)
            self._trigger_locked_feedback(slot, f"LOCKED — Clear Level {level_num - 1} first!")
            return None

        if progression.boss_unlocked:
            self.assets.play_sfx("ui_select")
            return ("play_boss", None)
        self._trigger_locked_feedback(5, "LOCKED — Clear Level 5 first to unlock the Jaredian General!")
        return None

    def handle_event(self, event: pygame.event.Event, progression) -> tuple[str, int | None] | None:
        """Return ('play_level', n), ('play_boss', None), ('lobby', None), ('back', None), or None."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.assets.play_sfx("ui_select")
                return ("back", None)
            if event.key == pygame.K_l:
                self.assets.play_sfx("ui_select")
                return ("lobby", None)
            if event.key == pygame.K_c:
                self.assets.play_sfx("ui_select")
                return ("cheats", None)

            prev = self.selected_index
            if event.key in (pygame.K_RIGHT, pygame.K_d):
                self.selected_index = (self.selected_index + 1) % self.TOTAL_SLOTS
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.selected_index = (self.selected_index - 1) % self.TOTAL_SLOTS
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                if self.selected_index in (0, 1):
                    self.selected_index += 3
                elif self.selected_index == 2:
                    self.selected_index = 4
                elif self.selected_index in (3, 4):
                    self.selected_index = 5
                else:
                    self.selected_index = 0
            elif event.key in (pygame.K_UP, pygame.K_w):
                if self.selected_index == 5:
                    self.selected_index = 3
                elif self.selected_index in (3, 4):
                    self.selected_index -= 3
                else:
                    self.selected_index = 5
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self._activate_slot(self.selected_index, progression)

            if self.selected_index != prev:
                self.assets.play_sfx("ui_move")

        elif event.type == pygame.MOUSEMOTION:
            self._back_hovered = self._back_rect.collidepoint(event.pos)
            self._cheats_hovered = self._cheats_rect.collidepoint(event.pos)
            self._lobby_hovered = self._lobby_rect.collidepoint(event.pos)
            for idx, rect in enumerate(self._card_rects):
                if rect.collidepoint(event.pos):
                    if self.selected_index != idx:
                        self.selected_index = idx
                        self.assets.play_sfx("ui_move")
                    break

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._back_rect.collidepoint(event.pos):
                self.assets.play_sfx("ui_select")
                return ("back", None)
            if self._cheats_rect.collidepoint(event.pos):
                self.assets.play_sfx("ui_select")
                return ("cheats", None)
            if self._lobby_rect.collidepoint(event.pos):
                self.assets.play_sfx("ui_select")
                return ("lobby", None)
            for idx, rect in enumerate(self._card_rects):
                if rect.collidepoint(event.pos):
                    self.selected_index = idx
                    return self._activate_slot(idx, progression)
        return None

    def _trigger_locked_feedback(self, slot: int, message: str) -> None:
        self.toast_message = message
        self.toast_timer = 2.0
        self.shake_slot = slot
        self.shake_timer = 0.28
        self.assets.play_sfx("ui_locked")

    def update(self, dt: float) -> None:
        self.timer += dt
        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
            if self.toast_timer == 0.0:
                self.toast_message = ""
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0.0:
                self.shake_slot = -1

    def draw(self, surface: pygame.Surface, progression, selected_char: str = settings.DEFAULT_CHARACTER) -> None:
        surface.blit(self._backdrop, (0, 0))
        cx = settings.SCREEN_WIDTH // 2
        char_cfg = settings.CHARACTER_CONFIGS.get(selected_char, settings.CHARACTER_CONFIGS[settings.DEFAULT_CHARACTER])

        # Clickable beveled Back button (top-left)
        draw_beveled_panel(
            surface,
            self._back_rect,
            fill_color=(36, 46, 72) if self._back_hovered else settings.COLOR_CARD_UNLOCKED,
            border_color=settings.COLOR_CYAN if self._back_hovered else settings.COLOR_WALL_TOP,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(18, 22, 36),
        )
        back_lbl = self.assets.fonts["small"].render("< [ESC] BACK", True, settings.COLOR_WHITE if self._back_hovered else settings.COLOR_TEXT_DIM)
        surface.blit(back_lbl, back_lbl.get_rect(center=self._back_rect.center))

        # Clickable beveled CHEATS button below Back (top-left)
        draw_beveled_panel(
            surface,
            self._cheats_rect,
            fill_color=(48, 34, 24) if self._cheats_hovered else (30, 26, 40),
            border_color=settings.COLOR_AMBER if self._cheats_hovered else (176, 128, 52),
            highlight_color=(214, 162, 82) if self._cheats_hovered else settings.COLOR_BEVEL_LIGHT,
            shadow_color=(14, 12, 20),
        )
        ch_lbl = self.assets.fonts["small"].render(
            "[C] CHEATS", True, settings.COLOR_AMBER if self._cheats_hovered else settings.COLOR_WHITE
        )
        surface.blit(ch_lbl, ch_lbl.get_rect(center=self._cheats_rect.center))

        # Clickable beveled Lobby / Change Vessel button (top-right)
        draw_beveled_panel(
            surface,
            self._lobby_rect,
            fill_color=(36, 48, 76) if self._lobby_hovered else settings.COLOR_CARD_UNLOCKED,
            border_color=char_cfg["accent"] if self._lobby_hovered else settings.COLOR_WALL_TOP,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(18, 22, 36),
        )
        lob_lbl = self.assets.fonts["small"].render("[L] CHANGE VESSEL", True, char_cfg["accent"] if self._lobby_hovered else settings.COLOR_WHITE)
        surface.blit(lob_lbl, lob_lbl.get_rect(center=self._lobby_rect.center))

        # Top header banner showing active vessel
        header_rect = pygame.Rect(0, 0, 440, 68)
        header_rect.center = (cx, 54)
        draw_beveled_panel(
            surface,
            header_rect,
            fill_color=(20, 26, 42),
            border_color=settings.COLOR_CYAN,
            highlight_color=(82, 128, 178),
            shadow_color=(12, 15, 26),
            corner_accents=True,
            accent_color=char_cfg["accent"],
        )
        heading = self.assets.fonts["heading"].render("TACTICAL SECTOR SELECT", True, settings.COLOR_CYAN)
        surface.blit(heading, heading.get_rect(center=(cx, header_rect.y + 24)))
        sub = self.assets.fonts["small"].render(
            f"DEPLOYING AS: {char_cfg['name']}  ({char_cfg['weapons_label']})",
            True,
            char_cfg["accent"],
        )
        surface.blit(sub, sub.get_rect(center=(cx, header_rect.y + 50)))

        # Draw Level 1-5 tactical sector cards
        for idx in range(5):
            level_num = idx + 1
            cfg = settings.LEVEL_CONFIGS[level_num]
            unlocked = progression.can_select(level_num)
            cleared = progression.is_cleared(level_num)
            focused = (self.selected_index == idx)

            rect = self._card_rects[idx].copy()
            if self.shake_slot == idx and self.shake_timer > 0.0:
                rect.x += int(math.sin(self.shake_timer * 55.0) * 7)

            self._draw_sector_card(surface, rect, level_num, cfg, unlocked, cleared, focused)

        # Draw Final Boss Command Card
        boss_card = self._card_rects[5].copy()
        if self.shake_slot == 5 and self.shake_timer > 0.0:
            boss_card.x += int(math.sin(self.shake_timer * 55.0) * 7)
        self._draw_boss_card(surface, boss_card, progression.boss_unlocked, self.selected_index == 5)

        # Locked toast message banner (if triggered)
        if self.toast_message:
            toast_surf = self.assets.fonts["hud"].render(self.toast_message, True, settings.COLOR_AMBER)
            toast_bg = toast_surf.get_rect(center=(cx, settings.SCREEN_HEIGHT - 76)).inflate(34, 16)
            draw_beveled_panel(
                surface,
                toast_bg,
                fill_color=(36, 22, 32),
                border_color=settings.COLOR_AMBER,
                highlight_color=(168, 118, 52),
                shadow_color=(18, 10, 16),
            )
            surface.blit(toast_surf, toast_surf.get_rect(center=toast_bg.center))

        # Bottom beveled control bar
        bar_rect = pygame.Rect(40, settings.SCREEN_HEIGHT - 42, settings.SCREEN_WIDTH - 80, 30)
        draw_beveled_panel(
            surface,
            bar_rect,
            fill_color=(18, 22, 36),
            border_color=settings.COLOR_WALL_TOP,
            highlight_color=(68, 80, 112),
            shadow_color=(10, 12, 20),
        )
        footer = self.assets.fonts["small"].render(
            "Arrows/WASD: Select  |  Enter/Click: Deploy  |  [L] Sanctuary Lobby  |  Esc: Main Menu",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(footer, footer.get_rect(center=bar_rect.center))

    def _draw_sector_card(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        level_num: int,
        cfg: dict,
        unlocked: bool,
        cleared: bool,
        focused: bool,
    ) -> None:
        pulse = int(round((math.sin(self.timer * 7.5) + 1.0) * 1.5))

        if unlocked:
            fill = (36, 48, 76) if focused else settings.COLOR_CARD_UNLOCKED
            border = settings.COLOR_CYAN if focused else (settings.COLOR_AMBER if cleared else settings.COLOR_WALL_TOP)
            hi = (114, 168, 218) if focused else settings.COLOR_BEVEL_LIGHT
            sh = (18, 24, 42)
            strip_fill = (24, 34, 58)
            title_col = settings.COLOR_WHITE
            sector_col = settings.COLOR_AMBER if cleared else settings.COLOR_CYAN
        else:
            fill = settings.COLOR_CARD_LOCKED
            border = settings.COLOR_AMBER if focused else (76, 80, 92)
            hi = (88, 92, 106)
            sh = (34, 36, 44)
            strip_fill = (44, 47, 56)
            title_col = settings.COLOR_TEXT_LOCKED
            sector_col = settings.COLOR_TEXT_LOCKED

        draw_beveled_panel(
            surface,
            rect,
            fill_color=fill,
            border_color=border,
            highlight_color=hi,
            shadow_color=sh,
            corner_accents=(unlocked and focused),
            accent_color=settings.COLOR_CYAN,
        )

        strip = pygame.Rect(rect.x + 4, rect.y + 4, rect.w - 8, 30)
        pygame.draw.rect(surface, strip_fill, strip)
        pygame.draw.line(surface, settings.COLOR_OUTLINE, (strip.left, strip.bottom), (strip.right, strip.bottom), 2)

        sec_txt = self.assets.fonts["small"].render(f"SECTOR 0{level_num}", True, sector_col)
        surface.blit(sec_txt, (strip.x + 10, strip.y + 8))

        name_txt = self.assets.fonts["menu"].render(cfg["name"], True, title_col)
        surface.blit(name_txt, (rect.x + 14, rect.y + 44))

        tag_label = cfg.get("mechanic_tag", f"LV {level_num}")
        pill_surf = self.assets.fonts["small"].render(tag_label, True, settings.COLOR_CYAN if unlocked else settings.COLOR_TEXT_LOCKED)
        pill_rect = pygame.Rect(rect.x + 14, rect.bottom - 34, pill_surf.get_width() + 16, 22)
        pygame.draw.rect(surface, (20, 26, 42) if unlocked else (46, 49, 58), pill_rect)
        pygame.draw.rect(surface, settings.COLOR_HERO if unlocked else (82, 86, 98), pill_rect, 1)
        surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

        if not unlocked:
            surface.blit(self.assets.tiles["lock_icon"], (rect.right - 34, rect.y + 7))
            st = self.assets.fonts["small"].render("LOCKED", True, settings.COLOR_TEXT_LOCKED)
            surface.blit(st, st.get_rect(midright=(rect.right - 14, rect.bottom - 23)))
        elif cleared:
            surface.blit(self.assets.tiles["clear_badge"], (rect.right - 34, rect.y + 7))
            st = self.assets.fonts["small"].render("CLEAR", True, settings.COLOR_AMBER)
            surface.blit(st, st.get_rect(midright=(rect.right - 14, rect.bottom - 23)))
        else:
            st = self.assets.fonts["small"].render("READY", True, settings.COLOR_LIME)
            surface.blit(st, st.get_rect(midright=(rect.right - 14, rect.bottom - 23)))

        if focused:
            bracket_col = settings.COLOR_CYAN if unlocked else settings.COLOR_AMBER
            draw_corner_brackets(surface, rect, bracket_col, length=10, thickness=2, pad=4 + pulse)

    def _draw_boss_card(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        boss_unlocked: bool,
        focused: bool,
    ) -> None:
        pulse = int(round((math.sin(self.timer * 7.5) + 1.0) * 1.5))

        if boss_unlocked:
            glow_pulse = (math.sin(self.timer * 5.0) + 1.0) * 0.5
            fill = (66, 22, 38) if focused else (48, 18, 32)
            border = settings.COLOR_AMBER if (focused or glow_pulse > 0.5) else settings.COLOR_CRIMSON
            hi = (224, 96, 124)
            sh = (24, 8, 16)
            title_col = settings.COLOR_WHITE
            sub_col = settings.COLOR_AMBER
        else:
            fill = settings.COLOR_CARD_LOCKED
            border = settings.COLOR_AMBER if focused else (76, 80, 92)
            hi = (88, 92, 106)
            sh = (34, 36, 44)
            title_col = settings.COLOR_TEXT_LOCKED
            sub_col = settings.COLOR_TEXT_LOCKED

        draw_beveled_panel(
            surface,
            rect,
            fill_color=fill,
            border_color=border,
            highlight_color=hi,
            shadow_color=sh,
            corner_accents=True,
            accent_color=settings.COLOR_AMBER if boss_unlocked else (92, 96, 110),
        )

        stripe_col = settings.COLOR_CRIMSON if boss_unlocked else (70, 74, 86)
        pygame.draw.rect(surface, stripe_col, (rect.x + 14, rect.y + 10, rect.w - 28, 3))

        tag = self.assets.fonts["small"].render("COMMAND CHAMBER  //  FINAL ENCOUNTER", True, sub_col)
        surface.blit(tag, tag.get_rect(center=(rect.centerx, rect.y + 26)))

        title = self.assets.fonts["menu"].render("FINAL BOSS: JAREDIAN GENERAL", True, title_col)
        surface.blit(title, title.get_rect(center=(rect.centerx, rect.y + 56)))

        status_text = (
            "CHAMBER UNLOCKED — PRESS ENTER OR CLICK TO ENGAGE"
            if boss_unlocked
            else "LOCKED — CLEAR SECTOR 05 (COMMAND GATE) TO UNLOCK"
        )
        sub = self.assets.fonts["small"].render(status_text, True, settings.COLOR_CYAN if boss_unlocked else sub_col)
        surface.blit(sub, sub.get_rect(center=(rect.centerx, rect.bottom - 20)))

        if not boss_unlocked:
            surface.blit(self.assets.tiles["lock_icon"], (rect.right - 40, rect.y + 20))

        if focused:
            draw_corner_brackets(surface, rect, settings.COLOR_AMBER, length=12, thickness=2, pad=4 + pulse)


"""
Soul Knight-style Interactive Sanctuary Lobby with Ghost Possession for Rise and Shoot.

Players enter the Lobby as an ethereal Ghost, inspect the three dormant vessels
(Harold, MJ, Bai) standing on their rune pedestals with unlit eyes, possess a
body (triggering the Ghost dive + eye-ignition sequence), optionally eject back
to Ghost (`G`) or swap vessels, and walk through the ornate Sector Portal into
Level Select with their chosen character locked in.
"""

import math
import pygame

from core import settings
from core.effects import (
    MotionTrail,
    compute_wall_drop_shadows,
    draw_contact_shadow,
    draw_wall_drop_shadows,
)
from ui.widgets import draw_beveled_panel, draw_corner_brackets, draw_hud_plate


# ---------------------------------------------------------------------------
# Dormant Sanctuary Vessel Pedestal Actor
# ---------------------------------------------------------------------------
class LobbyVessel:
    """Stationary character body standing on a sanctuary pedestal awaiting possession."""

    def __init__(self, char_id: str, assets) -> None:
        self.char_id = char_id
        self.cfg = settings.CHARACTER_CONFIGS[char_id]
        self.assets = assets

        col, row = self.cfg["lobby_tile"]
        ts = settings.TILE_SIZE
        self.home_x = float(col * ts + ts // 2)
        self.home_y = float(settings.HUD_HEIGHT + row * ts + ts // 2)
        self.rect = pygame.Rect(0, 0, 32, 34)
        self.rect.center = (int(self.home_x), int(self.home_y))

        self.state = "dormant"  # "dormant", "igniting", "possessed"
        self.animator = assets.create_animator(char_id, default_state="dormant")
        # Left wing (Harold, MJ) faces right toward center; right wing (Bai, Dale) faces left
        self.animator.set_facing(1 if col < 10 else -1)

    def reset_dormant(self) -> None:
        self.state = "dormant"
        self.animator.set_state("dormant", force_reset=True)

    def start_ignite(self) -> None:
        self.state = "igniting"
        self.animator.set_state("eyes_ignite", force_reset=True)

    def update(self, dt: float) -> None:
        if self.state != "possessed":
            self.animator.update(dt)

    def draw(self, surface: pygame.Surface, pulse: float, highlighted: bool) -> None:
        if self.state == "possessed":
            return

        # Subtle pulsing aura ring when hovered/nearby
        if highlighted:
            ring_r = pygame.Rect(0, 0, 52 + int(pulse * 6), 20 + int(pulse * 3))
            ring_r.center = (self.rect.centerx, self.rect.bottom + 2)
            pygame.draw.ellipse(surface, self.cfg["accent"], ring_r, 2)

        shadow = self.assets.shadows["small"]
        draw_contact_shadow(surface, shadow, self.rect.centerx, self.rect.bottom + 2, scale=1.08)

        img = self.animator.get_image()
        surface.blit(img, img.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 4)))

        # Crisp nameplate below feet
        lbl_col = self.cfg["accent"] if highlighted else settings.COLOR_TEXT_DIM
        lbl = self.assets.fonts["small"].render(self.cfg["name"], True, lbl_col)
        surface.blit(lbl, lbl.get_rect(center=(self.rect.centerx, self.rect.bottom + 16)))


# ---------------------------------------------------------------------------
# Sanctuary Lobby Scene Controller
# ---------------------------------------------------------------------------
class Lobby:
    """Interactive Soul Knight Sanctuary Lobby with Ghost possession & Sector Portal."""

    INTERACT_RADIUS = 88.0
    INTRO_ZOOM_START = 1.9
    INTRO_ZOOM_DURATION = 1.4

    def __init__(self, assets, from_intro: bool = False) -> None:
        self.assets = assets
        self.playfield = pygame.Rect(
            0,
            settings.HUD_HEIGHT,
            settings.SCREEN_WIDTH,
            settings.SCREEN_HEIGHT - settings.HUD_HEIGHT,
        )

        # Parse Lobby Sanctuary geometry & props
        self.floor_grid: list[list[str]] = []
        self.carpet_tiles: list[tuple[int, int, str]] = []
        self.wall_tiles: list[tuple[pygame.Rect, int]] = []
        self.solid_rects: list[pygame.Rect] = []
        self.torches: list[tuple[int, int]] = []
        self.consoles: list[pygame.Rect] = []
        self.static_props: list[tuple[pygame.Rect, str]] = []
        self.banners: list[tuple[pygame.Rect, int]] = []
        self.trophy_rect: pygame.Rect | None = None
        self.ghost_spawn = (settings.SCREEN_WIDTH / 2.0, settings.HUD_HEIGHT + settings.TILE_SIZE * 9.5)
        self._parse_lobby_grid()
        self._wall_shadows_south, self._wall_shadows_east = compute_wall_drop_shadows(settings.LOBBY_GRID)

        # Ornate 96x96 Sector Portal at top-center of sanctuary
        self.portal_center = (settings.SCREEN_WIDTH // 2, settings.HUD_HEIGHT + settings.TILE_SIZE * 2)
        self.portal_rect = pygame.Rect(0, 0, 96, 96)
        self.portal_rect.center = self.portal_center
        self.portal_trigger = pygame.Rect(0, 0, 56, 40)
        self.portal_trigger.center = (self.portal_center[0], self.portal_center[1] + 18)

        # Four symmetrical character vessels (Harold, MJ, Bai, Dale)
        self.vessels: dict[str, LobbyVessel] = {
            cid: LobbyVessel(cid, assets) for cid in ("harold", "mj", "bai", "dale")
        }

        # Controllable avatar state (starts as unbound Ghost)
        self.possessed_char: str | None = None
        self.x, self.y = self.ghost_spawn
        w, h = settings.PLAYER_HITBOX_SIZE
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.ghost_anim = assets.create_animator("ghost", default_state="float_idle")
        self.body_anim = assets.create_animator("harold", default_state="idle")
        self.weapon_slot = 0
        self.aim_angle = 0.0
        self.motion_trail = MotionTrail(max_ghosts=6)

        # Post-cutscene "Choose any vessel you want" indicator, smooth zoom-out & entry cross-fade
        self.vessel_indicator_active = False
        self.vessel_indicator_alpha = 0.0
        self.intro_zoom_active = False
        self.intro_zoom_timer = 0.0
        self.cam_zoom = 1.0
        self.controls_locked = False
        self._hud_alpha = 255.0
        self._entry_fade_timer = 0.0
        self._world_canvas = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._hud_surface = pygame.Surface((settings.SCREEN_WIDTH, settings.HUD_HEIGHT), pygame.SRCALPHA)
        self._entry_fade_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._entry_fade_surf.fill((8, 10, 18))
        self._vessel_banner_surf = self._build_vessel_banner()

        # Possession transition animation state
        self.seq_state: str | None = None  # None, "dive", "ignite"
        self.seq_timer = 0.0
        self.seq_target_id: str | None = None
        self.seq_start_pos = (self.x, self.y)
        self.screen_pulse_timer = 0.0
        self.screen_pulse_color = settings.COLOR_CYAN

        # Nearby vessel inspection, portal warning toast & timers
        self.nearby_vessel: LobbyVessel | None = None
        self.card_rect = pygame.Rect(0, 0, 260, 114)
        self.timer = 0.0
        self.toast_text = ""
        self.toast_timer = 0.0
        self.portal_warn_cd = 0.0

        # Pre-computed HUD plates (center panel sized for >= 18px horizontal padding)
        self._hud_left_plate = pygame.Rect(10, 8, 220, 46)
        self._hud_center_plate = pygame.Rect(240, 8, 468, 46)
        self._hud_right_plate = pygame.Rect(718, 8, 232, 46)

        # Pre-allocated pulse veil
        self._pulse_veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)

        if from_intro:
            self.on_enter(keep_possessed=None, show_vessel_indicator=True, fade_in=True, from_intro=True)

    def _parse_lobby_grid(self) -> None:
        ts = settings.TILE_SIZE
        grid = settings.LOBBY_GRID
        rows = len(grid)
        cols = len(grid[0])

        def is_rug(r: int, c: int) -> bool:
            return 0 <= r < rows and 0 <= c < cols and grid[r][c] in ("R", "G")

        prop_map = {
            "W": "weapon_rack",
            "L": "locker",
            "H": "bookshelf",
            "P": "plant",
        }

        for r_idx, row_str in enumerate(grid):
            row_chars = []
            for c_idx, ch in enumerate(row_str):
                row_chars.append(ch)
                rect = pygame.Rect(c_idx * ts, settings.HUD_HEIGHT + r_idx * ts, ts, ts)
                if ch == "#":
                    variant = 1 if (c_idx % 3 == 0) else 0
                    self.wall_tiles.append((rect, variant))
                    self.solid_rects.append(rect)
                elif ch == "T":
                    self.torches.append((rect.x, rect.y))
                    self.solid_rects.append(rect.inflate(-10, -10))
                elif ch == "K":
                    self.consoles.append(rect)
                    self.solid_rects.append(rect.inflate(-6, -8))
                elif ch in prop_map:
                    self.static_props.append((rect, prop_map[ch]))
                    self.solid_rects.append(rect.inflate(-8, -8))
                elif ch in ("1", "2", "3"):
                    self.banners.append((rect, int(ch) - 1))
                elif ch == "V":
                    self.trophy_rect = rect
                    self.solid_rects.append(rect.inflate(-10, -10))
                elif ch == "G":
                    self.ghost_spawn = (float(rect.centerx), float(rect.centery))

                # Auto-tile royal red carpet so gold trim ONLY appears on outer perimeter
                if is_rug(r_idx, c_idx):
                    up = is_rug(r_idx - 1, c_idx)
                    dn = is_rug(r_idx + 1, c_idx)
                    lt = is_rug(r_idx, c_idx - 1)
                    rt = is_rug(r_idx, c_idx + 1)
                    if not up and not lt:
                        key = "rug_tl"
                    elif not up and not rt:
                        key = "rug_tr"
                    elif not dn and not lt:
                        key = "rug_bl"
                    elif not dn and not rt:
                        key = "rug_br"
                    elif not up:
                        key = "rug_top"
                    elif not dn:
                        key = "rug_bottom"
                    elif not lt:
                        key = "rug_left"
                    elif not rt:
                        key = "rug_right"
                    elif not is_rug(r_idx - 1, c_idx - 1):
                        key = "rug_itl"
                    elif not is_rug(r_idx - 1, c_idx + 1):
                        key = "rug_itr"
                    elif not is_rug(r_idx + 1, c_idx - 1):
                        key = "rug_ibl"
                    elif not is_rug(r_idx + 1, c_idx + 1):
                        key = "rug_ibr"
                    else:
                        key = "rug_center"
                    self.carpet_tiles.append((rect.x, rect.y, key))
            self.floor_grid.append(row_chars)

    def _build_vessel_banner(self) -> pygame.Surface:
        """Pre-render sleek compact single-line bottom-center vessel prompt banner."""
        w, h = 580, 32
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        panel = pygame.Rect(2, 2, w - 4, h - 4)
        draw_beveled_panel(
            surf,
            panel,
            fill_color=(16, 22, 38),
            border_color=settings.COLOR_CYAN,
            highlight_color=(96, 168, 214),
            shadow_color=(10, 14, 24),
            corner_accents=True,
            accent_color=settings.COLOR_AMBER,
        )
        t1 = self.assets.fonts["hud"].render("Choose any vessel you want", True, settings.COLOR_AMBER)
        sep = self.assets.fonts["small"].render("  —  ", True, settings.COLOR_TEXT_DIM)
        t2 = self.assets.fonts["small"].render("Walk to a pod & press [E] to possess", True, settings.COLOR_CYAN)
        total_w = t1.get_width() + sep.get_width() + t2.get_width()
        x = (w - total_w) // 2
        cy = h // 2
        surf.blit(t1, t1.get_rect(midleft=(x, cy - 1)))
        x += t1.get_width()
        surf.blit(sep, sep.get_rect(midleft=(x, cy)))
        x += sep.get_width()
        surf.blit(t2, t2.get_rect(midleft=(x, cy)))
        return surf

    @property
    def vessel_banner_rect(self) -> pygame.Rect:
        """Screen rect of the bottom-center vessel prompt banner (never overlaps pods/tooltips)."""
        return self._vessel_banner_surf.get_rect(midbottom=(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 10))

    def on_enter(
        self,
        keep_possessed: str | None = None,
        show_vessel_indicator: bool = False,
        fade_in: bool = False,
        from_intro: bool = False,
    ) -> None:
        """Called when entering the Lobby from Main Menu, Intro Cutscene, or Level Select."""
        self.seq_state = None
        self.seq_target_id = None
        self.nearby_vessel = None
        self.portal_warn_cd = 0.0
        self.toast_text = ""
        self.toast_timer = 0.0
        self.motion_trail.clear()
        self._entry_fade_timer = 0.55 if (fade_in or from_intro) else 0.0

        for v in self.vessels.values():
            v.reset_dormant()

        if keep_possessed in self.vessels:
            self.possessed_char = keep_possessed
            self.vessels[keep_possessed].state = "possessed"
            self.body_anim = self.assets.create_animator(keep_possessed, default_state="idle")
            self.weapon_slot = 0
            # Spawn safely below the portal so entering doesn't immediately re-trigger it
            self.x = settings.SCREEN_WIDTH / 2.0
            self.y = settings.HUD_HEIGHT + settings.TILE_SIZE * 4.8
            self.vessel_indicator_active = False
            self.vessel_indicator_alpha = 0.0
            self.intro_zoom_active = False
            self.intro_zoom_timer = 0.0
            self.cam_zoom = 1.0
            self.controls_locked = False
            self._hud_alpha = 255.0
        else:
            self.possessed_char = None
            self.x, self.y = self.ghost_spawn
            self.ghost_anim.set_state("float_idle", force_reset=True)
            self.vessel_indicator_active = bool(show_vessel_indicator or from_intro)
            if from_intro:
                self.intro_zoom_active = True
                self.intro_zoom_timer = 0.0
                self.cam_zoom = self.INTRO_ZOOM_START
                self.controls_locked = True
                self._hud_alpha = 0.0
                self.vessel_indicator_alpha = 0.0
            else:
                self.intro_zoom_active = False
                self.intro_zoom_timer = 0.0
                self.cam_zoom = 1.0
                self.controls_locked = False
                self._hud_alpha = 255.0
                self.vessel_indicator_alpha = 255.0 if self.vessel_indicator_active else 0.0

        self.rect.center = (int(self.x), int(self.y))

    def snap_intro_zoom(self) -> None:
        """Immediately complete the arrival zoom-out reveal and unlock player movement."""
        self.intro_zoom_active = False
        self.intro_zoom_timer = self.INTRO_ZOOM_DURATION
        self.cam_zoom = 1.0
        self.controls_locked = False
        self._entry_fade_timer = 0.0
        self._hud_alpha = 255.0
        if self.vessel_indicator_active:
            self.vessel_indicator_alpha = 255.0

    def _begin_possession(self, target_id: str) -> None:
        """Start the Ghost dive -> eyes_ignite possession sequence on target_id."""
        if self.seq_state is not None or target_id not in self.vessels:
            return
        if self.possessed_char == target_id:
            return

        # If already possessing another vessel, return that body to its pedestal dormant
        if self.possessed_char is not None and self.possessed_char in self.vessels:
            self.vessels[self.possessed_char].reset_dormant()
            self.possessed_char = None

        self.seq_state = "dive"
        self.seq_timer = 0.24
        self.seq_target_id = target_id
        self.seq_start_pos = (self.x, self.y)
        target = self.vessels[target_id]
        self.ghost_anim.set_facing(target.home_x - self.x)
        self.ghost_anim.set_state("possess_dive", force_reset=True)
        self.assets.play_sfx("ui_select")

    def eject_to_ghost(self) -> None:
        """Eject from current vessel back into Ghost form; body returns dormant."""
        if self.possessed_char is None or self.seq_state is not None:
            return
        old_id = self.possessed_char
        self.vessels[old_id].reset_dormant()
        self.possessed_char = None
        self.ghost_anim.set_state("float_idle", force_reset=True)
        self.screen_pulse_color = settings.COLOR_CYAN
        self.screen_pulse_timer = 0.22
        self.assets.play_sfx("ui_select")
        self._show_toast("Ejected to Ghost form — possess any vessel!", 2.0)

    def _show_toast(self, text: str, duration: float = 2.4) -> None:
        self.toast_text = text
        self.toast_timer = duration

    # -----------------------------------------------------------------------
    # Events & Simulation Update
    # -----------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> tuple[str, str | None] | None:
        """Process one-time Lobby interactions. Returns ('back', None) or None."""
        if self.intro_zoom_active:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                self.snap_intro_zoom()
            return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.assets.play_sfx("ui_select")
                return ("back", None)

            if self.seq_state is not None:
                return None

            if event.key in (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE):
                if self.nearby_vessel is not None:
                    self._begin_possession(self.nearby_vessel.char_id)
            elif event.key == pygame.K_g:
                self.eject_to_ghost()
            elif event.key == pygame.K_q and self.possessed_char is not None:
                self.weapon_slot = 1 - self.weapon_slot
                self.assets.play_sfx("weapon_switch")

        elif event.type == pygame.MOUSEBUTTONDOWN and self.seq_state is None:
            if event.button == 1:
                # Left click on nearby vessel card or directly on any dormant vessel sprite
                if self.nearby_vessel is not None and self.card_rect.collidepoint(event.pos):
                    self._begin_possession(self.nearby_vessel.char_id)
                    return None
                for v in self.vessels.values():
                    if v.state == "dormant" and v.rect.inflate(26, 26).collidepoint(event.pos):
                        self._begin_possession(v.char_id)
                        return None
            elif event.button == 3 and self.possessed_char is not None:
                self.weapon_slot = 1 - self.weapon_slot
                self.assets.play_sfx("weapon_switch")

        elif event.type == pygame.MOUSEWHEEL and self.possessed_char is not None:
            self.weapon_slot = 1 - self.weapon_slot
            self.assets.play_sfx("weapon_switch")

        return None

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        mouse_pos: tuple[int, int] | None = None,
    ) -> tuple[str, str | None] | None:
        """Advance Lobby simulation. Returns ('enter_level_select', char_id) on portal entry."""
        self.timer += dt
        self.motion_trail.update(dt)
        if self._entry_fade_timer > 0.0:
            self._entry_fade_timer = max(0.0, self._entry_fade_timer - dt)
        if self.vessel_indicator_active and self.possessed_char is None and self.seq_state is None:
            if self.nearby_vessel is not None:
                # Auto-hide banner cleanly while inspecting any vessel detail card
                self.vessel_indicator_alpha = max(0.0, self.vessel_indicator_alpha - dt * 900.0)
            else:
                self.vessel_indicator_alpha = min(255.0, self.vessel_indicator_alpha + dt * 520.0)
        elif self.vessel_indicator_alpha > 0.0:
            self.vessel_indicator_alpha = max(0.0, self.vessel_indicator_alpha - dt * 560.0)
            if self.vessel_indicator_alpha <= 0.0:
                self.vessel_indicator_active = False
        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
            if self.toast_timer == 0.0:
                self.toast_text = ""
        if self.portal_warn_cd > 0.0:
            self.portal_warn_cd = max(0.0, self.portal_warn_cd - dt)
        if self.screen_pulse_timer > 0.0:
            self.screen_pulse_timer = max(0.0, self.screen_pulse_timer - dt)

        for vessel in self.vessels.values():
            vessel.update(dt)

        # Cinematic Arrival Zoom-Out from Opening Cutscene (1.9x -> 1.0x over 1.4s, cubic ease-out)
        if self.intro_zoom_active:
            self.intro_zoom_timer += dt
            t = min(1.0, self.intro_zoom_timer / max(0.01, self.INTRO_ZOOM_DURATION))
            ease = 1.0 - (1.0 - t) ** 3
            self.cam_zoom = self.INTRO_ZOOM_START + (1.0 - self.INTRO_ZOOM_START) * ease
            ui_fade = max(0.0, min(1.0, (t - 0.55) / 0.45))
            self._hud_alpha = ui_fade * 255.0
            if self.vessel_indicator_active:
                self.vessel_indicator_alpha = ui_fade * 255.0
            self.ghost_anim.set_state("float_idle")
            self.ghost_anim.update(dt)
            if t >= 1.0:
                self.cam_zoom = 1.0
                self.intro_zoom_active = False
                self.controls_locked = False
                self._hud_alpha = 255.0
                if self.vessel_indicator_active:
                    self.vessel_indicator_alpha = 255.0
            return None

        # Handle possession transition animation (Ghost dive -> eyes_ignite -> control)
        if self.seq_state == "dive" and self.seq_target_id is not None:
            target = self.vessels[self.seq_target_id]
            self.seq_timer -= dt
            progress = min(1.0, max(0.0, 1.0 - (self.seq_timer / 0.24)))
            self.x = self.seq_start_pos[0] + (target.home_x - self.seq_start_pos[0]) * progress
            self.y = self.seq_start_pos[1] + (target.home_y - self.seq_start_pos[1]) * progress
            self.rect.center = (int(self.x), int(self.y))
            self.ghost_anim.update(dt)
            if self.seq_timer <= 0.0:
                self.seq_state = "ignite"
                self.seq_timer = 0.46
                target.start_ignite()
                self.screen_pulse_color = target.cfg["accent"]
                self.screen_pulse_timer = 0.34
                self.assets.play_sfx("possess_ignite")
            return None

        if self.seq_state == "ignite" and self.seq_target_id is not None:
            target = self.vessels[self.seq_target_id]
            self.seq_timer -= dt
            if self.seq_timer <= 0.0:
                self.possessed_char = self.seq_target_id
                target.state = "possessed"
                self.x, self.y = target.home_x, target.home_y
                self.rect.center = (int(self.x), int(self.y))
                self.body_anim = self.assets.create_animator(self.possessed_char, default_state="idle")
                self.weapon_slot = 0
                self.seq_state = None
                self.seq_target_id = None
                self.nearby_vessel = None
                cfg = settings.CHARACTER_CONFIGS[self.possessed_char]
                self._show_toast(f"Possessed {cfg['name']}! Enter the top Sector Portal to deploy.", 2.8)
            return None

        # Normal 8-way movement (Ghost or Possessed Vessel)
        dx, dy = 0.0, 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1.0
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1.0

        moving = (dx != 0.0 or dy != 0.0)
        if moving:
            mag = math.hypot(dx, dy)
            dx /= mag
            dy /= mag
            self.aim_angle = math.atan2(dy, dx)

        if self.possessed_char is None:
            speed = settings.GHOST_SPEED
        else:
            speed = float(settings.CHARACTER_CONFIGS[self.possessed_char].get("speed", settings.PLAYER_SPEED))
        self.x += dx * speed * dt
        self.rect.centerx = int(round(self.x))
        for solid in self.solid_rects:
            if self.rect.colliderect(solid):
                if dx > 0:
                    self.rect.right = solid.left
                elif dx < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)

        self.y += dy * speed * dt
        self.rect.centery = int(round(self.y))
        for solid in self.solid_rects:
            if self.rect.colliderect(solid):
                if dy > 0:
                    self.rect.bottom = solid.top
                elif dy < 0:
                    self.rect.top = solid.bottom
                self.y = float(self.rect.centery)

        self.rect.clamp_ip(self.playfield)
        self.x, self.y = float(self.rect.centerx), float(self.rect.centery)

        # Update active animator & weapon aim preview
        if mouse_pos is not None and self.playfield.collidepoint(mouse_pos) and self.possessed_char is not None:
            self.aim_angle = math.atan2(mouse_pos[1] - self.y, mouse_pos[0] - self.x)

        if self.possessed_char is None:
            if dx != 0.0:
                self.ghost_anim.set_facing(dx)
            self.ghost_anim.set_state("float_move" if moving else "float_idle")
            self.ghost_anim.update(dt)
            if moving:
                self.motion_trail.emit(
                    self.x, self.rect.bottom,
                    self.ghost_anim.get_image(),
                    tint=(88, 240, 255),
                    base_alpha=88,
                    max_age=0.22,
                    interval=0.045,
                )
        else:
            if dx != 0.0:
                self.body_anim.set_facing(dx)
            self.body_anim.set_state("walk" if moving else "idle")
            self.body_anim.update(dt)

        # Detect closest dormant vessel within inspection radius
        best_v = None
        best_d = self.INTERACT_RADIUS
        for v in self.vessels.values():
            if v.state != "dormant":
                continue
            d = math.hypot(v.home_x - self.x, v.home_y - self.y)
            if d < best_d:
                best_d = d
                best_v = v
        self.nearby_vessel = best_v

        # Check Sector Portal interaction
        if self.rect.colliderect(self.portal_trigger):
            if self.possessed_char is None:
                if self.portal_warn_cd <= 0.0:
                    self.assets.play_sfx("ui_locked")
                    self._show_toast("Possess a vessel (Harold, MJ, Bai, or Dale) before entering the portal!", 2.5)
                    self.portal_warn_cd = 1.6
            else:
                self.assets.play_sfx("portal_open")
                # Push slightly south so returning to Lobby doesn't immediately re-enter
                self.y = float(self.portal_trigger.bottom + 32)
                self.rect.centery = int(self.y)
                return ("enter_level_select", self.possessed_char)

        return None

    # -----------------------------------------------------------------------
    # Rendering (Sanctuary Floor, Pedestals, Portal, Actors, Inspection Card & HUD)
    # -----------------------------------------------------------------------
    def _draw_world(self, surface: pygame.Surface, has_jareds_mask: bool = False) -> None:
        """Render the live Sanctuary Lobby playfield (floor, carpet, pods, portal, vessels & actor)."""
        surface.fill(settings.COLOR_OUTLINE)
        ts = settings.TILE_SIZE
        lt = self.assets.lobby_tiles
        pulse = (math.sin(self.timer * 5.0) + 1.0) * 0.5

        # 1. Sanctuary Floor & Clean Auto-Tiled Royal Carpet Runner
        for r_idx, row_chars in enumerate(self.floor_grid):
            y = settings.HUD_HEIGHT + r_idx * ts
            for c_idx in range(len(row_chars)):
                x = c_idx * ts
                surface.blit(lt["floors"][(r_idx * 5 + c_idx * 7) % 4], (x, y))

        for rx, ry, rug_key in self.carpet_tiles:
            surface.blit(lt[rug_key], (rx, ry))

        # 1b. Architectural Wall Drop Shadows (2.5D depth)
        draw_wall_drop_shadows(
            surface, self.assets, self._wall_shadows_south, self._wall_shadows_east
        )

        # 2. Vessel Rune Pedestals (4 symmetrical stations)
        for cid, v in self.vessels.items():
            col, row = v.cfg["lobby_tile"]
            surface.blit(lt["pedestals"][cid], (col * ts, settings.HUD_HEIGHT + row * ts))

        # 3. Walls, Hanging Banners, Props, Consoles, Braziers, Trophy Pedestal & Sector Portal
        for rect, variant in self.wall_tiles:
            surface.blit(lt["walls"][variant], rect.topleft)

        for rect, banner_idx in self.banners:
            surface.blit(lt["banners"][banner_idx], rect.topleft)

        for rect, prop_key in self.static_props:
            surface.blit(lt[prop_key], rect.topleft)

        cons_idx = int(self.timer * 4.0) % len(lt["consoles"])
        for rect in self.consoles:
            surface.blit(lt["consoles"][cons_idx], rect.topleft)

        torch_idx = int(self.timer * 8.0) % len(lt["torches"])
        for tx, ty in self.torches:
            surface.blit(lt["torches"][torch_idx], (tx, ty))

        # Trophy Pedestal (empty velvet stand initially -> floating glowing Jared's Mask once earned!)
        if self.trophy_rect is not None:
            surface.blit(lt["trophy_pedestal"], self.trophy_rect.topleft)
            if has_jareds_mask:
                m_idx = int(self.timer * 6.0) % len(self.assets.jareds_mask_frames)
                m_img = self.assets.jareds_mask_frames[m_idx]
                bob = int(round(math.sin(self.timer * 4.5) * 3))
                surface.blit(m_img, m_img.get_rect(center=(self.trophy_rect.centerx, self.trophy_rect.top + 8 + bob)))
                t_lbl = self.assets.fonts["small"].render("JARED'S MASK", True, settings.COLOR_AMBER)
                surface.blit(t_lbl, t_lbl.get_rect(center=(self.trophy_rect.centerx, self.trophy_rect.bottom + 10)))
            else:
                if math.hypot(self.trophy_rect.centerx - self.x, self.trophy_rect.centery - self.y) < 115.0:
                    t_lbl = self.assets.fonts["small"].render("EMPTY TROPHY STAND", True, settings.COLOR_TEXT_DIM)
                    surface.blit(t_lbl, t_lbl.get_rect(center=(self.trophy_rect.centerx, self.trophy_rect.bottom + 10)))

        if self.possessed_char is not None:
            glow_idx = int(self.timer * 5.0) % len(self.assets.portal_glow_lobby_frames)
            glow_img = self.assets.portal_glow_lobby_frames[glow_idx]
            surface.blit(glow_img, glow_img.get_rect(center=self.portal_center))

        port_idx = int(self.timer * 7.0) % len(lt["portal"])
        surface.blit(lt["portal"][port_idx], self.portal_rect.topleft)

        # Portal label above archway
        p_label_col = settings.COLOR_CYAN if self.possessed_char else settings.COLOR_AMBER
        p_label_txt = "SECTOR PORTAL (READY)" if self.possessed_char else "SECTOR PORTAL (POSSESS VESSEL FIRST)"
        p_lbl = self.assets.fonts["small"].render(p_label_txt, True, p_label_col)
        p_bg = p_lbl.get_rect(center=(self.portal_center[0], self.portal_rect.top + 8)).inflate(14, 6)
        pygame.draw.rect(surface, (14, 18, 30), p_bg)
        pygame.draw.rect(surface, p_label_col, p_bg, 1)
        surface.blit(p_lbl, p_lbl.get_rect(center=p_bg.center))

        # 4. Y-Sorted Vessels & Active Player/Ghost
        draw_list: list[tuple[int, str, object]] = []
        for v in self.vessels.values():
            if v.state != "possessed":
                draw_list.append((v.rect.bottom, "vessel", v))
        if self.seq_state != "ignite":
            draw_list.append((self.rect.bottom, "actor", None))
        draw_list.sort(key=lambda item: item[0])

        for _, kind, obj in draw_list:
            if kind == "vessel":
                v = obj
                v.draw(surface, pulse, highlighted=(v is self.nearby_vessel))
            else:
                self._draw_actor(surface)

        # 5. Post-Cutscene Bobbing Vessel Indicator Arrows (drawn in world space so zoom reveals them!)
        if self.vessel_indicator_active and self.possessed_char is None and self.seq_state is None:
            bob_arrow = int(round(math.sin(self.timer * 6.0) * 4.0))
            arrow_frames = getattr(self.assets, "vessel_indicator_arrow_frames", None)
            if arrow_frames:
                arrow_img = arrow_frames[int(self.timer * 10.0) % len(arrow_frames)]
            else:
                arrow_img = self.assets.vessel_indicator_arrow
            for v in self.vessels.values():
                if v.state == "dormant" and v is not self.nearby_vessel:
                    surface.blit(
                        arrow_img,
                        arrow_img.get_rect(midbottom=(v.rect.centerx, v.rect.top - 14 + bob_arrow)),
                    )

    def draw(self, surface: pygame.Surface, has_jareds_mask: bool = False) -> None:
        z = max(1.0, float(self.cam_zoom))
        if z > 1.001:
            # Render live Sanctuary Lobby onto virtual canvas and zoom smoothly centered on Ghost
            self._draw_world(self._world_canvas, has_jareds_mask=has_jareds_mask)
            surface.fill(settings.COLOR_HUD_BG)

            vw, vh = self.playfield.w, self.playfield.h
            crop_w = max(160, int(round(vw / z)))
            crop_h = max(96, int(round(vh / z)))
            crop_x = int(round(self.x - crop_w * 0.5))
            crop_y = int(round(self.y - crop_h * 0.5))
            crop_x = max(0, min(vw - crop_w, crop_x))
            crop_y = max(settings.HUD_HEIGHT, min(settings.SCREEN_HEIGHT - crop_h, crop_y))
            crop_rect = pygame.Rect(crop_x, crop_y, crop_w, crop_h)

            zoomed = pygame.transform.scale(self._world_canvas.subsurface(crop_rect), (vw, vh))
            surface.blit(zoomed, self.playfield.topleft)
        else:
            self._draw_world(surface, has_jareds_mask=has_jareds_mask)

        # 5b. Bottom-Center "Choose any vessel you want" Banner (fades in cleanly as camera settles)
        if self.vessel_indicator_alpha > 2.0 and self.nearby_vessel is None:
            self._vessel_banner_surf.set_alpha(int(round(self.vessel_indicator_alpha)))
            surface.blit(self._vessel_banner_surf, self.vessel_banner_rect)

        # 6. Possession / Eject neon screen pulse
        if self.screen_pulse_timer > 0.0:
            alpha = int(115 * (self.screen_pulse_timer / 0.34))
            c = self.screen_pulse_color
            self._pulse_veil.fill((c[0], c[1], c[2], max(0, min(140, alpha))))
            surface.blit(self._pulse_veil, (0, 0))

        # 7. Top 64px HUD Bar (fades in smoothly as zoom-out settles at 1.0x)
        if self._hud_alpha >= 253.0:
            self._draw_lobby_hud(surface)
        elif self._hud_alpha > 2.0:
            self._hud_surface.fill((0, 0, 0, 0))
            self._draw_lobby_hud(self._hud_surface)
            self._hud_surface.set_alpha(int(round(self._hud_alpha)))
            surface.blit(self._hud_surface, (0, 0))

        # 8. Toast Notification Banner
        if self.toast_text:
            col = settings.COLOR_AMBER if "Possess a vessel" in self.toast_text else settings.COLOR_CYAN
            t_surf = self.assets.fonts["body"].render(self.toast_text, True, col)
            t_box = t_surf.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 54)).inflate(28, 14)
            draw_beveled_panel(
                surface,
                t_box,
                fill_color=(18, 22, 36),
                border_color=col,
                highlight_color=settings.COLOR_BEVEL_LIGHT,
                shadow_color=(10, 12, 20),
            )
            surface.blit(t_surf, t_surf.get_rect(center=(t_box.centerx, t_box.centery - 1)))

        # 9. Floating Character Inspection Card drawn LAST so NOTHING ever obscures vessel stats!
        if self.nearby_vessel is not None and self.seq_state is None and not self.intro_zoom_active:
            self._draw_vessel_card(surface, self.nearby_vessel)

        # 10. Smooth cross-fade-in from Opening Lore Cutscene
        if self._entry_fade_timer > 0.0:
            fa = int(round(255.0 * (self._entry_fade_timer / 0.55)))
            self._entry_fade_surf.set_alpha(max(0, min(255, fa)))
            surface.blit(self._entry_fade_surf, (0, 0))

    def _draw_actor(self, surface: pygame.Surface) -> None:
        self.motion_trail.draw(surface, (0, 0), y_pad=2)
        shadow = self.assets.shadows["small"]

        if self.possessed_char is None or self.seq_state == "dive":
            bob_f = math.sin(self.timer * 5.0) if self.seq_state is None else 0.0
            bob_y = int(round(bob_f * 3.0))
            # Floating Ghost dynamically shrinks & softens its ground shadow as it rises
            draw_contact_shadow(
                surface, shadow,
                self.rect.centerx, self.rect.bottom + 2,
                scale=0.88 - bob_f * 0.08,
                alpha=int(185 - bob_f * 25),
            )
            img = self.ghost_anim.get_image()
            surface.blit(img, img.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 2 + bob_y)))
        else:
            draw_contact_shadow(surface, shadow, self.rect.centerx, self.rect.bottom + 2, scale=1.02)
            img = self.body_anim.get_image()
            surface.blit(img, img.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 4)))

            # Render equipped held weapon preview rotated toward movement/aim
            w_key = settings.CHARACTER_CONFIGS[self.possessed_char]["weapons"][self.weapon_slot]
            w_pack = self.assets.weapons[w_key]
            aim_left = abs(self.aim_angle) > (math.pi / 2.0)
            base_w = w_pack["idle_flip"] if aim_left else w_pack["idle"]
            deg = -math.degrees(self.aim_angle)
            rot = pygame.transform.rotate(base_w, deg)
            wx = self.rect.centerx + math.cos(self.aim_angle) * 10.0
            wy = self.rect.centery + math.sin(self.aim_angle) * 10.0 + 3.0
            surface.blit(rot, rot.get_rect(center=(int(wx), int(wy))))

    @staticmethod
    def _wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
        """Word-wrap text into lines that fit within max_width pixels."""
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines or [""]

    def _draw_vessel_card(self, surface: pygame.Surface, vessel: LobbyVessel) -> None:
        cfg = vessel.cfg
        accent = cfg["accent"]
        small_font = self.assets.fonts["small"]
        card_w = 324
        desc_lines = self._wrap_text(small_font, cfg.get("ability_desc", ""), card_w - 28)
        card_h = 114 + len(desc_lines) * 16 + 40

        cx = max(card_w // 2 + 16, min(settings.SCREEN_WIDTH - card_w // 2 - 16, vessel.rect.centerx))
        cy = max(settings.HUD_HEIGHT + card_h // 2 + 10, vessel.rect.top - card_h // 2 - 18)
        cy = min(settings.SCREEN_HEIGHT - card_h // 2 - 8, cy)
        self.card_rect = pygame.Rect(0, 0, card_w, card_h)
        self.card_rect.center = (cx, cy)

        draw_beveled_panel(
            surface,
            self.card_rect,
            fill_color=(18, 24, 40),
            border_color=accent,
            highlight_color=settings.COLOR_BEVEL_LIGHT,
            shadow_color=(10, 14, 24),
            corner_accents=True,
            accent_color=accent,
        )

        # Header name + title
        name_surf = self.assets.fonts["hud"].render(f"{cfg['name']} — {cfg['title']}", True, accent)
        surface.blit(name_surf, (self.card_rect.x + 14, self.card_rect.y + 8))

        # Compact HP / SHIELD / SPEED stat bars + exact numbers
        stat_rows = [
            ("HP", int(cfg["max_hp"]), 12, settings.COLOR_HP_FILL),
            ("SHD", int(cfg["max_shield"]), 6, settings.COLOR_SHIELD_FILL),
            ("SPD", int(cfg["speed"]), 280, settings.COLOR_CYAN),
        ]
        sy = self.card_rect.y + 32
        bar_w = 56
        for idx, (s_lbl, val, cap, col) in enumerate(stat_rows):
            sx = self.card_rect.x + 14 + idx * 100
            t = small_font.render(f"{s_lbl} {val}", True, settings.COLOR_WHITE)
            surface.blit(t, (sx, sy))
            br = pygame.Rect(sx, sy + 16, bar_w, 6)
            pygame.draw.rect(surface, (12, 16, 26), br.inflate(2, 2))
            fw = int(round(bar_w * min(1.0, val / float(cap))))
            if fw > 0:
                pygame.draw.rect(surface, col, (br.x, br.y, fw, br.h))

        # Weapons, Signature Ability & Wrapped Description
        w_surf = small_font.render(f"Weapons: {cfg['weapons_label']}", True, settings.COLOR_WHITE)
        a_surf = small_font.render(f"Ability: {cfg['ability_label']}", True, accent)
        surface.blit(w_surf, (self.card_rect.x + 14, self.card_rect.y + 74))
        surface.blit(a_surf, (self.card_rect.x + 14, self.card_rect.y + 94))
        for line_idx, line in enumerate(desc_lines):
            d_surf = small_font.render(line, True, settings.COLOR_TEXT_DIM)
            surface.blit(d_surf, (self.card_rect.x + 14, self.card_rect.y + 114 + line_idx * 16))

        # Action prompt pill
        prompt_rect = pygame.Rect(self.card_rect.x + 12, self.card_rect.bottom - 30, card_w - 24, 22)
        pygame.draw.rect(surface, (28, 36, 56), prompt_rect)
        pygame.draw.rect(surface, accent, prompt_rect, 1)
        p_txt = small_font.render("[E] / [ENTER] / [CLICK] POSSESS BODY", True, settings.COLOR_WHITE)
        surface.blit(p_txt, p_txt.get_rect(center=prompt_rect.center))
        draw_corner_brackets(surface, self.card_rect, accent, length=8, thickness=2, pad=3)

    def _draw_lobby_hud(self, surface: pygame.Surface) -> None:
        hud_rect = pygame.Rect(0, 0, settings.SCREEN_WIDTH, settings.HUD_HEIGHT)
        pygame.draw.rect(surface, settings.COLOR_HUD_BG, hud_rect)
        pygame.draw.rect(surface, settings.COLOR_WALL_TOP, (0, settings.HUD_HEIGHT - 4, settings.SCREEN_WIDTH, 2))
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, (0, settings.HUD_HEIGHT - 2, settings.SCREEN_WIDTH, 2))

        # Left Plate: Ghost vs Active Vessel
        if self.possessed_char is None:
            left_col = settings.COLOR_CYAN
            left_txt = "FORM: GHOST (SPIRIT)"
        else:
            cfg = settings.CHARACTER_CONFIGS[self.possessed_char]
            left_col = cfg["accent"]
            left_txt = f"VESSEL: {cfg['name']}"
        draw_hud_plate(surface, self._hud_left_plate, left_col)
        l_surf = self.assets.fonts["hud"].render(left_txt, True, left_col)
        surface.blit(l_surf, l_surf.get_rect(center=(self._hud_left_plate.centerx, self._hud_left_plate.centery - 1)))

        # Center Plate: Sanctuary instructions
        draw_hud_plate(surface, self._hud_center_plate, settings.COLOR_WALL_TOP)
        c_title = self.assets.fonts["hud"].render("SANCTUARY LOBBY", True, settings.COLOR_WHITE)
        c_sub = self.assets.fonts["small"].render(
            "Approach a Vessel -> [E] Possess -> Enter Top Portal",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(c_title, c_title.get_rect(center=(self._hud_center_plate.centerx, self._hud_center_plate.y + 15)))
        surface.blit(c_sub, c_sub.get_rect(center=(self._hud_center_plate.centerx, self._hud_center_plate.y + 34)))

        # Right Plate: Ghost Eject + Back
        draw_hud_plate(surface, self._hud_right_plate, settings.COLOR_WALL_TOP)
        right_str = "[G] GHOST  |  [ESC] MENU" if self.possessed_char else "[WASD] MOVE  |  [ESC] MENU"
        r_surf = self.assets.fonts["small"].render(right_str, True, settings.COLOR_TEXT_DIM)
        surface.blit(r_surf, r_surf.get_rect(center=(self._hud_right_plate.centerx, self._hud_right_plate.centery - 1)))


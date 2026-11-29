"""
Single reusable Level engine for Campaign Levels 1-5 in Rise and Shoot.

ZERO copy-pasted level classes: all geometry, enemies, waves, and trap timings
across Levels 1-5 are driven strictly by core.settings.LEVEL_CONFIGS[level_num].
Reuses Player, Enemy, AbilityManager, Bullet, FloorTrap, ExitPortal, and OneShotVFX
from the entities package.
"""

import math
import random
import pygame

from core import settings
from entities.abilities import AbilityManager
from entities.enemies import Enemy
from entities.player import Player
from entities.world_objects import Bullet, ExitPortal, FloorTrap, OneShotVFX
from ui.widgets import draw_beveled_panel, draw_hud_plate, draw_pixel_crosshair


# ---------------------------------------------------------------------------
# Reusable Campaign Level Controller (Drives Levels 1 through 5)
# ---------------------------------------------------------------------------
class Level:
    """Single reusable chamber engine driven by settings.LEVEL_CONFIGS[level_num]."""

    def __init__(self, level_num: int, assets, char_id: str = settings.DEFAULT_CHARACTER) -> None:
        self.level_num = level_num
        self.config = settings.LEVEL_CONFIGS[level_num]
        self.assets = assets
        self.char_id = char_id

        self.playfield = pygame.Rect(
            0,
            settings.HUD_HEIGHT,
            settings.SCREEN_WIDTH,
            settings.SCREEN_HEIGHT - settings.HUD_HEIGHT,
        )

        self.floor_grid: list[list[int]] = []
        self.wall_tiles: list[tuple[pygame.Rect, int]] = []
        self.cover_tiles: list[tuple[pygame.Rect, str]] = []
        self.solid_rects: list[pygame.Rect] = []
        self.traps: list[FloorTrap] = []
        self.portal: ExitPortal | None = None
        self.spawn_points: list[tuple[float, float]] = []
        player_spawn = (settings.TILE_SIZE * 2.5, settings.HUD_HEIGHT + settings.TILE_SIZE * 2.5)

        self._parse_map_grid(player_spawn)

        self.player = Player(self._player_spawn, assets, char_id=char_id)
        self.abilities = AbilityManager(assets)
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.vfx: list[OneShotVFX] = []

        self.waves = self.config["waves"]
        self.total_waves = len(self.waves)
        self.current_wave_idx = 0
        self.wave_delay_timer = 0.0
        self.room_cleared = False

        self.hint_timer = settings.HINT_BANNER_DURATION
        self.callout_text = ""
        self.callout_timer = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0
        self.mouse_aim_active = False
        self.mouse_pos = (settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2)

        self._hud_left_plate = pygame.Rect(10, 8, 192, 46)
        self._hud_center_plate = pygame.Rect(220, 8, 430, 46)
        self._hud_right_plate = pygame.Rect(668, 8, 282, 46)

        self._spawn_wave(0)

    # -----------------------------------------------------------------------
    # Map Parsing & Wave Spawning
    # -----------------------------------------------------------------------
    def _parse_map_grid(self, default_spawn: tuple[float, float]) -> None:
        grid = self.config["map_grid"]
        trap_cycle = self.config.get("trap_cycle")
        self._player_spawn = default_spawn
        ts = settings.TILE_SIZE

        for row_idx, row_str in enumerate(grid):
            floor_row = []
            for col_idx, ch in enumerate(row_str):
                floor_row.append((row_idx * 11 + col_idx * 7 + self.level_num * 3) % 4)
                rect = pygame.Rect(col_idx * ts, settings.HUD_HEIGHT + row_idx * ts, ts, ts)

                if ch == "#":
                    wall_variant = 1 if (col_idx + row_idx) % 5 == 0 else 0
                    self.wall_tiles.append((rect, wall_variant))
                    self.solid_rects.append(rect)
                elif ch == "C":
                    cover_kind = "pillar" if self.level_num >= 4 else (
                        "crate_alt" if (col_idx + row_idx) % 3 == 0 else "crate"
                    )
                    self.cover_tiles.append((rect, cover_kind))
                    self.solid_rects.append(rect)
                elif ch == "^" and trap_cycle is not None:
                    offset = 0.0 if (col_idx % 2 == 0) else 0.4
                    self.traps.append(FloorTrap(col_idx, row_idx, trap_cycle, self.assets, offset))
                elif ch == "P":
                    self._player_spawn = (float(rect.centerx), float(rect.centery))
                elif ch == "E":
                    self.portal = ExitPortal(col_idx, row_idx, self.assets)
                elif ch == "S":
                    self.spawn_points.append((float(rect.centerx), float(rect.centery)))
            self.floor_grid.append(floor_row)

        if self.portal is None:
            self.portal = ExitPortal(settings.GRID_COLS - 3, settings.GRID_ROWS - 3, self.assets)

    def _spawn_wave(self, wave_idx: int) -> None:
        wave_def = self.waves[wave_idx]
        px, py = self.player.rect.centerx, self.player.rect.centery

        valid_points = [
            pt for pt in self.spawn_points
            if math.hypot(pt[0] - px, pt[1] - py) >= settings.MIN_SPAWN_CLEARANCE
        ]
        if not valid_points:
            valid_points = list(self.spawn_points) or [(settings.SCREEN_WIDTH * 0.72, settings.SCREEN_HEIGHT * 0.55)]

        pt_cursor = 0
        for group in wave_def:
            e_type = group["type"]
            for _ in range(group["count"]):
                base_x, base_y = valid_points[pt_cursor % len(valid_points)]
                pt_cursor += 1
                jx = base_x + random.uniform(-16.0, 16.0)
                jy = base_y + random.uniform(-16.0, 16.0)
                enemy = Enemy(e_type, (jx, jy), self.assets)
                enemy.rect.clamp_ip(self.playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2))
                enemy.x, enemy.y = float(enemy.rect.centerx), float(enemy.rect.centery)
                self.enemies.append(enemy)

        if wave_idx > 0:
            self.callout_text = f"WAVE {wave_idx + 1} / {self.total_waves} INCOMING!"
            self.callout_timer = 1.8

    # -----------------------------------------------------------------------
    # Events & Simulation Update
    # -----------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        """Handle weapon switching, signature abilities, and logical mouse aim."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.mouse_aim_active = False
            elif event.key == pygame.K_q:
                self.player.switch_weapon()
            elif event.key in (pygame.K_e, pygame.K_LSHIFT):
                self.player.trigger_ability(self.abilities, self.solid_rects, self.playfield, self.vfx)
        elif event.type == pygame.MOUSEMOTION:
            if self.playfield.collidepoint(event.pos):
                self.mouse_aim_active = True
                self.mouse_pos = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.playfield.collidepoint(event.pos):
                self.mouse_aim_active = True
                self.mouse_pos = event.pos
            elif event.button == 3:
                self.player.switch_weapon()
        elif event.type == pygame.MOUSEWHEEL:
            self.player.switch_weapon()

    def trigger_shake(self, duration: float = 0.16, intensity: int = 5) -> None:
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        """Advance level simulation by dt. Returns 'cleared', 'game_over', or None."""
        if self.hint_timer > 0.0:
            self.hint_timer = max(0.0, self.hint_timer - dt)
        if self.callout_timer > 0.0:
            self.callout_timer = max(0.0, self.callout_timer - dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0.0:
                self.shake_intensity = 0

        mouse_buttons = pygame.mouse.get_pressed()
        mouse_firing = bool(mouse_buttons[0])
        if mouse_pos is not None and self.playfield.collidepoint(mouse_pos):
            if mouse_firing:
                self.mouse_aim_active = True
            if self.mouse_aim_active:
                self.mouse_pos = mouse_pos
        elif mouse_firing:
            mouse_firing = False

        # 1. Traps & Exit Portal
        for trap in self.traps:
            trap.update(dt)
        if self.portal:
            self.portal.update(dt)

        # 2. Player
        self.player.update(
            dt, keys, self.solid_rects, self.playfield,
            self.enemies, self.bullets, self.vfx,
            mouse_pos=self.mouse_pos if self.mouse_aim_active else None,
            mouse_firing=mouse_firing,
        )

        # 3. Active Summons & Meteors (NPA Call, Jett, Mt. Kanlaon)
        ab_shake, _ = self.abilities.update(
            dt, self.enemies, self.solid_rects, self.playfield, self.bullets, self.vfx
        )
        if ab_shake:
            self.trigger_shake(0.12, 3)

        # 4. Floor spike damage
        for trap in self.traps:
            if trap.is_active and self.player.rect.colliderect(trap.damage_rect):
                if self.player.take_damage(1):
                    self.trigger_shake(0.18, 5)

        # 5. Enemies & contact damage
        for enemy in self.enemies:
            enemy.update(dt, self.player, self.solid_rects, self.playfield, self.bullets)
            if not enemy.dying and enemy.alive and self.player.rect.colliderect(enemy.rect):
                if self.player.take_damage(1):
                    self.trigger_shake(0.18, 5)

        # 6. Bullets & hit collisions (supports piercing kunai)
        for bullet in self.bullets:
            hit_wall = bullet.update(dt, self.solid_rects, self.playfield)
            if hit_wall and len(self.vfx) < settings.MAX_ACTIVE_VFX:
                self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                continue
            if not bullet.alive:
                continue

            if bullet.owner == "player":
                for enemy in self.enemies:
                    if not enemy.dying and enemy.alive and bullet.rect.colliderect(enemy.rect):
                        eid = id(enemy)
                        if bullet.pierce and eid in bullet.hit_ids:
                            continue
                        enemy.take_damage(bullet.damage, self.vfx)
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                        if bullet.pierce:
                            bullet.hit_ids.add(eid)
                        else:
                            bullet.alive = False
                            break
            else:
                if bullet.rect.colliderect(self.player.rect):
                    bullet.alive = False
                    if self.player.take_damage(bullet.damage):
                        self.trigger_shake(0.18, 5)
                    if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))

        # 7. Prune finished entities & VFX
        self.enemies = [e for e in self.enemies if e.alive]
        self.bullets = [b for b in self.bullets if b.alive]
        for fx in self.vfx:
            fx.update(dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

        if self.player.lives <= 0:
            return "game_over"

        # 8. Wave progression & Exit Portal activation
        living_enemies = [e for e in self.enemies if not e.dying]
        if not living_enemies and not self.room_cleared:
            if self.current_wave_idx + 1 < self.total_waves:
                if self.wave_delay_timer <= 0.0:
                    self.wave_delay_timer = 0.85
                else:
                    self.wave_delay_timer -= dt
                    if self.wave_delay_timer <= 0.0:
                        self.current_wave_idx += 1
                        self._spawn_wave(self.current_wave_idx)
            else:
                self.room_cleared = True
                if self.portal:
                    self.portal.activate()
                self.assets.play_sfx("portal_open")
                self.callout_text = "SECTOR CLEAR — ENTER PORTAL!"
                self.callout_timer = 4.0

        if self.room_cleared and self.portal and self.player.rect.colliderect(self.portal.trigger_rect):
            return "cleared"

        return None

    # -----------------------------------------------------------------------
    # Rendering (Arena, Entities, VFX, Top HUD & Banners)
    # -----------------------------------------------------------------------
    def _get_shake_offset(self) -> tuple[int, int]:
        if self.shake_timer > 0.0 and self.shake_intensity > 0:
            s = self.shake_intensity
            return (random.randint(-s, s), random.randint(-s, s))
        return (0, 0)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(settings.COLOR_OUTLINE)
        offset = self._get_shake_offset()
        ts = settings.TILE_SIZE

        # 1. Floor tiles
        floor_tiles = self.assets.tiles["floors"]
        for row_idx, floor_row in enumerate(self.floor_grid):
            y = settings.HUD_HEIGHT + row_idx * ts + offset[1]
            for col_idx, variant in enumerate(floor_row):
                x = col_idx * ts + offset[0]
                surface.blit(floor_tiles[variant], (x, y))

        # 2. Floor traps & Exit Portal
        for trap in self.traps:
            trap.draw(surface, offset)
        if self.portal:
            self.portal.draw(surface, offset)

        # 3. Solid walls & cover crates/pillars
        for rect, variant in self.wall_tiles:
            surface.blit(self.assets.tiles["walls"][variant], (rect.x + offset[0], rect.y + offset[1]))
        for rect, cover_kind in self.cover_tiles:
            surface.blit(self.assets.tiles[cover_kind], (rect.x + offset[0], rect.y + offset[1]))

        # 4. Ability ground visuals (Mt. Kanlaon, craters, meteor warnings, wind trails)
        self.abilities.draw_ground(surface, offset)

        # 5. Auto-aim target reticle
        if self.player.locked_target is not None:
            t = self.player.locked_target
            ring_rect = pygame.Rect(0, 0, t.rect.width + 14, 16)
            ring_rect.center = (t.rect.centerx + offset[0], t.rect.bottom + 2 + offset[1])
            pygame.draw.ellipse(surface, settings.COLOR_CYAN, ring_rect, 2)

        # 6. Brute charge telegraphs
        for enemy in self.enemies:
            enemy.draw_telegraph(surface, offset)

        # 7. Y-sorted entities (Player + Allied Summons + Jaredians)
        renderables = [self.player] + self.abilities.get_sortable_entities() + self.enemies
        renderables.sort(key=lambda ent: ent.rect.bottom)
        for ent in renderables:
            ent.draw(surface, offset)

        # 8. Projectiles, Falling Meteors & One-shot VFX
        for bullet in self.bullets:
            bullet.draw(surface, offset)
        self.abilities.draw_air(surface, offset)
        for fx in self.vfx:
            fx.draw(surface, offset)

        # 9. Optional mouse pixel crosshair
        if self.mouse_aim_active and self.playfield.collidepoint(self.mouse_pos):
            draw_pixel_crosshair(surface, self.mouse_pos)

        # 10. Top 64px HUD & Bottom-Left Loadout Plate
        self._draw_hud(surface)
        self.player.draw_loadout_hud(surface)

        # 11. Brief mechanic hint / wave callout banner
        banner_text = ""
        banner_col = settings.COLOR_CYAN
        if self.callout_timer > 0.0 and self.callout_text:
            banner_text = self.callout_text
            banner_col = settings.COLOR_AMBER if self.room_cleared else settings.COLOR_CYAN
        elif self.hint_timer > 0.0:
            banner_text = self.config["mechanic_hint"]
            banner_col = settings.COLOR_WHITE

        if banner_text:
            txt = self.assets.fonts["body"].render(banner_text, True, banner_col)
            box = txt.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.HUD_HEIGHT + 28)).inflate(30, 14)
            draw_beveled_panel(
                surface,
                box,
                fill_color=(18, 22, 36),
                border_color=banner_col,
                highlight_color=settings.COLOR_BEVEL_LIGHT,
                shadow_color=(10, 12, 20),
            )
            surface.blit(txt, txt.get_rect(center=(box.centerx, box.centery - 1)))

    def _draw_hud(self, surface: pygame.Surface) -> None:
        hud_rect = pygame.Rect(0, 0, settings.SCREEN_WIDTH, settings.HUD_HEIGHT)
        pygame.draw.rect(surface, settings.COLOR_HUD_BG, hud_rect)
        pygame.draw.rect(surface, settings.COLOR_WALL_TOP, (0, settings.HUD_HEIGHT - 4, settings.SCREEN_WIDTH, 2))
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, (0, settings.HUD_HEIGHT - 2, settings.SCREEN_WIDTH, 2))

        # Left Plate: Pixel Hearts (crisp 24x24 icons)
        draw_hud_plate(surface, self._hud_left_plate, self.player.char_cfg["accent"])
        heart_full = self.assets.tiles["heart_full"]
        heart_empty = self.assets.tiles["heart_empty"]
        for i in range(self.player.max_lives):
            icon = heart_full if i < self.player.lives else heart_empty
            surface.blit(icon, (self._hud_left_plate.x + 14 + i * 34, self._hud_left_plate.y + 11))

        # Center Plate: Chamber Name + Wave Badge
        center_border = settings.COLOR_CYAN if self.room_cleared else settings.COLOR_WALL_TOP
        draw_hud_plate(surface, self._hud_center_plate, center_border)
        title_str = f"LV {self.level_num} — {self.config['name'].upper()}"
        title_surf = self.assets.fonts["hud"].render(title_str, True, settings.COLOR_WHITE)
        surface.blit(title_surf, (self._hud_center_plate.x + 14, self._hud_center_plate.y + 13))

        if self.room_cleared:
            badge_str, badge_col, badge_bg = "PORTAL OPEN", settings.COLOR_CYAN, (16, 42, 54)
        else:
            badge_str, badge_col, badge_bg = f"WAVE {self.current_wave_idx + 1}/{self.total_waves}", settings.COLOR_AMBER, (36, 30, 22)
        badge_txt = self.assets.fonts["small"].render(badge_str, True, badge_col)
        badge_rect = pygame.Rect(0, 0, badge_txt.get_width() + 16, 24)
        badge_rect.midright = (self._hud_center_plate.right - 10, self._hud_center_plate.centery - 1)
        pygame.draw.rect(surface, badge_bg, badge_rect)
        pygame.draw.rect(surface, badge_col, badge_rect, 1)
        surface.blit(badge_txt, badge_txt.get_rect(center=badge_rect.center))

        # Right Plate: Hostiles Counter + [ESC] Pause badge
        draw_hud_plate(surface, self._hud_right_plate, settings.COLOR_WALL_TOP)
        remaining = sum(1 for e in self.enemies if not e.dying)
        hostile_col = settings.COLOR_CRIMSON if remaining else settings.COLOR_LIME
        enemy_surf = self.assets.fonts["hud"].render(f"HOSTILES: {remaining}", True, hostile_col)
        surface.blit(enemy_surf, (self._hud_right_plate.x + 14, self._hud_right_plate.y + 13))

        esc_str = "MUTE" if self.assets.muted else "[ESC] PAUSE"
        esc_col = settings.COLOR_AMBER if self.assets.muted else settings.COLOR_TEXT_DIM
        esc_surf = self.assets.fonts["small"].render(esc_str, True, esc_col)
        esc_rect = pygame.Rect(0, 0, esc_surf.get_width() + 14, 24)
        esc_rect.midright = (self._hud_right_plate.right - 10, self._hud_right_plate.centery - 1)
        pygame.draw.rect(surface, (18, 22, 34), esc_rect)
        pygame.draw.rect(surface, settings.COLOR_WALL_TOP, esc_rect, 1)
        surface.blit(esc_surf, esc_surf.get_rect(center=esc_rect.center))


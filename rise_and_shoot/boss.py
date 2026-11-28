"""
Final Boss Fight arena and JaredianGeneral controller for Rise and Shoot.

Reuses Player, Bullet, Enemy, OneShotVFX, and AbilityManager from level.py
(zero duplicated player physics or ability code). Features the beveled top HUD
with pygame.draw.rect Boss Health Bar, 3 HP-threshold phases (100%-66%-33%-0%),
Phase 2 enraged palette swap, Phase 3 white hit-flash, full character weapons
and abilities, and logical mouse aim support.
"""

import math
import random
import pygame

import settings
from level import AbilityManager, Bullet, Enemy, OneShotVFX, Player
from screens import draw_beveled_panel, draw_hud_plate, draw_pixel_crosshair


class JaredianGeneral:
    """3-Phase Final Boss: Tactical Command -> Overclocked Assault -> Desperation Protocol."""

    def __init__(self, spawn_center: tuple[float, float], assets) -> None:
        self.assets = assets
        self.stats = settings.BOSS_STATS

        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = self.stats["hitbox"]
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.max_hp = self.stats["max_hp"]
        self.hp = self.max_hp
        self.phase = 1
        self.alive = True
        self.dying = False

        self.hit_flash_timer = 0.0
        self.phase_pulse_timer = 0.0
        self.attack_timer = 1.2
        self.pattern_toggle = 0
        self.radial_angle_offset = 0.0
        self.stride_dir = 1.0

        self.dash_state = "normal"
        self.dash_timer = 0.0
        self.dash_dir = (0.0, 1.0)
        self.telegraph_end = (self.x, self.y)

        self.animator = assets.create_animator("general_p1")

    @property
    def hp_ratio(self) -> float:
        return max(0.0, self.hp / float(self.max_hp))

    def take_damage(self, amount: int, vfx_out: list[OneShotVFX]) -> bool:
        """Apply damage and check phase thresholds. Returns True if a phase transition occurred."""
        if self.dying or not self.alive:
            return False

        self.hp = max(0, self.hp - amount)
        self.hit_flash_timer = settings.HIT_FLASH_DURATION

        if self.hp <= 0:
            self.dying = True
            self.animator.set_state("death", force_reset=True)
            self.assets.play_sfx("enemy_death")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "defeat", self.assets))
            return True

        ratio = self.hp_ratio
        if self.phase == 1 and ratio <= 0.66:
            self.phase = 2
            self.phase_pulse_timer = 0.55
            prev_facing = self.animator.facing
            self.animator = self.assets.create_animator("general_p2")
            self.animator.facing = prev_facing
            self.assets.play_sfx("boss_phase")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "defeat", self.assets))
            return True

        if self.phase == 2 and ratio <= 0.33:
            self.phase = 3
            self.phase_pulse_timer = 0.65
            self.assets.play_sfx("boss_phase")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "defeat", self.assets))
            return True

        self.assets.play_sfx("enemy_hit")
        return False

    def update(
        self,
        dt: float,
        player: Player,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
        minions_out: list[Enemy],
    ) -> None:
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.phase_pulse_timer > 0.0:
            self.phase_pulse_timer = max(0.0, self.phase_pulse_timer - dt)

        if self.dying:
            self.animator.update(dt)
            if self.animator.finished:
                self.alive = False
            return

        to_px = player.rect.centerx - self.rect.centerx
        self.animator.set_facing(to_px)

        if self.dash_state != "normal":
            self._update_dash(dt, solid_rects, playfield)
            self.animator.update(dt * (1.25 if self.phase == 3 else 1.0))
            return

        speed = (
            self.stats["p1_speed"]
            if self.phase == 1
            else (self.stats["p2_speed"] if self.phase == 2 else self.stats["p3_speed"])
        )
        self.x += self.stride_dir * speed * dt
        min_x = settings.TILE_SIZE * 2.5
        max_x = settings.SCREEN_WIDTH - settings.TILE_SIZE * 2.5
        if self.x <= min_x:
            self.x = min_x
            self.stride_dir = 1.0
        elif self.x >= max_x:
            self.x = max_x
            self.stride_dir = -1.0

        target_y = settings.HUD_HEIGHT + settings.TILE_SIZE * (3.2 if self.phase == 1 else 3.8)
        if abs(self.y - target_y) > 4.0:
            self.y += (1.0 if target_y > self.y else -1.0) * speed * 0.5 * dt

        self.rect.center = (int(round(self.x)), int(round(self.y)))

        self.attack_timer -= dt
        if self.attack_timer <= 0.0 and self.phase_pulse_timer <= 0.0:
            self._execute_attack(player, bullets_out, minions_out)

        if self.animator.state == "attack" and not self.animator.finished:
            pass
        else:
            self.animator.set_state("walk")

        anim_scale = 1.25 if self.phase == 3 else 1.0
        self.animator.update(dt * anim_scale)

    def _update_dash(self, dt: float, solid_rects: list[pygame.Rect], playfield: pygame.Rect) -> None:
        self.dash_timer -= dt
        if self.dash_state == "telegraph":
            self.animator.set_state("attack")
            if self.dash_timer <= 0.0:
                self.dash_state = "dash"
                self.dash_timer = self.stats["dash_duration"]
        elif self.dash_state == "dash":
            self.x += self.dash_dir[0] * self.stats["dash_speed"] * dt
            self.y += self.dash_dir[1] * self.stats["dash_speed"] * dt
            self.rect.center = (int(round(self.x)), int(round(self.y)))
            hit = any(self.rect.colliderect(s) for s in solid_rects)
            self.rect.clamp_ip(playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2))
            self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
            if hit or self.dash_timer <= 0.0:
                self.dash_state = "recover"
                self.dash_timer = self.stats["dash_recovery"]
                self.animator.set_state("idle")
        elif self.dash_state == "recover":
            if self.dash_timer <= 0.0:
                self.dash_state = "normal"
                self.attack_timer = self.stats["p3_cooldown"]

    def _execute_attack(
        self,
        player: Player,
        bullets_out: list[Bullet],
        minions_out: list[Enemy],
    ) -> None:
        self.animator.set_state("attack", force_reset=True)
        cx, cy = float(self.rect.centerx), float(self.rect.centery)
        aim_angle = math.atan2(player.rect.centery - cy, player.rect.centerx - cx)

        if self.phase == 1:
            self._fire_radial(cx, cy, 8, self.stats["p1_bullet_speed"], bullets_out)
            self.assets.play_sfx("enemy_shoot")
            self.radial_angle_offset += math.pi / 8.0
            self.attack_timer = self.stats["p1_cooldown"]

        elif self.phase == 2:
            if self.pattern_toggle % 2 == 0:
                self._fire_spread(cx, cy, aim_angle, 3, 0.24, self.stats["p2_bullet_speed"], bullets_out)
                self.assets.play_sfx("enemy_shoot")
            else:
                living_minions = sum(1 for m in minions_out if m.alive and not m.dying)
                if living_minions == 0:
                    for offset_x in (-96, 96):
                        sx = max(96.0, min(settings.SCREEN_WIDTH - 96.0, cx + offset_x))
                        minions_out.append(Enemy("scout", (sx, cy + 40.0), self.assets))
                    self.assets.play_sfx("portal_open")
                else:
                    self._fire_radial(cx, cy, 6, self.stats["p2_bullet_speed"], bullets_out)
                    self.assets.play_sfx("enemy_shoot")
                    self.radial_angle_offset += math.pi / 6.0
            self.pattern_toggle += 1
            self.attack_timer = self.stats["p2_cooldown"]

        else:
            step = self.pattern_toggle % 3
            if step == 0:
                self._fire_radial(cx, cy, 8, self.stats["p3_bullet_speed"], bullets_out)
                self.assets.play_sfx("enemy_shoot")
                self.radial_angle_offset += math.pi / 10.0
                self.attack_timer = self.stats["p3_cooldown"]
            elif step == 1:
                self._fire_spread(cx, cy, aim_angle, 3, 0.22, self.stats["p3_bullet_speed"], bullets_out)
                self.assets.play_sfx("enemy_shoot")
                self.attack_timer = self.stats["p3_cooldown"]
            else:
                dist = max(1.0, math.hypot(player.rect.centerx - cx, player.rect.centery - cy))
                dx = (player.rect.centerx - cx) / dist
                dy = (player.rect.centery - cy) / dist
                self.dash_state = "telegraph"
                self.dash_timer = self.stats["dash_telegraph"]
                self.dash_dir = (dx, dy)
                self.telegraph_end = (cx + dx * 320.0, cy + dy * 320.0)
            self.pattern_toggle += 1

    def _fire_radial(self, cx: float, cy: float, count: int, speed: float, bullets_out: list[Bullet]) -> None:
        kind = "boss" if self.phase >= 2 else "enemy"
        for i in range(count):
            ang = self.radial_angle_offset + (2.0 * math.pi * i / count)
            bullets_out.append(
                Bullet(cx, cy, math.cos(ang) * speed, math.sin(ang) * speed, "enemy", self.assets, kind=kind)
            )

    def _fire_spread(
        self, cx: float, cy: float, base_angle: float, count: int, step_rad: float, speed: float, bullets_out: list[Bullet]
    ) -> None:
        half = (count - 1) / 2.0
        for i in range(count):
            ang = base_angle + (i - half) * step_rad
            bullets_out.append(
                Bullet(cx, cy, math.cos(ang) * speed, math.sin(ang) * speed, "enemy", self.assets, kind="boss")
            )

    def draw_telegraph(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if self.dying or self.dash_state != "telegraph":
            return
        if int(self.dash_timer * 18.0) % 2 == 0:
            start = (int(self.x) + offset[0], int(self.y) + offset[1])
            end = (int(self.telegraph_end[0]) + offset[0], int(self.telegraph_end[1]) + offset[1])
            pygame.draw.line(surface, settings.COLOR_AMBER, start, end, 5)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        shadow = self.assets.shadows["large"]
        s_rect = shadow.get_rect(center=(self.rect.centerx + offset[0], self.rect.bottom + offset[1]))
        surface.blit(shadow, s_rect)

        flash = (self.hit_flash_timer > 0.0) or (
            self.phase_pulse_timer > 0.0 and int(self.phase_pulse_timer * 20.0) % 2 == 0
        )
        img = self.animator.get_image(flash=flash)
        draw_rect = img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 6 + offset[1]))
        surface.blit(img, draw_rect)


class BossFight:
    """Final Boss Chamber controller reusing Player, Bullet, and AbilityManager from level.py."""

    def __init__(self, assets, char_id: str = settings.DEFAULT_CHARACTER) -> None:
        self.assets = assets
        self.char_id = char_id
        self.playfield = pygame.Rect(
            0,
            settings.HUD_HEIGHT,
            settings.SCREEN_WIDTH,
            settings.SCREEN_HEIGHT - settings.HUD_HEIGHT,
        )

        self.wall_tiles: list[tuple[pygame.Rect, int]] = []
        self.cover_tiles: list[pygame.Rect] = []
        self.solid_rects: list[pygame.Rect] = []
        player_spawn = (settings.SCREEN_WIDTH / 2.0, settings.HUD_HEIGHT + settings.TILE_SIZE * 9.5)

        ts = settings.TILE_SIZE
        for r_idx, row_str in enumerate(settings.BOSS_ARENA_GRID):
            for c_idx, ch in enumerate(row_str):
                rect = pygame.Rect(c_idx * ts, settings.HUD_HEIGHT + r_idx * ts, ts, ts)
                if ch == "#":
                    self.wall_tiles.append((rect, 2 if (c_idx + r_idx) % 4 == 0 else 0))
                    self.solid_rects.append(rect)
                elif ch == "C":
                    self.cover_tiles.append(rect)
                    self.solid_rects.append(rect)
                elif ch == "P":
                    player_spawn = (float(rect.centerx), float(rect.centery))

        self.player = Player(player_spawn, assets, char_id=char_id)
        self.abilities = AbilityManager(assets)
        self.boss = JaredianGeneral((settings.SCREEN_WIDTH / 2.0, settings.HUD_HEIGHT + ts * 3.2), assets)
        self.minions: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.vfx: list[OneShotVFX] = []

        self.victory_delay = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0
        self.callout_text = "FINAL ENCOUNTER: JAREDIAN GENERAL"
        self.callout_timer = 2.6
        self.mouse_aim_active = False
        self.mouse_pos = (settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2)

        self._hud_left_plate = pygame.Rect(10, 8, 192, 46)
        self._hud_center_plate = pygame.Rect(216, 6, 562, 50)
        self._hud_right_plate = pygame.Rect(792, 8, 158, 46)

    def handle_event(self, event: pygame.event.Event) -> None:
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

    def trigger_shake(self, duration: float = 0.2, intensity: int = 6) -> None:
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _on_boss_phase_change(self) -> None:
        self.trigger_shake(0.32, 7)
        if self.boss.hp > 0:
            self.callout_text = f"JAREDIAN GENERAL — PHASE {self.boss.phase}!"
            self.callout_timer = 2.0

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        if self.callout_timer > 0.0:
            self.callout_timer = max(0.0, self.callout_timer - dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0.0:
                self.shake_intensity = 0

        if not self.boss.alive:
            self.victory_delay += dt
            for fx in self.vfx:
                fx.update(dt)
            self.vfx = [fx for fx in self.vfx if fx.alive]
            if self.victory_delay >= 1.0:
                return "victory"
            return None

        mouse_buttons = pygame.mouse.get_pressed()
        mouse_firing = bool(mouse_buttons[0])
        if mouse_pos is not None and self.playfield.collidepoint(mouse_pos):
            if mouse_firing:
                self.mouse_aim_active = True
            if self.mouse_aim_active:
                self.mouse_pos = mouse_pos
        elif mouse_firing:
            mouse_firing = False

        all_targets = [self.boss] + self.minions
        if self.player.update(
            dt, keys, self.solid_rects, self.playfield,
            all_targets, self.bullets, self.vfx,
            mouse_pos=self.mouse_pos if self.mouse_aim_active else None,
            mouse_firing=mouse_firing,
        ):
            self._on_boss_phase_change()

        # Active summons & meteors
        ab_shake, ab_phase = self.abilities.update(
            dt, all_targets, self.solid_rects, self.playfield, self.bullets, self.vfx
        )
        if ab_shake:
            self.trigger_shake(0.12, 3)
        if ab_phase:
            self._on_boss_phase_change()

        self.boss.update(dt, self.player, self.solid_rects, self.playfield, self.bullets, self.minions)
        if not self.boss.dying and self.player.rect.colliderect(self.boss.rect):
            if self.player.take_damage(1):
                self.trigger_shake(0.18, 5)

        for minion in self.minions:
            minion.update(dt, self.player, self.solid_rects, self.playfield, self.bullets)
            if not minion.dying and minion.alive and self.player.rect.colliderect(minion.rect):
                if self.player.take_damage(1):
                    self.trigger_shake(0.16, 4)

        for bullet in self.bullets:
            hit_wall = bullet.update(dt, self.solid_rects, self.playfield)
            if hit_wall and len(self.vfx) < settings.MAX_ACTIVE_VFX:
                self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                continue
            if not bullet.alive:
                continue

            if bullet.owner == "player":
                if not self.boss.dying and bullet.rect.colliderect(self.boss.rect):
                    bid = id(self.boss)
                    if not (bullet.pierce and bid in bullet.hit_ids):
                        phase_changed = self.boss.take_damage(bullet.damage, self.vfx)
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                        if phase_changed:
                            self._on_boss_phase_change()
                        if bullet.pierce:
                            bullet.hit_ids.add(bid)
                        else:
                            bullet.alive = False
                            continue

                for minion in self.minions:
                    if not minion.dying and minion.alive and bullet.rect.colliderect(minion.rect):
                        mid = id(minion)
                        if bullet.pierce and mid in bullet.hit_ids:
                            continue
                        minion.take_damage(bullet.damage, self.vfx)
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                        if bullet.pierce:
                            bullet.hit_ids.add(mid)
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

        self.minions = [m for m in self.minions if m.alive]
        self.bullets = [b for b in self.bullets if b.alive]
        for fx in self.vfx:
            fx.update(dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

        if self.player.lives <= 0:
            return "game_over"
        return None

    def _get_shake_offset(self) -> tuple[int, int]:
        if self.shake_timer > 0.0 and self.shake_intensity > 0:
            s = self.shake_intensity
            return (random.randint(-s, s), random.randint(-s, s))
        return (0, 0)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(settings.COLOR_OUTLINE)
        offset = self._get_shake_offset()
        ts = settings.TILE_SIZE

        # 1. Command chamber floor
        boss_tile = self.assets.tiles["floor_boss"]
        floor_tiles = self.assets.tiles["floors"]
        for r_idx in range(settings.GRID_ROWS):
            y = settings.HUD_HEIGHT + r_idx * ts + offset[1]
            for c_idx in range(settings.GRID_COLS):
                x = c_idx * ts + offset[0]
                tile = boss_tile if (r_idx in (1, 10) or c_idx in (1, 18)) else floor_tiles[(r_idx + c_idx) % 4]
                surface.blit(tile, (x, y))

        # 2. Walls & corner cover pillars
        for rect, variant in self.wall_tiles:
            surface.blit(self.assets.tiles["walls"][variant], (rect.x + offset[0], rect.y + offset[1]))
        for rect in self.cover_tiles:
            surface.blit(self.assets.tiles["pillar"], (rect.x + offset[0], rect.y + offset[1]))

        # 3. Ability ground visuals (Mt. Kanlaon, craters, meteor warnings, wind trails)
        self.abilities.draw_ground(surface, offset)

        # 4. Auto-aim target reticle
        if self.player.locked_target is not None:
            t = self.player.locked_target
            ring_rect = pygame.Rect(0, 0, t.rect.width + 18, 20)
            ring_rect.center = (t.rect.centerx + offset[0], t.rect.bottom + 2 + offset[1])
            pygame.draw.ellipse(surface, settings.COLOR_CYAN, ring_rect, 2)

        # 5. Boss dash telegraph
        self.boss.draw_telegraph(surface, offset)

        # 6. Y-sorted entities (Player + Summons + Minions + Boss)
        renderables = [self.player] + self.abilities.get_sortable_entities() + self.minions
        if self.boss.alive:
            renderables.append(self.boss)
        renderables.sort(key=lambda ent: ent.rect.bottom)
        for ent in renderables:
            ent.draw(surface, offset)

        # 7. Projectiles, Falling Meteors & VFX
        for bullet in self.bullets:
            bullet.draw(surface, offset)
        self.abilities.draw_air(surface, offset)
        for fx in self.vfx:
            fx.draw(surface, offset)

        # 8. Optional mouse pixel crosshair
        if self.mouse_aim_active and self.playfield.collidepoint(self.mouse_pos):
            draw_pixel_crosshair(surface, self.mouse_pos)

        # 9. Beveled Top Boss HUD & Bottom-Left Loadout Plate
        self._draw_boss_hud(surface)
        self.player.draw_loadout_hud(surface)

        if self.callout_timer > 0.0 and self.callout_text:
            txt = self.assets.fonts["hud"].render(self.callout_text, True, settings.COLOR_AMBER)
            box = txt.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.HUD_HEIGHT + 30)).inflate(30, 14)
            draw_beveled_panel(
                surface,
                box,
                fill_color=(28, 16, 30),
                border_color=settings.COLOR_AMBER,
                highlight_color=(186, 118, 60),
                shadow_color=(14, 8, 16),
            )
            surface.blit(txt, txt.get_rect(center=(box.centerx, box.centery - 1)))

    def _draw_boss_hud(self, surface: pygame.Surface) -> None:
        hud_rect = pygame.Rect(0, 0, settings.SCREEN_WIDTH, settings.HUD_HEIGHT)
        pygame.draw.rect(surface, settings.COLOR_HUD_BG, hud_rect)

        phase_accent = (
            settings.COLOR_CRIMSON
            if self.boss.phase == 1
            else (settings.COLOR_VIOLET if self.boss.phase == 2 else settings.COLOR_AMBER)
        )
        pygame.draw.rect(surface, phase_accent, (0, settings.HUD_HEIGHT - 4, settings.SCREEN_WIDTH, 2))
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, (0, settings.HUD_HEIGHT - 2, settings.SCREEN_WIDTH, 2))

        # Left Plate: Player Hearts (crisp 24x24 icons)
        draw_hud_plate(surface, self._hud_left_plate, self.player.char_cfg["accent"])
        for i in range(self.player.max_lives):
            icon = self.assets.tiles["heart_full"] if i < self.player.lives else self.assets.tiles["heart_empty"]
            surface.blit(icon, (self._hud_left_plate.x + 14 + i * 34, self._hud_left_plate.y + 11))

        # Center Plate: Wide Beveled Boss Health Bar strictly drawn via pygame.draw.rect
        draw_hud_plate(surface, self._hud_center_plate, phase_accent)
        label = self.assets.fonts["small"].render(
            f"JAREDIAN GENERAL — PHASE {self.boss.phase}",
            True,
            settings.COLOR_WHITE,
        )
        surface.blit(label, label.get_rect(center=(self._hud_center_plate.centerx, self._hud_center_plate.y + 12)))

        bar_w, bar_h = 520, 18
        bar_rect = pygame.Rect(0, 0, bar_w, bar_h)
        bar_rect.center = (self._hud_center_plate.centerx, self._hud_center_plate.y + 34)

        pygame.draw.rect(surface, settings.COLOR_OUTLINE, bar_rect.inflate(4, 4))
        pygame.draw.rect(surface, settings.COLOR_BOSS_TROUGH, bar_rect)

        fill_w = int(bar_w * self.boss.hp_ratio)
        if fill_w > 0:
            pygame.draw.rect(surface, phase_accent, (bar_rect.x, bar_rect.y, fill_w, bar_h))
            pygame.draw.rect(surface, settings.COLOR_WHITE, (bar_rect.x, bar_rect.y, fill_w, 2))

        for ratio in (0.33, 0.66):
            nx = bar_rect.x + int(bar_w * ratio)
            pygame.draw.rect(surface, settings.COLOR_OUTLINE, (nx - 1, bar_rect.y, 3, bar_h))

        # Right Plate: Pause / Mute badge
        draw_hud_plate(surface, self._hud_right_plate, settings.COLOR_WALL_TOP)
        esc_str = "MUTED [M]" if self.assets.muted else "[ESC] PAUSE"
        esc_col = settings.COLOR_AMBER if self.assets.muted else settings.COLOR_TEXT_DIM
        esc_surf = self.assets.fonts["small"].render(esc_str, True, esc_col)
        surface.blit(esc_surf, esc_surf.get_rect(center=(self._hud_right_plate.centerx, self._hud_right_plate.centery - 1)))

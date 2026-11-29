"""
Jaredian enemy roster and 3-phase Final Boss entity for Rise and Shoot.

Contains:
- Enemy: Data-driven Jaredian Scout, Trooper, Guard, and Brute AI.
- JaredianGeneral: 3-phase Final Boss (Tactical Command -> Overclocked Assault ->
  Desperation Protocol) with enraged palette shift, minion summoning, and dash telegraphs.
"""

import math
import random
import pygame

from core import settings
from entities.world_objects import Bullet, OneShotVFX


# ---------------------------------------------------------------------------
# Standard Jaredian Enemy (Scout, Trooper, Guard, Brute)
# ---------------------------------------------------------------------------
class Enemy:
    """Data-driven Jaredian enemy supporting Scout, Trooper, Guard, and Brute AI."""

    def __init__(self, enemy_type: str, spawn_center: tuple[float, float], assets) -> None:
        self.enemy_type = enemy_type
        self.stats = settings.ENEMY_STATS[enemy_type]
        self.assets = assets

        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = self.stats["hitbox"]
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.hp = self.stats["hp"]
        self.max_hp = self.stats["hp"]
        self.alive = True
        self.dying = False
        self.hit_flash_timer = 0.0

        self.animator = assets.create_animator(self.stats["sprite_key"])
        self.shadow_key = "medium" if enemy_type == "brute" else "small"

        self.behavior = self.stats["behavior"]
        self.fire_timer = random.uniform(0.5, self.stats.get("fire_cooldown", 1.5))
        self.telegraph_timer = 0.0
        self.pending_shot_angle = 0.0

        self.patrol_dir = random.choice([-1.0, 1.0])
        self.patrol_axis = random.choice(["x", "y"])
        self.patrol_switch_timer = random.uniform(1.4, 2.6)

        self.dash_state = "walk"
        self.dash_timer = random.uniform(0.9, 1.8)
        self.dash_dir = (1.0, 0.0)
        self.telegraph_end = (self.x, self.y)

    def take_damage(self, amount: int, vfx_out: list[OneShotVFX]) -> None:
        if self.dying or not self.alive:
            return
        self.hp -= amount
        self.hit_flash_timer = settings.HIT_FLASH_DURATION
        if self.hp <= 0:
            self.dying = True
            self.animator.set_state("death", force_reset=True)
            self.assets.play_sfx("enemy_death")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "defeat", self.assets))
        else:
            self.assets.play_sfx("enemy_hit")

    def _move_with_collision(
        self,
        dx: float,
        dy: float,
        speed: float,
        dt: float,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
    ) -> bool:
        hit_wall = False
        self.x += dx * speed * dt
        self.rect.centerx = int(round(self.x))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dx > 0:
                    self.rect.right = solid.left
                elif dx < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)
                hit_wall = True

        self.y += dy * speed * dt
        self.rect.centery = int(round(self.y))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dy > 0:
                    self.rect.bottom = solid.top
                elif dy < 0:
                    self.rect.top = solid.bottom
                self.y = float(self.rect.centery)
                hit_wall = True

        self.rect.clamp_ip(playfield)
        self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
        return hit_wall

    def update(
        self,
        dt: float,
        player,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
    ) -> None:
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

        if self.dying:
            self.animator.update(dt)
            if self.animator.finished:
                self.alive = False
            return

        to_px = player.rect.centerx - self.rect.centerx
        to_py = player.rect.centery - self.rect.centery
        dist = math.hypot(to_px, to_py)
        dir_x = (to_px / dist) if dist > 0.001 else 1.0
        dir_y = (to_py / dist) if dist > 0.001 else 0.0
        moving = False

        if self.behavior == "chase":
            self._move_with_collision(dir_x, dir_y, self.stats["speed"], dt, solid_rects, playfield)
            self.animator.set_facing(to_px)
            moving = True

        elif self.behavior == "ranged":
            self.animator.set_facing(to_px)
            if self.telegraph_timer > 0.0:
                self.telegraph_timer -= dt
                self.animator.set_state("attack")
                if self.telegraph_timer <= 0.0:
                    spd = self.stats["bullet_speed"]
                    bullets_out.append(
                        Bullet(
                            self.rect.centerx, self.rect.centery,
                            math.cos(self.pending_shot_angle) * spd,
                            math.sin(self.pending_shot_angle) * spd,
                            "enemy", self.assets,
                        )
                    )
                    self.assets.play_sfx("enemy_shoot")
                    self.fire_timer = self.stats["fire_cooldown"]
            else:
                self.fire_timer -= dt
                if dist > self.stats["preferred_max"]:
                    self._move_with_collision(dir_x, dir_y, self.stats["speed"], dt, solid_rects, playfield)
                    moving = True
                elif dist < self.stats["preferred_min"]:
                    self._move_with_collision(-dir_x, -dir_y, self.stats["speed"] * 0.8, dt, solid_rects, playfield)
                    moving = True

                if self.fire_timer <= 0.0 and dist < 480.0:
                    self.pending_shot_angle = math.atan2(to_py, to_px)
                    self.telegraph_timer = self.stats["telegraph_time"]
                    self.animator.set_state("attack", force_reset=True)

        elif self.behavior == "patrol":
            if dist <= self.stats["detect_range"]:
                self.animator.set_facing(to_px)
                self._move_with_collision(dir_x, dir_y, self.stats["chase_speed"], dt, solid_rects, playfield)
                moving = True
                self.fire_timer -= dt
                if self.fire_timer <= 0.0:
                    ang = math.atan2(to_py, to_px)
                    spd = self.stats["bullet_speed"]
                    bullets_out.append(
                        Bullet(
                            self.rect.centerx, self.rect.centery,
                            math.cos(ang) * spd, math.sin(ang) * spd,
                            "enemy", self.assets,
                        )
                    )
                    self.assets.play_sfx("enemy_shoot")
                    self.fire_timer = self.stats["fire_cooldown"]
                    self.animator.set_state("attack", force_reset=True)
            else:
                self.patrol_switch_timer -= dt
                mdx = self.patrol_dir if self.patrol_axis == "x" else 0.0
                mdy = self.patrol_dir if self.patrol_axis == "y" else 0.0
                hit = self._move_with_collision(mdx, mdy, self.stats["speed"], dt, solid_rects, playfield)
                if mdx != 0.0:
                    self.animator.set_facing(mdx)
                moving = True
                if hit or self.patrol_switch_timer <= 0.0:
                    self.patrol_dir *= -1.0
                    self.patrol_switch_timer = random.uniform(1.4, 2.6)

        elif self.behavior == "charger":
            if self.dash_state == "walk":
                self.animator.set_facing(to_px)
                self._move_with_collision(dir_x, dir_y, self.stats["speed"], dt, solid_rects, playfield)
                moving = True
                self.dash_timer -= dt
                if self.dash_timer <= 0.0 and dist <= self.stats["charge_range"]:
                    self.dash_state = "telegraph"
                    self.dash_timer = self.stats["telegraph_time"]
                    self.dash_dir = (dir_x, dir_y)
                    self.telegraph_end = (self.x + dir_x * 240.0, self.y + dir_y * 240.0)
                    self.animator.set_state("attack", force_reset=True)
            elif self.dash_state == "telegraph":
                self.dash_timer -= dt
                if self.dash_timer <= 0.0:
                    self.dash_state = "dash"
                    self.dash_timer = self.stats["dash_duration"]
            elif self.dash_state == "dash":
                hit = self._move_with_collision(
                    self.dash_dir[0], self.dash_dir[1],
                    self.stats["dash_speed"], dt, solid_rects, playfield,
                )
                moving = True
                self.dash_timer -= dt
                if hit or self.dash_timer <= 0.0:
                    self.dash_state = "walk"
                    self.dash_timer = self.stats["dash_cooldown"]

        if self.animator.state == "attack" and not self.animator.finished:
            pass
        elif moving:
            self.animator.set_state("walk")
        else:
            self.animator.set_state("idle")
        self.animator.update(dt)

    def draw_telegraph(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if self.dying or self.behavior != "charger" or self.dash_state != "telegraph":
            return
        if int(self.dash_timer * 18.0) % 2 == 0:
            start = (int(self.x) + offset[0], int(self.y) + offset[1])
            end = (int(self.telegraph_end[0]) + offset[0], int(self.telegraph_end[1]) + offset[1])
            pygame.draw.line(surface, settings.COLOR_AMBER, start, end, 4)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        shadow = self.assets.shadows[self.shadow_key]
        s_rect = shadow.get_rect(center=(self.rect.centerx + offset[0], self.rect.bottom + offset[1]))
        surface.blit(shadow, s_rect)

        img = self.animator.get_image(flash=(self.hit_flash_timer > 0.0))
        draw_rect = img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 4 + offset[1]))
        surface.blit(img, draw_rect)


# ---------------------------------------------------------------------------
# Final Boss Entity: Jaredian General (3 Phases)
# ---------------------------------------------------------------------------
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
        player,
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

        if not (self.animator.state == "attack" and not self.animator.finished):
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
        player,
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


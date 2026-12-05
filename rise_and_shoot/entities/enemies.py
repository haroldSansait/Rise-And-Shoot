"""
Jaredian enemy roster and 3-phase Final Boss entity for Rise and Shoot.

Contains:
- Enemy: Data-driven Jaredian Scout, Trooper, Guard (2-round burst), and Brute
  (2-Heart charge) AI with Dark Mode stealth-invisibility confusion handling.
- JaredianGeneral: 3-Phase Final Boss (Phase 1 Human Pistol -> Phase 2 Mech
  Missiles -> Phase 3 Overdrive Escalating Assault) + "Groom" Heal & 15s Buff.
"""

import math
import random
import pygame

from core import settings
from core.effects import MotionTrail, draw_contact_shadow
from entities.world_objects import AerialMissileStrike, Bullet, OneShotVFX


# ---------------------------------------------------------------------------
# Standard Jaredian Enemy (Scout, Trooper, Guard, Brute)
# ---------------------------------------------------------------------------
class Enemy:
    """Data-driven Jaredian enemy supporting Scout, Trooper, Guard, and Brute AI."""

    def __init__(
        self,
        enemy_type: str,
        spawn_center: tuple[float, float],
        assets,
        damage_mult: float = 1.0,
    ) -> None:
        self.enemy_type = enemy_type
        self.stats = settings.ENEMY_STATS[enemy_type]
        self.assets = assets

        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = self.stats["hitbox"]
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.hp = float(self.stats["hp"])
        self.max_hp = float(self.stats["hp"])
        # Per-level scaling applies to projectile + contact/charge damage (clean 1-decimal values)
        self.damage = round(float(self.stats.get("damage", 1)) * damage_mult, 1)
        self.contact_base_damage = round(1.0 * damage_mult, 1)
        self.alive = True
        self.dying = False
        self.hit_flash_timer = 0.0
        self.confused = False

        self.animator = assets.create_animator(self.stats["sprite_key"])
        self.shadow_key = "large" if enemy_type == "brute" else "small"
        self.motion_trail = MotionTrail(max_ghosts=5)

        self.behavior = self.stats["behavior"]
        self.fire_timer = random.uniform(0.45, self.stats.get("fire_cooldown", 1.4))
        self.telegraph_timer = 0.0
        self.pending_shot_angle = 0.0
        self.burst_left = 0
        self.burst_timer = 0.0

        self.patrol_dir = random.choice([-1.0, 1.0])
        self.patrol_axis = random.choice(["x", "y"])
        self.patrol_switch_timer = random.uniform(1.2, 2.4)

        self.dash_state = "walk"
        self.dash_timer = random.uniform(0.8, 1.6)
        self.dash_dir = (1.0, 0.0)
        self.telegraph_end = (self.x, self.y)

    @property
    def contact_damage(self) -> float:
        """Brute charges deal the scaled charge damage; standard contact deals scaled 1 Heart."""
        if self.enemy_type == "brute" and self.dash_state == "dash":
            return self.damage
        return self.contact_base_damage

    def take_damage(self, amount: float, vfx_out: list[OneShotVFX]) -> None:
        if self.dying or not self.alive:
            return
        self.hp -= amount
        self.hit_flash_timer = settings.HIT_FLASH_DURATION
        if self.hp <= 0.0:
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

    def _wander_confused(self, dt: float, solid_rects: list[pygame.Rect], playfield: pygame.Rect) -> None:
        """Lose aggro and wander/idle confused when Dale is invisible in Dark Mode."""
        self.confused = True
        self.telegraph_timer = 0.0
        self.burst_left = 0
        if self.dash_state != "walk":
            self.dash_state = "walk"
            self.dash_timer = 1.0

        self.patrol_switch_timer -= dt
        mdx = self.patrol_dir * 0.45 if self.patrol_axis == "x" else 0.0
        mdy = self.patrol_dir * 0.45 if self.patrol_axis == "y" else 0.0
        hit = self._move_with_collision(mdx, mdy, self.stats["speed"], dt, solid_rects, playfield)
        if mdx != 0.0:
            self.animator.set_facing(mdx)
        if hit or self.patrol_switch_timer <= 0.0:
            self.patrol_dir *= -1.0
            self.patrol_axis = "y" if self.patrol_axis == "x" else "x"
            self.patrol_switch_timer = random.uniform(1.0, 2.0)

        self.animator.set_state("walk")
        self.animator.update(dt * 0.7)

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
        self.motion_trail.update(dt)

        if self.dying:
            self.animator.update(dt)
            if self.animator.finished:
                self.alive = False
            return

        # True Stealth Invisibility: enemies lose aggro when player is invisible (Dark Mode)
        if getattr(player, "is_invisible", False):
            self._wander_confused(dt, solid_rects, playfield)
            return
        self.confused = False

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
                            "enemy", self.assets, damage=self.damage,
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

                if self.fire_timer <= 0.0 and dist < 520.0:
                    self.pending_shot_angle = math.atan2(to_py, to_px)
                    self.telegraph_timer = self.stats["telegraph_time"]
                    self.animator.set_state("attack", force_reset=True)

        elif self.behavior == "patrol":
            if self.burst_left > 0:
                self.burst_timer -= dt
                if self.burst_timer <= 0.0:
                    ang = math.atan2(to_py, to_px)
                    spd = self.stats["bullet_speed"]
                    bullets_out.append(
                        Bullet(
                            self.rect.centerx, self.rect.centery,
                            math.cos(ang) * spd, math.sin(ang) * spd,
                            "enemy", self.assets, damage=self.damage,
                        )
                    )
                    self.assets.play_sfx("enemy_shoot")
                    self.burst_left -= 1
                    self.burst_timer = self.stats.get("burst_interval", 0.14)

            if dist <= self.stats["detect_range"]:
                self.animator.set_facing(to_px)
                self._move_with_collision(dir_x, dir_y, self.stats["chase_speed"], dt, solid_rects, playfield)
                moving = True
                self.fire_timer -= dt
                if self.fire_timer <= 0.0 and self.burst_left == 0:
                    ang = math.atan2(to_py, to_px)
                    spd = self.stats["bullet_speed"]
                    bullets_out.append(
                        Bullet(
                            self.rect.centerx, self.rect.centery,
                            math.cos(ang) * spd, math.sin(ang) * spd,
                            "enemy", self.assets, damage=self.damage,
                        )
                    )
                    self.assets.play_sfx("enemy_shoot")
                    self.burst_left = max(0, self.stats.get("burst_count", 2) - 1)
                    self.burst_timer = self.stats.get("burst_interval", 0.14)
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
                    self.telegraph_end = (self.x + dir_x * 260.0, self.y + dir_y * 260.0)
                    self.animator.set_state("attack", force_reset=True)
            elif self.dash_state == "telegraph":
                self.dash_timer -= dt
                if self.dash_timer <= 0.0:
                    self.dash_state = "dash"
                    self.dash_timer = self.stats["dash_duration"]
            elif self.dash_state == "dash":
                self.motion_trail.emit(
                    self.x, self.rect.bottom,
                    self.animator.get_image(),
                    tint=(220, 95, 255),
                    base_alpha=105,
                    max_age=0.22,
                    interval=0.04,
                )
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
        self.motion_trail.draw(surface, offset, y_pad=4)
        shadow = self.assets.shadows[self.shadow_key]
        draw_contact_shadow(
            surface, shadow,
            self.rect.centerx + offset[0],
            self.rect.bottom + offset[1],
        )

        img = self.animator.get_image(flash=(self.hit_flash_timer > 0.0))
        draw_rect = img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 4 + offset[1]))
        surface.blit(img, draw_rect)

        # Tiny '?' confusion badge above head when Dale is invisible in Dark Mode
        if self.confused and not self.dying:
            q_surf = self.assets.fonts["hud"].render("?", True, settings.COLOR_AMBER)
            surface.blit(q_surf, q_surf.get_rect(center=(self.rect.centerx + offset[0], draw_rect.top - 6)))


# ---------------------------------------------------------------------------
# Final Boss Entity: Jaredian General (3-Phase Overhaul + Groom Buff)
# ---------------------------------------------------------------------------
class JaredianGeneral:
    """
    3-Phase Final Boss:
    - Phase 1 (100%..66%): Human Form (jared_human_sheet) with heavy 2-Heart aimed Pistol.
    - Phase 2 (66%..33%): Battle Mech (general_p2, Jared visible in cockpit) with Explosive Missiles.
    - Phase 3 (33%..0%): Overdrive Mech (general_p3) with +35% speed, +40% fire rate, escalating attacks.
    - Signature Ability "Groom": +25 HP heal + 15s buff (+35% move speed, +1 projectile dmg), max 3 casts.
    """

    def __init__(self, spawn_center: tuple[float, float], assets) -> None:
        self.assets = assets
        self.stats = settings.BOSS_STATS

        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = self.stats["hitbox_human"]
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.max_hp = float(self.stats["max_hp"])
        self.hp = self.max_hp
        self.phase = 1
        self.pending_phase: int | None = None
        self._triggered_phases: set[int] = set()
        self.invulnerable = False
        self.alive = True
        self.dying = False
        self.confused = False

        self.hit_flash_timer = 0.0
        self.phase_pulse_timer = 0.0
        self.attack_timer = 1.1
        self.pattern_toggle = 0
        self.radial_angle_offset = 0.0
        self.stride_dir = 1.0

        # Phase 1 Pistol aim telegraph
        self.pistol_telegraph_timer = 0.0
        self.pistol_aim_angle = 0.0

        # Mech dash state
        self.dash_state = "normal"
        self.dash_timer = 0.0
        self.dash_dir = (0.0, 1.0)
        self.telegraph_end = (self.x, self.y)

        # Signature Ability: "Groom" (Heal + 15s DMG/SPD Buff)
        self.groom_cooldown = 10.0  # Ready once fight ramps up
        self.groom_timer = 0.0
        self.groom_casts = 0
        self.groom_anim_timer = 0.0
        self.groom_just_triggered = False

        # Outbound queues consumed by BossFight scene controller
        self.pending_aerial_strikes: list[AerialMissileStrike] = []
        self.pending_minion_spawns: list[tuple[str, float, float]] = []

        # Multi-pulse circular energy orb barrage state (Phases 2 & 3)
        self.orb_barrage_remaining = 0
        self.orb_barrage_timer = 0.0
        self.orb_barrage_count = 13
        self.orb_barrage_interval = 0.22
        self.orb_barrage_speed = 295.0

        self.animator = assets.create_animator("jared_human", default_state="idle")
        self.motion_trail = MotionTrail(max_ghosts=6)

    @property
    def hp_ratio(self) -> float:
        return max(0.0, self.hp / float(self.max_hp))

    @property
    def is_groom_buffed(self) -> bool:
        return self.groom_timer > 0.0

    def _bonus_dmg(self) -> int:
        return int(self.stats["groom_bonus_dmg"]) if self.is_groom_buffed else 0

    def _speed_mult(self) -> float:
        return float(self.stats["groom_speed_mult"]) if self.is_groom_buffed else 1.0

    def _upgrade_hitbox(self, size: tuple[int, int]) -> None:
        center = self.rect.center
        self.rect = pygame.Rect(0, 0, size[0], size[1])
        self.rect.center = center

    def apply_pending_phase_visuals(self, vfx_out: list[OneShotVFX]) -> int | None:
        """Commit deferred phase visuals/hitbox right at the peak flash of PHASE_TRANSITION."""
        target = self.pending_phase
        if target is None:
            return None
        self.pending_phase = None
        self.phase = target
        prev_facing = self.animator.facing
        if target == 2:
            self.phase_pulse_timer = 0.65
            self.animator = self.assets.create_animator("general_p2", default_state="idle")
            self.animator.facing = prev_facing
            self._upgrade_hitbox(self.stats["hitbox_mech"])
            self.assets.play_sfx("boss_phase")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "defeat", self.assets))
        elif target == 3:
            self.phase_pulse_timer = 0.70
            self.animator = self.assets.create_animator("general_p3", default_state="idle")
            self.animator.facing = prev_facing
            self._upgrade_hitbox(self.stats["hitbox_mech"])
            self.assets.play_sfx("boss_phase")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "barrel_explode", self.assets))
        return target

    def take_damage(self, amount: float, vfx_out: list[OneShotVFX]) -> bool:
        """Apply damage and check phase thresholds ONCE per boundary. Never reverts after Groom heal."""
        if self.dying or not self.alive or self.invulnerable:
            return False

        self.hp = max(0.0, self.hp - amount)
        self.hit_flash_timer = settings.HIT_FLASH_DURATION

        if self.hp <= 0.0:
            self.pending_phase = None
            self.dying = True
            self.animator.set_state("death", force_reset=True)
            self.assets.play_sfx("barrel_explode")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "barrel_explode", self.assets))
            return True

        ratio = self.hp_ratio
        if self.phase == 1 and ratio <= 0.66 and 2 not in self._triggered_phases:
            self._triggered_phases.add(2)
            self.pending_phase = 2
            self.invulnerable = True
            self.pistol_telegraph_timer = 0.0
            self.orb_barrage_remaining = 0
            self.dash_state = "normal"
            return True

        if self.phase == 2 and ratio <= 0.33 and 3 not in self._triggered_phases:
            self._triggered_phases.add(3)
            self.pending_phase = 3
            self.invulnerable = True
            self.pistol_telegraph_timer = 0.0
            self.orb_barrage_remaining = 0
            self.dash_state = "normal"
            return True

        self.assets.play_sfx("enemy_hit")
        return False

    def _trigger_groom(self) -> None:
        """Execute Boss signature ability 'Groom': +25 HP heal + 15s DMG/SPD buff."""
        self.groom_casts += 1
        self.groom_cooldown = float(self.stats["groom_cooldown"])
        self.groom_timer = float(self.stats["groom_duration"])
        self.groom_anim_timer = 0.55
        self.groom_just_triggered = True
        self.hp = min(self.max_hp, self.hp + float(self.stats["groom_heal"]))
        self.phase_pulse_timer = max(self.phase_pulse_timer, 0.35)
        if self.phase == 1:
            self.animator.set_state("command_groom", force_reset=True)
        else:
            self.animator.set_state("attack", force_reset=True)
        self.assets.play_sfx("boss_groom")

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
        self.motion_trail.update(dt)
        if self.phase_pulse_timer > 0.0:
            self.phase_pulse_timer = max(0.0, self.phase_pulse_timer - dt)
        if self.groom_timer > 0.0:
            self.groom_timer = max(0.0, self.groom_timer - dt)
        if self.groom_anim_timer > 0.0:
            self.groom_anim_timer = max(0.0, self.groom_anim_timer - dt)

        if self.dying:
            self.animator.update(dt)
            if self.animator.finished:
                self.alive = False
            return

        # Ensure expanded hitbox (e.g. Phase 1 -> 2 Mech upgrade) never stays embedded in solids
        self._push_out_of_solids(solid_rects, playfield)

        # Groom cooldown ticks once fight is underway (late P1 or P2/P3)
        if self.groom_casts < int(self.stats["groom_max_casts"]) and (self.hp_ratio <= 0.85 or self.phase >= 2):
            self.groom_cooldown -= dt
            if self.groom_cooldown <= 0.0 and self.dash_state == "normal" and self.pistol_telegraph_timer <= 0.0:
                self._trigger_groom()

        # True Stealth Invisibility: Boss cannot target Dale while Dark Mode is active
        if getattr(player, "is_invisible", False):
            self.confused = True
            if self.pistol_telegraph_timer > 0.0:
                self.pistol_telegraph_timer = 0.0
                self.attack_timer = max(self.attack_timer, float(self.stats["p1_cooldown"]))
            if self.dash_state != "normal":
                self.dash_state = "normal"
                self.attack_timer = max(self.attack_timer, self._get_p3_cooldown())
            min_x = playfield.left + settings.TILE_SIZE * 2.5
            max_x = playfield.right - settings.TILE_SIZE * 2.5
            if self.x <= min_x:
                self.stride_dir = 1.0
            elif self.x >= max_x:
                self.stride_dir = -1.0
            self._move_boss(self.stride_dir, 0.0, 65.0, dt, solid_rects, playfield)
            self.animator.set_facing(self.stride_dir)
            self.animator.set_state("walk")
            self.animator.update(dt * 0.7)
            return
        self.confused = False

        to_px = player.rect.centerx - self.rect.centerx
        to_py = player.rect.centery - self.rect.centery
        self.animator.set_facing(to_px)

        if self.dash_state != "normal":
            self._update_dash(dt, solid_rects, playfield)
            self.animator.update(dt * (1.3 if self.phase == 3 else 1.0))
            return

        # Phase 1 Pistol aim telegraph countdown -> fire heavy 2-Heart plasma bolt!
        if self.pistol_telegraph_timer > 0.0:
            self.pistol_telegraph_timer -= dt
            self.pistol_aim_angle = math.atan2(to_py, to_px)
            self.animator.set_state("pistol_shoot")
            if self.pistol_telegraph_timer <= 0.0:
                spd = self.stats["p1_bullet_speed"]
                dmg = int(self.stats["p1_pistol_damage"]) + self._bonus_dmg()
                bullets_out.append(
                    Bullet(
                        self.rect.centerx, self.rect.centery,
                        math.cos(self.pistol_aim_angle) * spd,
                        math.sin(self.pistol_aim_angle) * spd,
                        "enemy", self.assets, damage=dmg, kind="boss_pistol", rotate_to_vel=True,
                    )
                )
                self.assets.play_sfx("boss_pistol")
                self.attack_timer = self.stats["p1_cooldown"]
            self.animator.update(dt)
            return

        # Movement (P1 uses brisk spacing around player; P2/P3 stride & pressure)
        base_spd = (
            self.stats["p1_speed"]
            if self.phase == 1
            else (self.stats["p2_speed"] if self.phase == 2 else self.stats["p3_speed"])
        )
        speed = base_spd * self._speed_mult()

        if self.phase == 1:
            dist = max(1.0, math.hypot(to_px, to_py))
            dx, dy = to_px / dist, to_py / dist
            if dist > 310.0:
                mx, my = dx, dy
            elif dist < 175.0:
                mx, my = -dx, -dy
            else:
                mx, my = -dy * self.stride_dir, dx * self.stride_dir
            self._move_boss(mx, my, speed, dt, solid_rects, playfield)
        else:
            min_x = playfield.left + settings.TILE_SIZE * 2.5
            max_x = playfield.right - settings.TILE_SIZE * 2.5
            if self.x <= min_x:
                self.stride_dir = 1.0
            elif self.x >= max_x:
                self.stride_dir = -1.0
            target_y = playfield.top + settings.TILE_SIZE * (2.2 if self.phase == 2 else 6.15)
            move_dx = self.stride_dir
            dy_ratio = 0.0
            if self.phase == 2 and self.y < playfield.top + settings.TILE_SIZE * 5.85:
                # If trapped in top-left/top-right side pocket behind Row 2 M / Row 4 C, route down & inward
                if self.x < playfield.left + settings.TILE_SIZE * 4.65:
                    self.stride_dir = 1.0
                    move_dx = 0.55
                    dy_ratio = 0.85
                elif self.x > playfield.right - settings.TILE_SIZE * 4.65:
                    self.stride_dir = -1.0
                    move_dx = -0.55
                    dy_ratio = 0.85
            if dy_ratio == 0.0 and abs(self.y - target_y) > 4.0:
                dy_ratio = 0.55 if target_y > self.y else -0.55
            self._move_boss(move_dx, dy_ratio, speed, dt, solid_rects, playfield)
            if self.phase == 3 or self.is_groom_buffed:
                self.motion_trail.emit(
                    self.x, self.rect.bottom,
                    self.animator.get_image(),
                    tint=(255, 118, 92) if self.phase == 3 else (225, 112, 255),
                    base_alpha=72,
                    max_age=0.18,
                    interval=0.065,
                )

        # Continue active multi-pulse circular energy orb barrage (staggered rotating rings!)
        if self.orb_barrage_remaining > 0:
            self.orb_barrage_timer -= dt
            if self.orb_barrage_timer <= 0.0:
                cx, cy = float(self.rect.centerx), float(self.rect.centery)
                self._fire_radial(cx, cy, self.orb_barrage_count, self.orb_barrage_speed, bullets_out)
                self.assets.play_sfx("enemy_shoot")
                # Offset by half an angle step so consecutive rings weave into a dense dodging pattern
                self.radial_angle_offset += math.pi / float(self.orb_barrage_count)
                self.orb_barrage_remaining -= 1
                self.orb_barrage_timer = self.orb_barrage_interval
                if self.orb_barrage_remaining == 0:
                    # Fair window to reposition & counterattack before the next attack begins
                    self.attack_timer = max(self.attack_timer, float(self.stats["orb_recovery"]))
                self.animator.set_state("attack", force_reset=True)

        self.attack_timer -= dt
        if (
            self.attack_timer <= 0.0
            and self.phase_pulse_timer <= 0.0
            and self.groom_anim_timer <= 0.0
            and self.orb_barrage_remaining == 0
        ):
            self._execute_attack(player, playfield, bullets_out, minions_out)

        if self.groom_anim_timer > 0.0:
            pass
        elif not (self.animator.state in ("attack", "pistol_shoot", "command_groom") and not self.animator.finished):
            self.animator.set_state("walk")

        anim_scale = 1.35 if self.phase == 3 else 1.0
        self.animator.update(dt * anim_scale)

    def _push_out_of_solids(self, solid_rects: list[pygame.Rect], playfield: pygame.Rect) -> bool:
        """Resolve any overlap with solids along the shallowest axis so the boss never embeds."""
        inner = playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
        pushed = False
        for _ in range(4):
            moved = False
            for solid in solid_rects:
                if not self.rect.colliderect(solid):
                    continue
                overlap_left = self.rect.right - solid.left
                overlap_right = solid.right - self.rect.left
                overlap_top = self.rect.bottom - solid.top
                overlap_bottom = solid.bottom - self.rect.top
                min_pen = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
                if min_pen == overlap_left:
                    self.rect.right = solid.left
                elif min_pen == overlap_right:
                    self.rect.left = solid.right
                elif min_pen == overlap_top:
                    self.rect.bottom = solid.top
                else:
                    self.rect.top = solid.bottom
                moved = True
                pushed = True
            self.rect.clamp_ip(inner)
            if not moved:
                break
        if pushed:
            self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
        return pushed

    def _move_boss(
        self,
        dx: float,
        dy: float,
        speed: float,
        dt: float,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
    ) -> None:
        inner = playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
        hit_x_solid: pygame.Rect | None = None
        self.x += dx * speed * dt
        self.rect.centerx = int(round(self.x))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dx > 0:
                    self.rect.right = solid.left
                elif dx < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)
                hit_x_solid = solid

        # Clean corner slide on X graze; head-on hit reverses stride_dir once
        if hit_x_solid is not None:
            v_overlap = min(self.rect.bottom, hit_x_solid.bottom) - max(self.rect.top, hit_x_solid.top)
            if dy == 0.0 and 0 < v_overlap <= 24:
                slide_y = -1.0 if self.rect.centery < hit_x_solid.centery else 1.0
                dy = slide_y * 0.65
            else:
                self.stride_dir *= -1.0

        hit_y_solid: pygame.Rect | None = None
        self.y += dy * speed * dt
        self.rect.centery = int(round(self.y))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dy > 0:
                    self.rect.bottom = solid.top
                elif dy < 0:
                    self.rect.top = solid.bottom
                self.y = float(self.rect.centery)
                hit_y_solid = solid

        # If moving nearly vertically into a flat obstacle (e.g. Row 7 machinery), slide laterally
        if hit_y_solid is not None and abs(dx) < 0.15:
            slide_x = -1.0 if self.rect.centerx < hit_y_solid.centerx else 1.0
            self.x += slide_x * speed * 0.65 * dt
            self.rect.centerx = int(round(self.x))
            for solid in solid_rects:
                if self.rect.colliderect(solid):
                    if slide_x > 0:
                        self.rect.right = solid.left
                    else:
                        self.rect.left = solid.right
                    self.x = float(self.rect.centerx)

        self.rect.clamp_ip(inner)
        self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
        self._push_out_of_solids(solid_rects, playfield)

    def _update_dash(self, dt: float, solid_rects: list[pygame.Rect], playfield: pygame.Rect) -> None:
        self.dash_timer -= dt
        if self.dash_state == "telegraph":
            self.animator.set_state("attack")
            if self.dash_timer <= 0.0:
                self.dash_state = "dash"
                self.dash_timer = self.stats["dash_duration"]
        elif self.dash_state == "dash":
            self.motion_trail.emit(
                self.x, self.rect.bottom,
                self.animator.get_image(),
                tint=(255, 84, 96) if self.phase < 3 else (255, 186, 68),
                base_alpha=125,
                max_age=0.26,
                interval=0.032,
            )
            spd = self.stats["dash_speed"] * self._speed_mult()
            inner = playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
            hit = False

            # Axis-separated collision & push-out so dash stops flush outside solids
            dx_step = self.dash_dir[0] * spd * dt
            self.x += dx_step
            self.rect.centerx = int(round(self.x))
            for solid in solid_rects:
                if self.rect.colliderect(solid):
                    if dx_step > 0:
                        self.rect.right = solid.left
                    elif dx_step < 0:
                        self.rect.left = solid.right
                    self.x = float(self.rect.centerx)
                    hit = True

            dy_step = self.dash_dir[1] * spd * dt
            self.y += dy_step
            self.rect.centery = int(round(self.y))
            for solid in solid_rects:
                if self.rect.colliderect(solid):
                    if dy_step > 0:
                        self.rect.bottom = solid.top
                    elif dy_step < 0:
                        self.rect.top = solid.bottom
                    self.y = float(self.rect.centery)
                    hit = True

            self.rect.clamp_ip(inner)
            self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
            self._push_out_of_solids(solid_rects, playfield)
            if hit or self.dash_timer <= 0.0:
                self.dash_state = "recover"
                self.dash_timer = self.stats["dash_recovery"]
                self.animator.set_state("idle")
        elif self.dash_state == "recover":
            if self.dash_timer <= 0.0:
                self.dash_state = "normal"
                self.attack_timer = self._get_p3_cooldown()

    def _get_p3_cooldown(self) -> float:
        """Dynamic escalating fire rate in Phase 3: shrinks as HP approaches 0%."""
        # hp_ratio goes from 0.33 down to 0.0 -> urgency goes 0.0 -> 1.0
        urgency = max(0.0, min(1.0, (0.33 - self.hp_ratio) / 0.33))
        base = float(self.stats["p3_cooldown_base"])
        minimum = float(self.stats["p3_cooldown_min"])
        return base - (base - minimum) * urgency

    def _start_orb_barrage(self, pulses: int, count: int, interval: float, speed: float, bullets_out: list[Bullet]) -> None:
        """Fire pulse 1 immediately and queue remaining staggered rotating rings."""
        cx, cy = float(self.rect.centerx), float(self.rect.centery)
        self._fire_radial(cx, cy, count, speed, bullets_out)
        self.assets.play_sfx("enemy_shoot")
        self.radial_angle_offset += math.pi / float(count)
        self.orb_barrage_remaining = max(0, pulses - 1)
        self.orb_barrage_timer = interval
        self.orb_barrage_count = count
        self.orb_barrage_interval = interval
        self.orb_barrage_speed = speed

    def _execute_attack(
        self,
        player,
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
        minions_out: list[Enemy],
    ) -> None:
        cx, cy = float(self.rect.centerx), float(self.rect.centery)
        aim_angle = math.atan2(player.rect.centery - cy, player.rect.centerx - cx)

        if self.phase == 1:
            # Phase 1 Human Form: Heavy aimed 2-Heart Pistol shot with 0.45s telegraph
            self.pistol_telegraph_timer = float(self.stats["p1_telegraph"])
            self.pistol_aim_angle = aim_angle
            self.animator.set_state("pistol_shoot", force_reset=True)
            return

        self.animator.set_state("attack", force_reset=True)
        max_minions = int(self.stats["boss_max_minions"])
        active_minions = sum(1 for m in minions_out if m.alive and not m.dying) + len(self.pending_minion_spawns)

        if self.phase == 2:
            step = self.pattern_toggle % 4
            if step == 0:
                # Overwhelming 3-pulse rotating circular energy orb barrage (13 orbs/ring, 0.35s apart)
                self._start_orb_barrage(
                    int(self.stats["p2_orb_pulses"]),
                    int(self.stats["p2_orb_count"]),
                    float(self.stats["p2_orb_interval"]),
                    float(self.stats["p2_bullet_speed"]),
                    bullets_out,
                )
            elif step == 1:
                # Dual direct homing missiles (2 per salvo from left/right shoulder pods, 1.65s fuse)
                self._fire_missiles(cx, cy, aim_angle, 2, bullets_out)
                self.assets.play_sfx("boss_missile")
            elif step == 2:
                # Aerial Sky-Drop Missile Barrage (3 missiles straight UP -> random arena targets!)
                self._launch_aerial_barrage(cx, cy, int(self.stats["aerial_barrage_count_p2"]), playfield)
                self.assets.play_sfx("boss_missile")
            else:
                # Reinforcements: summon 1-2 Scouts & Troopers (or extra orb barrage if capped)
                slots = max(0, max_minions - active_minions)
                if slots > 0:
                    want = min(slots, random.randint(*self.stats["p2_summon_range"]))
                    self._queue_minion_reinforcements(want, ("scout", "trooper"), playfield)
                    self.assets.play_sfx("portal_open")
                else:
                    self._start_orb_barrage(
                        int(self.stats["p2_orb_pulses"]),
                        int(self.stats["p2_orb_count"]),
                        float(self.stats["p2_orb_interval"]),
                        float(self.stats["p2_bullet_speed"]),
                        bullets_out,
                    )
            self.pattern_toggle += 1
            self.attack_timer = self.stats["p2_cooldown"]

        else:
            # Phase 3 Overdrive Mech: Frequent a single 4-pulse orb barrage per cycle (15 orbs/ring, 0.28s apart) + Dual Missiles + Aerial (5) + Minions/Dash
            step = self.pattern_toggle % 5
            if step == 0:
                self._start_orb_barrage(
                    int(self.stats["p3_orb_pulses"]),
                    int(self.stats["p3_orb_count"]),
                    float(self.stats["p3_orb_interval"]),
                    float(self.stats["p3_bullet_speed"]),
                    bullets_out,
                )
                self.attack_timer = self._get_p3_cooldown()
            elif step == 1:
                self._fire_missiles(cx, cy, aim_angle, 2, bullets_out)
                self.assets.play_sfx("boss_missile")
                self.attack_timer = self._get_p3_cooldown()
            elif step == 2:
                self._launch_aerial_barrage(cx, cy, int(self.stats["aerial_barrage_count_p3"]), playfield)
                self.assets.play_sfx("boss_missile")
                self.attack_timer = self._get_p3_cooldown()
            else:
                slots = max(0, max_minions - active_minions)
                if slots > 0:
                    want = min(slots, random.randint(*self.stats["p3_summon_range"]))
                    self._queue_minion_reinforcements(want, ("scout", "trooper", "guard"), playfield)
                    self.assets.play_sfx("portal_open")
                    self.attack_timer = self._get_p3_cooldown()
                else:
                    dist = max(1.0, math.hypot(player.rect.centerx - cx, player.rect.centery - cy))
                    dx = (player.rect.centerx - cx) / dist
                    dy = (player.rect.centery - cy) / dist
                    self.dash_state = "telegraph"
                    self.dash_timer = self.stats["dash_telegraph"]
                    self.dash_dir = (dx, dy)
                    self.telegraph_end = (cx + dx * 340.0, cy + dy * 340.0)
            self.pattern_toggle += 1

    def _launch_aerial_barrage(self, cx: float, cy: float, count: int, playfield: pygame.Rect) -> None:
        """Launch 3-5 missiles straight UP from shoulder pods to rain down on random walkable spots."""
        inner = playfield.inflate(-settings.TILE_SIZE * 4, -settings.TILE_SIZE * 4)
        dmg = int(self.stats["aerial_damage"]) + self._bonus_dmg()
        rad = float(self.stats["aerial_aoe_radius"])
        delay = float(self.stats["aerial_delay"])
        tele = float(self.stats["aerial_telegraph"])
        for i in range(count):
            pod_ox = -30.0 if i % 2 == 0 else 30.0
            tx = random.uniform(inner.left, inner.right)
            ty = random.uniform(inner.top, inner.bottom)
            self.pending_aerial_strikes.append(
                AerialMissileStrike(
                    (cx + pod_ox, cy - 26.0),
                    (tx, ty),
                    dmg,
                    rad,
                    delay + i * 0.08,
                    tele,
                    self.assets,
                )
            )

    def _queue_minion_reinforcements(self, count: int, pool: tuple[str, ...], playfield: pygame.Rect) -> None:
        """Queue Jaredian reinforcements at safe walkable arena coordinates (telegraphed in BossFight)."""
        inner = playfield.inflate(-settings.TILE_SIZE * 4, -settings.TILE_SIZE * 4)
        for i in range(count):
            e_type = pool[i % len(pool)]
            sx = random.uniform(inner.left, inner.right)
            sy = random.uniform(inner.top, inner.bottom)
            self.pending_minion_spawns.append((e_type, sx, sy))

    def _fire_missiles(
        self, cx: float, cy: float, aim_angle: float, count: int, bullets_out: list[Bullet]
    ) -> None:
        spd = float(self.stats["p2_missile_speed"]) * (1.10 if self.phase >= 3 else 1.0)
        dmg = int(self.stats["p2_missile_damage"]) + self._bonus_dmg()
        turn_rate = float(self.stats.get("p2_missile_turn_rate", 1.35))
        max_life = float(self.stats.get("p2_missile_life", 1.60))
        offsets = [(-32.0, -22.0), (32.0, -22.0)] if count >= 2 else [(0.0, -24.0)]
        for idx, (ox, oy) in enumerate(offsets[:count]):
            spread = (-0.28 if idx == 0 else 0.28) if count >= 2 else 0.0
            ang = aim_angle + spread
            bullets_out.append(
                Bullet(
                    cx + ox, cy + oy,
                    math.cos(ang) * spd, math.sin(ang) * spd,
                    "enemy", self.assets,
                    damage=dmg,
                    kind="boss_missile",
                    rotate_to_vel=True,
                    homing=True,
                    homing_turn_rate=turn_rate,
                    max_life=max_life,
                    explosive_radius=64.0,
                )
            )

    def _fire_radial(self, cx: float, cy: float, count: int, speed: float, bullets_out: list[Bullet]) -> None:
        dmg = 1 + self._bonus_dmg()
        for i in range(count):
            ang = self.radial_angle_offset + (2.0 * math.pi * i / count)
            bullets_out.append(
                Bullet(cx, cy, math.cos(ang) * speed, math.sin(ang) * speed, "enemy", self.assets, damage=dmg, kind="boss")
            )

    def _fire_spread(
        self, cx: float, cy: float, base_angle: float, count: int, step_rad: float, speed: float, bullets_out: list[Bullet]
    ) -> None:
        dmg = 1 + self._bonus_dmg()
        half = (count - 1) / 2.0
        for i in range(count):
            ang = base_angle + (i - half) * step_rad
            bullets_out.append(
                Bullet(cx, cy, math.cos(ang) * speed, math.sin(ang) * speed, "enemy", self.assets, damage=dmg, kind="boss")
            )

    def draw_telegraph(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if self.dying:
            return
        # Phase 1 Heavy Pistol laser-sight telegraph
        if self.pistol_telegraph_timer > 0.0:
            if int(self.pistol_telegraph_timer * 20.0) % 2 == 0:
                sx = int(self.x) + offset[0]
                sy = int(self.y) + offset[1]
                ex = sx + int(math.cos(self.pistol_aim_angle) * 340)
                ey = sy + int(math.sin(self.pistol_aim_angle) * 340)
                pygame.draw.line(surface, settings.COLOR_CRIMSON, (sx, sy), (ex, ey), 2)
        # Phase 3 Mech Dash telegraph
        if self.dash_state == "telegraph" and int(self.dash_timer * 18.0) % 2 == 0:
            start = (int(self.x) + offset[0], int(self.y) + offset[1])
            end = (int(self.telegraph_end[0]) + offset[0], int(self.telegraph_end[1]) + offset[1])
            pygame.draw.line(surface, settings.COLOR_AMBER, start, end, 5)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        # Dramatic crimson/gold afterimage smear behind Boss lunges & Phase 3 strides
        self.motion_trail.draw(surface, offset, y_pad=6)

        shadow_key = "medium" if self.phase == 1 else "boss"
        shadow = self.assets.shadows[shadow_key]
        # Footstep grounding pulse: slightly tighter/darker shadow on planted stride frames
        planted = (self.animator.state == "walk" and self.animator.frame_index in (0, 2))
        s_scale = 0.94 if planted else 1.02
        draw_contact_shadow(
            surface, shadow,
            self.rect.centerx + offset[0],
            self.rect.bottom + offset[1] + (2 if self.phase >= 2 else 0),
            scale=s_scale,
        )

        # Pulsing magenta-gold Groom buff aura ring around Jared!
        if self.is_groom_buffed and not self.dying:
            pulse = int(abs(math.sin(self.groom_timer * 8.0)) * 8)
            aura_w = self.rect.width + 26 + pulse
            aura_h = 26 + pulse // 2
            aura = pygame.Rect(0, 0, aura_w, aura_h)
            aura.center = (self.rect.centerx + offset[0], self.rect.bottom + offset[1])
            col = settings.COLOR_VIOLET if int(self.groom_timer * 10.0) % 2 == 0 else settings.COLOR_AMBER
            pygame.draw.ellipse(surface, col, aura, 3)

        flash = (self.hit_flash_timer > 0.0) or (
            self.phase_pulse_timer > 0.0 and int(self.phase_pulse_timer * 20.0) % 2 == 0
        )
        img = self.animator.get_image(flash=flash)
        draw_rect = img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 6 + offset[1]))
        surface.blit(img, draw_rect)

        if self.confused and not self.dying:
            q_surf = self.assets.fonts["heading"].render("?", True, settings.COLOR_AMBER)
            surface.blit(q_surf, q_surf.get_rect(center=(self.rect.centerx + offset[0], draw_rect.top - 10)))

"""
Playable character entity (Harold, MJ, Bai) for Rise and Shoot.

Reused by both Level and BossFight. Handles dt-scaled 8-way movement,
axis-separated collision, 2-slot weapon switching, auto-aim & manual mouse aim,
melee swings with enemy-bullet destruction, and signature ability activation.
"""

import math
import random
import pygame

from core import settings
from core.effects import MotionTrail, draw_contact_shadow
from entities.abilities import AbilityManager
from entities.world_objects import Bullet, OneShotVFX, draw_held_weapon
from ui.widgets import draw_hud_plate


# ---------------------------------------------------------------------------
# Playable Vessel Entity
# ---------------------------------------------------------------------------
class Player:
    """Playable Vessel with 2-slot weapons, melee bullet deflection, and signature ability."""

    def __init__(
        self,
        spawn_center: tuple[float, float],
        assets,
        char_id: str = settings.DEFAULT_CHARACTER,
        starting_hp: float | None = None,
        god_mode: bool = False,
    ) -> None:
        self.assets = assets
        self.char_id = char_id if char_id in settings.CHARACTER_CONFIGS else settings.DEFAULT_CHARACTER
        self.char_cfg = settings.CHARACTER_CONFIGS[self.char_id]
        self.god_mode = bool(god_mode)

        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = settings.PLAYER_HITBOX_SIZE
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.max_hp = int(self.char_cfg.get("max_hp", settings.PLAYER_MAX_LIVES))
        if starting_hp is not None:
            self.hp = max(1.0, min(float(self.max_hp), float(starting_hp)))
        else:
            self.hp = float(self.max_hp)
        self.max_shield = int(self.char_cfg.get("max_shield", 5))
        self.shield = float(self.max_shield)  # Always starts full each level; does not regen mid-level
        self.speed = float(self.char_cfg.get("speed", settings.PLAYER_SPEED))
        self.invuln_timer = 0.0
        self.hit_flash_timer = 0.0

        # Two-slot Weapon System
        self.weapon_keys = list(self.char_cfg["weapons"])
        self.weapon_slot = 0
        self.fire_cooldown = 0.0
        self.attack_anim_timer = 0.0
        self.muzzle_flash_timer = 0.0
        self.recoil_offset = 0.0

        # Burst-fire state (for Bai's Bisaya Gun M16)
        self.burst_remaining = 0
        self.burst_timer = 0.0

        # Active Ability state
        self.ability_key = self.char_cfg["ability"]
        self.ability_cfg = settings.ABILITY_CONFIGS[self.ability_key]
        self.ability_cooldown = 0.0
        self.ability_active_timer = 0.0
        self.ability_anim_timer = 0.0

        # MJ's Jett self-empowerment state (3 wind dashes + orbiting kunai indicators)
        self.jett_dash_charges = 0
        self.jett_dash_timer = 0.0
        self.jett_dash_lock = 0.0
        self.jett_dash_dir = (1.0, 0.0)
        self.jett_afterimages: list[list] = []  # Legacy list kept for compatibility
        self.jett_afterimage_timer = 0.0
        self.jett_aura_angle = 0.0
        self.motion_trail = MotionTrail(max_ghosts=6)

        self.move_dir = (0.0, 0.0)
        self.last_aim_dir = (1.0, 0.0)
        self.aim_angle = 0.0
        self.locked_target = None

        self.animator = assets.create_animator(self.char_id, default_state="idle")

    @property
    def active_weapon_key(self) -> str:
        return self.weapon_keys[self.weapon_slot]

    @property
    def active_weapon(self) -> dict:
        return settings.WEAPON_CONFIGS[self.active_weapon_key]

    @property
    def secondary_weapon_key(self) -> str:
        return self.weapon_keys[1 - self.weapon_slot]

    @property
    def is_invisible(self) -> bool:
        """True while Dale's Dark Mode stealth cloak is active."""
        return self.ability_key == "dark_mode" and self.ability_active_timer > 0.0

    @property
    def is_jett_active(self) -> bool:
        """True while MJ's Jett self-empowerment state is active."""
        return self.ability_key == "jett" and self.ability_active_timer > 0.0

    @property
    def damage_multiplier(self) -> float:
        """Return active weapon damage multiplier (+10% during Dale's Dark Mode)."""
        if self.is_invisible:
            return float(self.ability_cfg.get("dmg_mult", 1.10))
        return 1.0

    @property
    def lives(self) -> int:
        return int(math.ceil(self.hp))

    @property
    def max_lives(self) -> int:
        return self.max_hp

    def heal(self, amount: int = settings.MEDKIT_HEAL_AMOUNT) -> bool:
        """Restore HP up to max_hp (crate medkit = +2 HP). Returns True if healed."""
        if self.hp >= self.max_hp or self.hp <= 0.0:
            return False
        self.hp = min(float(self.max_hp), self.hp + float(amount))
        self.assets.play_sfx("ui_select")
        return True

    # -----------------------------------------------------------------------
    # Weapons, Abilities & Damage
    # -----------------------------------------------------------------------
    def switch_weapon(self) -> None:
        """Toggle between Slot 1 and Slot 2 weapon cleanly."""
        self.weapon_slot = 1 - self.weapon_slot
        self.burst_remaining = 0
        self.fire_cooldown = min(self.fire_cooldown, 0.08)
        self.assets.play_sfx("weapon_switch")

    def trigger_ability(
        self,
        abilities: AbilityManager,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        vfx_out: list[OneShotVFX],
    ) -> bool:
        """Activate Harold's Reinforcements, MJ's Jett, Bai's Kanlaon, or Dale's Dark Mode."""
        if self.ability_cooldown > 0.0 or self.lives <= 0:
            return False

        self.ability_cooldown = self.ability_cfg["cooldown"]
        self.ability_active_timer = self.ability_cfg["duration"]
        self.ability_anim_timer = 0.28
        self.animator.set_state("ability", force_reset=True)
        self.assets.play_sfx(self.ability_cfg["sfx"])

        if self.ability_key == "npa_call":
            abilities.spawn_npa_call(self, solid_rects, playfield, vfx_out)
        elif self.ability_key == "jett":
            self.jett_dash_charges = int(self.ability_cfg.get("dash_charges", 3))
            self.jett_dash_lock = 0.0
            self.jett_dash_timer = 0.0
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.x, self.y, "deflect", self.assets))
        elif self.ability_key == "kanlaon":
            abilities.spawn_kanlaon(self, playfield, vfx_out)
        elif self.ability_key == "dark_mode":
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.x, self.y, "deflect", self.assets))
        return True

    def trigger_jett_dash(self, vfx_out: list[OneShotVFX]) -> bool:
        """Execute a Wind Dash burst with brief i-frames while MJ's Jett ability is active."""
        if not self.is_jett_active or self.jett_dash_charges <= 0 or self.jett_dash_lock > 0.0 or self.lives <= 0:
            return False

        self.jett_dash_charges -= 1
        self.jett_dash_timer = float(self.ability_cfg.get("dash_duration", 0.14))
        self.jett_dash_lock = float(self.ability_cfg.get("dash_lock", 0.25))
        self.invuln_timer = max(self.invuln_timer, float(self.ability_cfg.get("dash_invuln", 0.20)))
        if self.move_dir != (0.0, 0.0):
            self.jett_dash_dir = self.move_dir
        else:
            self.jett_dash_dir = (math.cos(self.aim_angle), math.sin(self.aim_angle))
        self.jett_afterimage_timer = 0.0
        self.assets.play_sfx(self.ability_cfg["sfx"])
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(self.x, self.y, "deflect", self.assets))
        return True

    def find_auto_aim_target(self, targets: list) -> object | None:
        """Soul Knight auto-aim: nearest living target inside AUTO_AIM_RANGE."""
        best_target = None
        best_dist = settings.AUTO_AIM_RANGE
        px, py = self.rect.centerx, self.rect.centery

        for target in targets:
            if not getattr(target, "alive", False) or getattr(target, "dying", False):
                continue
            dist = math.hypot(target.rect.centerx - px, target.rect.centery - py)
            if dist <= best_dist:
                best_dist = dist
                best_target = target
        return best_target

    def take_damage(self, amount: float = 1.0) -> bool:
        """Drain Silver Shield first, then overflow into HP (no mid-level shield regen)."""
        if self.god_mode or self.invuln_timer > 0.0 or self.hp <= 0.0:
            return False
        dmg = float(amount)
        absorbed = min(self.shield, dmg)
        # Round to 2 decimals to strip float drift (e.g. 8.8999999) from 1-decimal damage values
        self.shield = max(0.0, round(self.shield - absorbed, 2))
        overflow = round(dmg - absorbed, 2)
        if overflow > 0.0:
            self.hp = max(0.0, round(self.hp - overflow, 2))
        self.invuln_timer = settings.PLAYER_IFRAME_DURATION
        self.hit_flash_timer = settings.HIT_FLASH_DURATION
        self.animator.set_state("hit", force_reset=True)
        self.assets.play_sfx("player_hurt")
        return True

    # -----------------------------------------------------------------------
    # Update Loop (Movement, Aiming, Weapons, Animation)
    # -----------------------------------------------------------------------
    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        targets: list,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
        mouse_pos: tuple[int, int] | None = None,
        mouse_firing: bool = False,
        allow_attack: bool = True,
    ) -> bool:
        """Update movement, aiming, weapons, and melee. Returns True if a Boss phase shifted."""
        boss_phase_changed = False

        # Timers
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.fire_cooldown > 0.0:
            self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        if self.attack_anim_timer > 0.0:
            self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)
        if self.muzzle_flash_timer > 0.0:
            self.muzzle_flash_timer = max(0.0, self.muzzle_flash_timer - dt)
        if self.recoil_offset > 0.0:
            self.recoil_offset = max(0.0, self.recoil_offset - dt * 28.0)
        if self.ability_cooldown > 0.0:
            self.ability_cooldown = max(0.0, self.ability_cooldown - dt)
        if self.ability_active_timer > 0.0:
            self.ability_active_timer = max(0.0, self.ability_active_timer - dt)
        if self.ability_anim_timer > 0.0:
            self.ability_anim_timer = max(0.0, self.ability_anim_timer - dt)
        if self.jett_dash_lock > 0.0:
            self.jett_dash_lock = max(0.0, self.jett_dash_lock - dt)
        for img_entry in self.jett_afterimages:
            img_entry[3] -= dt
        self.jett_afterimages = [a for a in self.jett_afterimages if a[3] > 0.0]
        self.motion_trail.update(dt)
        if self.is_jett_active:
            self.jett_aura_angle = (self.jett_aura_angle + dt * 4.5) % math.tau
        elif self.jett_dash_charges > 0 or self.jett_dash_timer > 0.0:
            self.jett_dash_charges = 0
            self.jett_dash_timer = 0.0

        # 1. Held-key 8-way input with diagonal normalization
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
            self.move_dir = (dx, dy)
            self.last_aim_dir = (dx, dy)
        else:
            self.move_dir = (0.0, 0.0)

        # 2. Axis-separated movement & wall/crate collision (or Jett Wind Dash burst)
        if self.jett_dash_timer > 0.0:
            dash_dur = max(0.01, float(self.ability_cfg.get("dash_duration", 0.14)))
            dash_spd = float(self.ability_cfg.get("dash_distance", 160.0)) / dash_dur
            step_dt = min(dt, self.jett_dash_timer)
            self.jett_dash_timer = max(0.0, self.jett_dash_timer - dt)
            move_dx, move_dy = self.jett_dash_dir
            move_speed = dash_spd
            self.jett_afterimage_timer -= step_dt
            if self.jett_afterimage_timer <= 0.0:
                self.jett_afterimage_timer = 0.028
                self.motion_trail.emit(
                    self.x, self.rect.bottom,
                    self.animator.get_image(),
                    tint=(95, 245, 255),
                    base_alpha=135,
                    max_age=0.22,
                    interval=0.025,
                    force=True,
                )
        else:
            step_dt = dt
            move_dx, move_dy = dx, dy
            move_speed = self.speed
            # Subtle velocity motion-blur trail during rapid movement or sprint/recoil
            if moving and not self.is_invisible:
                acc = self.char_cfg["accent"]
                trail_tint = (
                    min(255, int(acc[0] * 0.55 + 115)),
                    min(255, int(acc[1] * 0.55 + 115)),
                    min(255, int(acc[2] * 0.55 + 115)),
                )
                self.motion_trail.emit(
                    self.x, self.rect.bottom,
                    self.animator.get_image(),
                    tint=trail_tint,
                    base_alpha=68 if self.speed >= 250.0 else 48,
                    max_age=0.14,
                    interval=0.055 if self.speed >= 250.0 else 0.075,
                )

        self.x += move_dx * move_speed * step_dt
        self.rect.centerx = int(round(self.x))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if move_dx > 0:
                    self.rect.right = solid.left
                elif move_dx < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)

        self.y += move_dy * move_speed * step_dt
        self.rect.centery = int(round(self.y))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if move_dy > 0:
                    self.rect.bottom = solid.top
                elif move_dy < 0:
                    self.rect.top = solid.bottom
                self.y = float(self.rect.centery)

        self.rect.clamp_ip(playfield)
        self.x, self.y = float(self.rect.centerx), float(self.rect.centery)

        # 3. Compute aim angle (Mouse Aim when active, otherwise Auto-Aim or move direction)
        self.locked_target = self.find_auto_aim_target(targets)
        use_mouse_fire = (mouse_firing and mouse_pos is not None and not keys[pygame.K_SPACE])

        if mouse_pos is not None and not keys[pygame.K_SPACE]:
            self.aim_angle = math.atan2(mouse_pos[1] - self.rect.centery, mouse_pos[0] - self.rect.centerx)
            self.animator.set_facing(mouse_pos[0] - self.rect.centerx)
        elif self.locked_target is not None:
            self.aim_angle = math.atan2(
                self.locked_target.rect.centery - self.rect.centery,
                self.locked_target.rect.centerx - self.rect.centerx,
            )
            self.animator.set_facing(self.locked_target.rect.centerx - self.rect.centerx)
        else:
            self.aim_angle = math.atan2(self.last_aim_dir[1], self.last_aim_dir[0])
            if dx != 0.0:
                self.animator.set_facing(dx)

        # 4. Continue queued 3-round burst (Bai's Bisaya Gun) & 5. Primary attack
        if not allow_attack:
            self.burst_remaining = 0
        else:
            if self.burst_remaining > 0:
                self.burst_timer -= dt
                if self.burst_timer <= 0.0:
                    self._spawn_ranged_round(self.active_weapon, self.aim_angle, bullets_out, vfx_out)
                    self.burst_remaining -= 1
                    self.burst_timer = self.active_weapon.get("burst_interval", 0.06)

            if self.fire_cooldown <= 0.0 and self.burst_remaining == 0:
                if keys[pygame.K_SPACE] or use_mouse_fire:
                    manual_pt = mouse_pos if use_mouse_fire else None
                    if self._perform_attack(targets, solid_rects, playfield, bullets_out, vfx_out, manual_pt):
                        boss_phase_changed = True

        # 6. Update animation state cleanly
        if self.animator.state == "hit" and not self.animator.finished:
            pass
        elif self.ability_anim_timer > 0.0:
            self.animator.set_state("ability")
        elif self.attack_anim_timer > 0.0:
            self.animator.set_state("attack")
        elif moving:
            self.animator.set_state("walk")
        else:
            self.animator.set_state("idle")

        self.animator.update(dt)
        return boss_phase_changed

    def _spawn_ranged_round(
        self,
        w_cfg: dict,
        base_angle: float,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
    ) -> None:
        spread = math.radians(w_cfg.get("spread_deg", 0.0))
        ang = base_angle + (random.uniform(-spread, spread) if spread > 0.0 else 0.0)
        spd = w_cfg["bullet_speed"]
        vx = math.cos(ang) * spd
        vy = math.sin(ang) * spd
        mx = self.rect.centerx + math.cos(ang) * 22.0
        my = self.rect.centery + math.sin(ang) * 22.0

        dmg = round(float(w_cfg["damage"]) * self.damage_multiplier, 2)
        bullets_out.append(
            Bullet(
                mx, my, vx, vy, "player", self.assets,
                damage=dmg,
                kind=w_cfg["proj_kind"],
                pierce=w_cfg.get("pierce", False),
                max_pierce=w_cfg.get("max_pierce", 0),
                rotate_to_vel=True,
            )
        )
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(mx, my, "muzzle", self.assets))
        self.assets.play_sfx(w_cfg["sfx"])
        self.muzzle_flash_timer = 0.08
        self.recoil_offset = float(w_cfg.get("recoil", 4.5))
        self.attack_anim_timer = 0.14
        self.animator.set_state("attack", force_reset=True)

    def _spawn_jett_kunai(
        self,
        angle: float,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
    ) -> None:
        """Fire a high-velocity piercing cyan Jett kunai while MJ's Jett ability is active."""
        cfg = self.ability_cfg
        spd = float(cfg.get("kunai_speed", 820.0))
        vx = math.cos(angle) * spd
        vy = math.sin(angle) * spd
        mx = self.rect.centerx + math.cos(angle) * 22.0
        my = self.rect.centery + math.sin(angle) * 22.0

        bullets_out.append(
            Bullet(
                mx, my, vx, vy, "player", self.assets,
                damage=float(cfg.get("kunai_damage", 3.0)),
                kind="jett_kunai",
                pierce=True,
                max_pierce=int(cfg.get("kunai_pierce", 2)),
                rotate_to_vel=True,
            )
        )
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(mx, my, "deflect", self.assets))
        self.assets.play_sfx(cfg["sfx"])
        self.fire_cooldown = float(cfg.get("kunai_cooldown", 0.18))
        self.muzzle_flash_timer = 0.08
        self.recoil_offset = 3.0
        self.attack_anim_timer = 0.12
        self.animator.set_state("attack", force_reset=True)

    def _perform_attack(
        self,
        targets: list,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
        manual_target: tuple[int, int] | None,
    ) -> bool:
        """Fire active weapon or swing melee. Returns True if Boss changed phase."""
        if manual_target is not None:
            angle = math.atan2(manual_target[1] - self.rect.centery, manual_target[0] - self.rect.centerx)
        elif self.locked_target is not None:
            angle = math.atan2(
                self.locked_target.rect.centery - self.rect.centery,
                self.locked_target.rect.centerx - self.rect.centerx,
            )
        else:
            angle = math.atan2(self.last_aim_dir[1], self.last_aim_dir[0])

        self.aim_angle = angle
        w_cfg = self.active_weapon
        w_type = w_cfg["type"]

        # While MJ's Jett ability is active, primary ranged fire throws piercing cyan kunai
        if self.is_jett_active and w_type != "melee":
            self._spawn_jett_kunai(angle, bullets_out, vfx_out)
            return False

        if w_type == "ranged":
            self._spawn_ranged_round(w_cfg, angle, bullets_out, vfx_out)
            self.fire_cooldown = w_cfg["cooldown"]
            return False

        if w_type == "burst":
            self._spawn_ranged_round(w_cfg, angle, bullets_out, vfx_out)
            self.burst_remaining = w_cfg["burst_count"] - 1
            self.burst_timer = w_cfg["burst_interval"]
            self.fire_cooldown = w_cfg["cooldown"]
            return False

        # Melee attack (MJ's Karambit & Bai's Hands Melee)
        self.fire_cooldown = w_cfg["cooldown"]
        self.muzzle_flash_timer = 0.12
        self.attack_anim_timer = 0.18
        self.recoil_offset = -5.0  # forward thrust
        self.animator.set_state("attack", force_reset=True)
        self.assets.play_sfx(w_cfg["sfx"])

        vfx_x = self.rect.centerx + math.cos(angle) * 28.0
        vfx_y = self.rect.centery + math.sin(angle) * 28.0
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(vfx_x, vfx_y, w_cfg["vfx"], self.assets, angle=angle))

        melee_range = w_cfg["range"]
        half_arc = math.radians(w_cfg["arc_deg"] * 0.5)
        knockback = w_cfg.get("knockback", 0.0)
        boss_phase_changed = False

        # 1. Hit enemies & boss inside front cone
        for target in targets:
            if not getattr(target, "alive", False) or getattr(target, "dying", False):
                continue
            dx = target.rect.centerx - self.rect.centerx
            dy = target.rect.centery - self.rect.centery
            dist = math.hypot(dx, dy)
            target_pad = max(target.rect.width, target.rect.height) * 0.45
            if dist <= melee_range + target_pad:
                t_ang = math.atan2(dy, dx)
                diff = abs((t_ang - angle + math.pi) % math.tau - math.pi)
                if diff <= half_arc or dist < 24.0:
                    res = target.take_damage(w_cfg["damage"], vfx_out)
                    if res is True:
                        boss_phase_changed = True
                    if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                        vfx_out.append(OneShotVFX(target.rect.centerx, target.rect.centery, "impact", self.assets))
                    # Apply knockback to regular enemies (Enemy has _move_with_collision)
                    if knockback > 0.0 and hasattr(target, "_move_with_collision") and dist > 0.01:
                        target._move_with_collision(dx / dist, dy / dist, knockback, 0.14, solid_rects, playfield)

        # 2. Destroy incoming enemy bullets caught in the melee arc
        if w_cfg.get("deflects_bullets", False):
            deflected_any = False
            b_range = melee_range + 16.0
            b_half_arc = half_arc + math.radians(15.0)
            for bullet in bullets_out:
                if not bullet.alive or bullet.owner != "enemy":
                    continue
                dx = bullet.x - self.rect.centerx
                dy = bullet.y - self.rect.centery
                dist = math.hypot(dx, dy)
                if dist <= b_range:
                    b_ang = math.atan2(dy, dx)
                    diff = abs((b_ang - angle + math.pi) % math.tau - math.pi)
                    if diff <= b_half_arc or dist < 26.0:
                        bullet.alive = False
                        deflected_any = True
                        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                            vfx_out.append(OneShotVFX(bullet.x, bullet.y, "deflect", self.assets))
            if deflected_any:
                self.assets.play_sfx("bullet_deflect")

        return boss_phase_changed

    # -----------------------------------------------------------------------
    # Rendering (Entity Sprite + Held Weapon + Loadout HUD Plate)
    # -----------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        # Motion blur / velocity afterimage trail behind player (Jett dashes + rapid movement)
        self.motion_trail.draw(surface, offset, y_pad=4)

        stealth = self.is_invisible
        if not stealth:
            shadow = self.assets.shadows["small"]
            stride_scale = 0.94 if (self.animator.state == "walk" and self.animator.frame_index in (1, 3)) else 1.02
            draw_contact_shadow(
                surface, shadow,
                self.rect.centerx + offset[0],
                self.rect.bottom + offset[1],
                scale=stride_scale,
            )
        else:
            # Subtle dark-violet stealth shimmer ring at feet
            shimmer = pygame.Rect(0, 0, 38, 14)
            shimmer.center = (self.rect.centerx + offset[0], self.rect.bottom + offset[1])
            pygame.draw.ellipse(surface, (186, 98, 255), shimmer, 1)

        if self.is_jett_active:
            # Crisp cyan wind aura ring around MJ's feet
            aura = pygame.Rect(0, 0, 42, 16)
            aura.center = (self.rect.centerx + offset[0], self.rect.bottom + offset[1])
            pygame.draw.ellipse(surface, settings.COLOR_CYAN, aura, 2)

        if self.invuln_timer > 0.0 and self.hit_flash_timer <= 0.0 and self.jett_dash_timer <= 0.0:
            if int(self.invuln_timer / settings.PLAYER_BLINK_INTERVAL) % 2 == 0:
                return

        img = self.animator.get_image(flash=(self.hit_flash_timer > 0.0), stealth=stealth)
        draw_rect = img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 4 + offset[1]))
        surface.blit(img, draw_rect)

        # Render equipped held weapon rotated toward aim angle
        draw_held_weapon(
            surface,
            self.assets,
            self.active_weapon_key,
            (self.rect.centerx, self.rect.centery),
            self.aim_angle,
            firing=(self.muzzle_flash_timer > 0.0),
            offset=offset,
            recoil=self.recoil_offset,
            stealth=stealth,
        )

        # Orbiting mini cyan kunai dagger halo above MJ while Jett ability is active
        if self.is_jett_active:
            kunai_img = getattr(self.assets, "jett_kunai_mini", None)
            if kunai_img is not None:
                cx = self.rect.centerx + offset[0]
                cy = self.rect.top - 10 + offset[1]
                for i in range(3):
                    ang = self.jett_aura_angle + i * (math.tau / 3.0)
                    kx = cx + math.cos(ang) * 16.0
                    ky = cy + math.sin(ang) * 5.0
                    surface.blit(kunai_img, kunai_img.get_rect(center=(int(kx), int(ky))))

    def draw_loadout_hud(self, surface: pygame.Surface) -> None:
        """Compact bottom-left beveled plate showing active/secondary weapon & ability cooldown gauge."""
        plate = pygame.Rect(12, settings.SCREEN_HEIGHT - 60, 398, 48)
        accent = self.char_cfg["accent"]
        draw_hud_plate(surface, plate, accent)

        # Left Half: Active Weapon Icon + Name + [Q/RMB] Secondary preview
        w_icon = self.assets.weapons[self.active_weapon_key]["icon"]
        icon_box = pygame.Rect(plate.x + 8, plate.y + 8, 44, 30)
        pygame.draw.rect(surface, (16, 20, 34), icon_box)
        pygame.draw.rect(surface, accent, icon_box, 1)
        surface.blit(w_icon, w_icon.get_rect(center=icon_box.center))

        w_name = self.assets.fonts["small"].render(self.active_weapon["name"].upper(), True, settings.COLOR_WHITE)
        sec_name = settings.WEAPON_CONFIGS[self.secondary_weapon_key]["name"]
        sec_txt = self.assets.fonts["small"].render(f"[Q/RMB] {sec_name}", True, settings.COLOR_TEXT_DIM)
        surface.blit(w_name, (icon_box.right + 8, plate.y + 7))
        surface.blit(sec_txt, (icon_box.right + 8, plate.y + 25))

        # Divider
        div_x = plate.x + 206
        pygame.draw.line(surface, settings.COLOR_WALL_TOP, (div_x, plate.y + 6), (div_x, plate.bottom - 8), 2)

        # Right Half: Signature Ability [E/SHIFT] + Cooldown Gauge Bar
        ab_name = self.ability_cfg["name"].upper()
        ready = (self.ability_cooldown <= 0.0)
        active = (self.ability_active_timer > 0.0)
        if active:
            if self.ability_key == "jett":
                status_str = f"[SHIFT] DASH x{self.jett_dash_charges}"
            else:
                status_str = f"[E] {ab_name}: ACTIVE"
            bar_col = settings.COLOR_LIME
            ratio = self.ability_active_timer / max(0.01, self.ability_cfg["duration"])
        elif ready:
            status_str = f"[E] {ab_name}: READY!"
            bar_col = accent
            ratio = 1.0
        else:
            status_str = f"[E] {ab_name}: {self.ability_cooldown:.1f}s"
            bar_col = settings.COLOR_WALL_TOP
            ratio = 1.0 - (self.ability_cooldown / max(0.01, self.ability_cfg["cooldown"]))

        ab_surf = self.assets.fonts["small"].render(status_str, True, bar_col if (ready or active) else settings.COLOR_TEXT_DIM)
        surface.blit(ab_surf, (div_x + 10, plate.y + 7))

        bar_rect = pygame.Rect(div_x + 10, plate.y + 27, plate.right - div_x - 20, 12)
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, bar_rect.inflate(2, 2))
        pygame.draw.rect(surface, (16, 20, 32), bar_rect)
        fill_w = int(bar_rect.w * max(0.0, min(1.0, ratio)))
        if fill_w > 0:
            pygame.draw.rect(surface, bar_col, (bar_rect.x, bar_rect.y, fill_w, bar_rect.h))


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
    ) -> None:
        self.assets = assets
        self.char_id = char_id if char_id in settings.CHARACTER_CONFIGS else settings.DEFAULT_CHARACTER
        self.char_cfg = settings.CHARACTER_CONFIGS[self.char_id]

        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = settings.PLAYER_HITBOX_SIZE
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.max_hp = int(self.char_cfg.get("max_hp", settings.PLAYER_MAX_LIVES))
        self.hp = float(self.max_hp)
        self.max_shield = int(self.char_cfg.get("max_shield", 5))
        self.shield = float(self.max_shield)
        self.speed = float(self.char_cfg.get("speed", settings.PLAYER_SPEED))
        self.shield_regen_delay_timer = 0.0
        self.shield_regen_active = False
        self.shield_pulse_timer = 0.0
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
        """Activate Harold's NPA Call, MJ's Jett, or Bai's Kanlaon if off cooldown."""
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
            abilities.spawn_jett(self, playfield, vfx_out)
        elif self.ability_key == "kanlaon":
            abilities.spawn_kanlaon(self, playfield, vfx_out)
        elif self.ability_key == "dark_mode":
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

    def take_damage(self, amount: int = 1) -> bool:
        """Drain Silver Shield first, then overflow into HP. Resets shield regen delay."""
        if self.invuln_timer > 0.0 or self.hp <= 0.0:
            return False
        self.shield_regen_delay_timer = settings.SHIELD_REGEN_DELAY
        self.shield_regen_active = False
        dmg = float(amount)
        absorbed = min(self.shield, dmg)
        self.shield = max(0.0, self.shield - absorbed)
        overflow = dmg - absorbed
        if overflow > 0.0:
            self.hp = max(0.0, self.hp - overflow)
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

        # Regenerating Silver Shield (starts after 4.0s without taking damage)
        if self.shield < float(self.max_shield) and self.hp > 0.0:
            if self.shield_regen_delay_timer > 0.0:
                self.shield_regen_delay_timer = max(0.0, self.shield_regen_delay_timer - dt)
                self.shield_regen_active = False
            else:
                self.shield = min(float(self.max_shield), self.shield + settings.SHIELD_REGEN_RATE * dt)
                self.shield_regen_active = True
                self.shield_pulse_timer += dt
        else:
            self.shield_regen_active = False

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
            self.last_aim_dir = (dx, dy)

        # 2. Axis-separated movement & wall/crate collision (per-character speed)
        self.x += dx * self.speed * dt
        self.rect.centerx = int(round(self.x))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dx > 0:
                    self.rect.right = solid.left
                elif dx < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)

        self.y += dy * self.speed * dt
        self.rect.centery = int(round(self.y))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dy > 0:
                    self.rect.bottom = solid.top
                elif dy < 0:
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

        # 4. Continue queued 3-round burst (Bai's Bisaya Gun)
        if self.burst_remaining > 0:
            self.burst_timer -= dt
            if self.burst_timer <= 0.0:
                self._spawn_ranged_round(self.active_weapon, self.aim_angle, bullets_out, vfx_out)
                self.burst_remaining -= 1
                self.burst_timer = self.active_weapon.get("burst_interval", 0.06)

        # 5. Trigger primary attack (Space or Left-Click)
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
        stealth = self.is_invisible
        if not stealth:
            shadow = self.assets.shadows["small"]
            s_rect = shadow.get_rect(center=(self.rect.centerx + offset[0], self.rect.bottom + offset[1]))
            surface.blit(shadow, s_rect)
        else:
            # Subtle dark-violet stealth shimmer ring at feet
            shimmer = pygame.Rect(0, 0, 38, 14)
            shimmer.center = (self.rect.centerx + offset[0], self.rect.bottom + offset[1])
            pygame.draw.ellipse(surface, (186, 98, 255), shimmer, 1)

        if self.invuln_timer > 0.0 and self.hit_flash_timer <= 0.0:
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


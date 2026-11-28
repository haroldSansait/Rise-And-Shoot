"""
Single reusable Level engine for Levels 1-5 plus shared gameplay entities
(Player, Enemy, Bullet, FloorTrap, ExitPortal, OneShotVFX).

ZERO copy-pasted level classes: all differences across Levels 1-5 are driven
strictly by settings.LEVEL_CONFIGS[level_num].
Supports primary keyboard controls (WASD/Arrows + Space auto-aim) plus additive
left-click mouse aiming & shooting.
"""

import math
import random
import pygame

import settings
from screens import draw_beveled_panel, draw_hud_plate, draw_pixel_crosshair


# ---------------------------------------------------------------------------
# Shared Visual Effects & Projectiles
# ---------------------------------------------------------------------------
class OneShotVFX:
    """Short animated pixel-art effect (muzzle flash, impact spark, defeat burst)."""

    def __init__(self, x: float, y: float, kind: str, assets) -> None:
        self.x = x
        self.y = y
        self.frames = assets.vfx[kind]["frames"]
        self.fps = assets.vfx[kind]["fps"]
        self.frame_index = 0
        self.timer = 0.0
        self.alive = True

    def update(self, dt: float) -> None:
        self.timer += dt
        frame_dur = 1.0 / self.fps
        while self.timer >= frame_dur:
            self.timer -= frame_dur
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.alive = False
                return

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if not self.alive:
            return
        img = self.frames[self.frame_index]
        rect = img.get_rect(center=(int(self.x) + offset[0], int(self.y) + offset[1]))
        surface.blit(img, rect)


class Bullet:
    """Animated projectile for Player, Jaredian enemies, and Jaredian General."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        owner: str,
        assets,
        damage: int = 1,
        kind: str | None = None,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.owner = owner  # "player" or "enemy"
        self.damage = damage
        self.kind = kind if kind else ("player" if owner == "player" else "enemy")
        self.frames = assets.projectiles[self.kind]
        self.frame_index = 0
        self.anim_timer = 0.0
        self.alive = True
        self.rect = pygame.Rect(0, 0, 12, 12)
        self.rect.center = (int(self.x), int(self.y))

    def update(self, dt: float, solid_rects: list[pygame.Rect], playfield: pygame.Rect) -> bool:
        """Advance bullet by dt. Returns True if it struck a wall/crate (for spark VFX)."""
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))

        self.anim_timer += dt
        if self.anim_timer >= 0.07:
            self.anim_timer -= 0.07
            self.frame_index = (self.frame_index + 1) % len(self.frames)

        if not playfield.colliderect(self.rect):
            self.alive = False
            return False

        for solid in solid_rects:
            if self.rect.colliderect(solid):
                self.alive = False
                return True
        return False

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        img = self.frames[self.frame_index]
        rect = img.get_rect(center=(int(self.x) + offset[0], int(self.y) + offset[1]))
        surface.blit(img, rect)


# ---------------------------------------------------------------------------
# Environment Interactive Objects (Timed Floor Trap & Exit Portal)
# ---------------------------------------------------------------------------
class FloorTrap:
    """Timed floor spike hazard cycling Safe -> Telegraph -> Active via dt."""

    def __init__(self, col: int, row: int, cycle: dict, assets, phase_offset: float = 0.0) -> None:
        self.rect = pygame.Rect(
            col * settings.TILE_SIZE,
            settings.HUD_HEIGHT + row * settings.TILE_SIZE,
            settings.TILE_SIZE,
            settings.TILE_SIZE,
        )
        self.damage_rect = self.rect.inflate(-10, -10)
        self.safe_dur = cycle["safe"]
        self.telegraph_dur = cycle["telegraph"]
        self.active_dur = cycle["active"]
        self.total_dur = self.safe_dur + self.telegraph_dur + self.active_dur
        self.timer = phase_offset % self.total_dur
        self.assets = assets
        self.state = "safe"

    @property
    def is_active(self) -> bool:
        return self.state == "active"

    def update(self, dt: float) -> None:
        self.timer = (self.timer + dt) % self.total_dur
        if self.timer < self.safe_dur:
            self.state = "safe"
        elif self.timer < self.safe_dur + self.telegraph_dur:
            self.state = "telegraph"
        else:
            self.state = "active"

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        pos = (self.rect.x + offset[0], self.rect.y + offset[1])
        if self.state == "safe":
            surface.blit(self.assets.tiles["spike_safe"], pos)
        elif self.state == "telegraph":
            surface.blit(self.assets.tiles["spike_telegraph"], pos)
        else:
            frames = self.assets.tiles["spike_active"]
            idx = int(self.timer * 10.0) % len(frames)
            surface.blit(frames[idx], pos)


class ExitPortal:
    """Chamber exit portal: dormant while enemies remain, swirls cyan/gold on clear."""

    def __init__(self, col: int, row: int, assets) -> None:
        self.rect = pygame.Rect(
            col * settings.TILE_SIZE,
            settings.HUD_HEIGHT + row * settings.TILE_SIZE,
            settings.TILE_SIZE,
            settings.TILE_SIZE,
        )
        self.trigger_rect = self.rect.inflate(-12, -12)
        self.assets = assets
        self.active = False
        self.anim_timer = 0.0
        self.frame_index = 0

    def activate(self) -> None:
        self.active = True

    def update(self, dt: float) -> None:
        if not self.active:
            return
        self.anim_timer += dt
        if self.anim_timer >= 0.12:
            self.anim_timer -= 0.12
            self.frame_index = (self.frame_index + 1) % len(self.assets.tiles["portal_active"])

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        pos = (self.rect.x + offset[0], self.rect.y + offset[1])
        if self.active:
            surface.blit(self.assets.tiles["portal_active"][self.frame_index], pos)
        else:
            surface.blit(self.assets.tiles["portal_dormant"], pos)


# ---------------------------------------------------------------------------
# Playable Hero Defender (Reused by both Level and BossFight)
# ---------------------------------------------------------------------------
class Player:
    """Hero Defender with dt-scaled 8-way movement, cover collisions, i-frames, auto-aim, and optional mouse aim."""

    def __init__(self, spawn_center: tuple[float, float], assets) -> None:
        self.assets = assets
        self.x, self.y = float(spawn_center[0]), float(spawn_center[1])
        w, h = settings.PLAYER_HITBOX_SIZE
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(self.x), int(self.y))

        self.lives = settings.PLAYER_MAX_LIVES
        self.max_lives = settings.PLAYER_MAX_LIVES
        self.invuln_timer = 0.0
        self.hit_flash_timer = 0.0
        self.fire_cooldown = 0.0
        self.attack_anim_timer = 0.0

        self.last_aim_dir = (1.0, 0.0)
        self.locked_target = None

        self.animator = assets.create_animator("hero")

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
        """Subtract hearts if not invulnerable. Returns True if damage was applied."""
        if self.invuln_timer > 0.0 or self.lives <= 0:
            return False
        self.lives = max(0, self.lives - amount)
        self.invuln_timer = settings.PLAYER_IFRAME_DURATION
        self.hit_flash_timer = settings.HIT_FLASH_DURATION
        self.animator.set_state("hit", force_reset=True)
        self.assets.play_sfx("player_hurt")
        return True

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
    ) -> None:
        # Timers
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.fire_cooldown > 0.0:
            self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        if self.attack_anim_timer > 0.0:
            self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)

        # 1. Held-key 8-way input with diagonal normalization via math.hypot
        dx = 0.0
        dy = 0.0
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

        # 2. Axis-separated movement & wall/crate collision (smooth wall-sliding)
        self.x += dx * settings.PLAYER_SPEED * dt
        self.rect.centerx = int(round(self.x))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dx > 0:
                    self.rect.right = solid.left
                elif dx < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)

        self.y += dy * settings.PLAYER_SPEED * dt
        self.rect.centery = int(round(self.y))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if dy > 0:
                    self.rect.bottom = solid.top
                elif dy < 0:
                    self.rect.top = solid.bottom
                self.y = float(self.rect.centery)

        # Safety clamp inside playfield bounds
        self.rect.clamp_ip(playfield)
        self.x, self.y = float(self.rect.centerx), float(self.rect.centery)

        # 3. Auto-Aim (Space) & optional Mouse Aim/Fire (Left Click)
        self.locked_target = self.find_auto_aim_target(targets)
        use_mouse_fire = (mouse_firing and mouse_pos is not None and not keys[pygame.K_SPACE])

        if use_mouse_fire and mouse_pos is not None:
            self.animator.set_facing(mouse_pos[0] - self.rect.centerx)
        elif self.locked_target is not None:
            self.animator.set_facing(self.locked_target.rect.centerx - self.rect.centerx)
        elif dx != 0.0:
            self.animator.set_facing(dx)

        if self.fire_cooldown <= 0.0:
            if keys[pygame.K_SPACE]:
                self._fire_blaster(bullets_out, vfx_out, manual_target=None)
            elif use_mouse_fire and mouse_pos is not None:
                self._fire_blaster(bullets_out, vfx_out, manual_target=mouse_pos)

        # 4. Update animation state cleanly
        if self.animator.state == "hit" and not self.animator.finished:
            pass
        elif self.attack_anim_timer > 0.0:
            self.animator.set_state("attack")
        elif moving:
            self.animator.set_state("walk")
        else:
            self.animator.set_state("idle")

        self.animator.update(dt)

    def _fire_blaster(
        self,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
        manual_target: tuple[int, int] | None = None,
    ) -> None:
        if manual_target is not None:
            angle = math.atan2(manual_target[1] - self.rect.centery, manual_target[0] - self.rect.centerx)
        elif self.locked_target is not None:
            tx, ty = self.locked_target.rect.centerx, self.locked_target.rect.centery
            angle = math.atan2(ty - self.rect.centery, tx - self.rect.centerx)
        else:
            angle = math.atan2(self.last_aim_dir[1], self.last_aim_dir[0])

        vx = math.cos(angle) * settings.PLAYER_BULLET_SPEED
        vy = math.sin(angle) * settings.PLAYER_BULLET_SPEED
        muzzle_x = self.rect.centerx + math.cos(angle) * 20.0
        muzzle_y = self.rect.centery + math.sin(angle) * 20.0 - 2.0

        bullets_out.append(Bullet(muzzle_x, muzzle_y, vx, vy, "player", self.assets, damage=1))
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(muzzle_x, muzzle_y, "muzzle", self.assets))

        self.assets.play_sfx("player_shoot")
        self.fire_cooldown = settings.PLAYER_FIRE_COOLDOWN
        self.attack_anim_timer = 0.16
        self.animator.set_state("attack", force_reset=True)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        shadow = self.assets.shadows["small"]
        s_rect = shadow.get_rect(center=(self.rect.centerx + offset[0], self.rect.bottom + offset[1]))
        surface.blit(shadow, s_rect)

        if self.invuln_timer > 0.0 and self.hit_flash_timer <= 0.0:
            if int(self.invuln_timer / settings.PLAYER_BLINK_INTERVAL) % 2 == 0:
                return

        img = self.animator.get_image(flash=(self.hit_flash_timer > 0.0))
        draw_rect = img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 4 + offset[1]))
        surface.blit(img, draw_rect)


# ---------------------------------------------------------------------------
# Jaredian Enemy Class (Scout, Trooper, Guard, Brute)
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

        # AI timers & state
        self.behavior = self.stats["behavior"]
        self.fire_timer = random.uniform(0.5, self.stats.get("fire_cooldown", 1.5))
        self.telegraph_timer = 0.0
        self.pending_shot_angle = 0.0

        # Guard patrol state
        self.patrol_dir = random.choice([-1.0, 1.0])
        self.patrol_axis = random.choice(["x", "y"])
        self.patrol_switch_timer = random.uniform(1.4, 2.6)

        # Brute charge dash state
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
        """Axis-separated movement returning True if a solid wall/crate was hit."""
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
        player: Player,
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
                    vx = math.cos(self.pending_shot_angle) * spd
                    vy = math.sin(self.pending_shot_angle) * spd
                    bullets_out.append(
                        Bullet(self.rect.centerx, self.rect.centery, vx, vy, "enemy", self.assets)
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
                            self.rect.centerx,
                            self.rect.centery,
                            math.cos(ang) * spd,
                            math.sin(ang) * spd,
                            "enemy",
                            self.assets,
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
                    self.dash_dir[0],
                    self.dash_dir[1],
                    self.stats["dash_speed"],
                    dt,
                    solid_rects,
                    playfield,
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
# Reusable Campaign Level Controller (Drives Levels 1 through 5)
# ---------------------------------------------------------------------------
class Level:
    """Single reusable chamber engine driven by settings.LEVEL_CONFIGS[level_num]."""

    def __init__(self, level_num: int, assets) -> None:
        self.level_num = level_num
        self.config = settings.LEVEL_CONFIGS[level_num]
        self.assets = assets

        self.playfield = pygame.Rect(
            0,
            settings.HUD_HEIGHT,
            settings.SCREEN_WIDTH,
            settings.SCREEN_HEIGHT - settings.HUD_HEIGHT,
        )

        # Parsed geometry & interactive tiles
        self.floor_grid: list[list[int]] = []
        self.wall_tiles: list[tuple[pygame.Rect, int]] = []
        self.cover_tiles: list[tuple[pygame.Rect, str]] = []
        self.solid_rects: list[pygame.Rect] = []
        self.traps: list[FloorTrap] = []
        self.portal: ExitPortal | None = None
        self.spawn_points: list[tuple[float, float]] = []
        player_spawn = (settings.TILE_SIZE * 2.5, settings.HUD_HEIGHT + settings.TILE_SIZE * 2.5)

        self._parse_map_grid(player_spawn)

        # Entities & combat pools
        self.player = Player(self._player_spawn, assets)
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.vfx: list[OneShotVFX] = []

        # Wave state
        self.waves = self.config["waves"]
        self.total_waves = len(self.waves)
        self.current_wave_idx = 0
        self.wave_delay_timer = 0.0
        self.room_cleared = False

        # Feedback & additive mouse aim state
        self.hint_timer = settings.HINT_BANNER_DURATION
        self.callout_text = ""
        self.callout_timer = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0
        self.mouse_aim_active = False
        self.mouse_pos = (settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2)

        # Pre-computed HUD plates
        self._hud_left_plate = pygame.Rect(10, 8, 192, 46)
        self._hud_center_plate = pygame.Rect(220, 8, 430, 46)
        self._hud_right_plate = pygame.Rect(668, 8, 282, 46)

        self._spawn_wave(0)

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

    def handle_event(self, event: pygame.event.Event) -> None:
        """Track optional mouse activity cleanly without interfering with keyboard play."""
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            if self.playfield.collidepoint(event.pos):
                self.mouse_aim_active = True
                self.mouse_pos = event.pos
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.mouse_aim_active = False

    def trigger_shake(self, duration: float = 0.16, intensity: int = 5) -> None:
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> str | None:
        """Advance level simulation by dt. Returns 'cleared', 'game_over', or None."""
        if self.hint_timer > 0.0:
            self.hint_timer = max(0.0, self.hint_timer - dt)
        if self.callout_timer > 0.0:
            self.callout_timer = max(0.0, self.callout_timer - dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0.0:
                self.shake_intensity = 0

        # Check optional mouse fire state
        mouse_buttons = pygame.mouse.get_pressed()
        mouse_firing = bool(mouse_buttons[0])
        if mouse_firing:
            pos = pygame.mouse.get_pos()
            if self.playfield.collidepoint(pos):
                self.mouse_aim_active = True
                self.mouse_pos = pos
            else:
                mouse_firing = False

        # 1. Update traps & exit portal
        for trap in self.traps:
            trap.update(dt)
        if self.portal:
            self.portal.update(dt)

        # 2. Update player
        self.player.update(
            dt,
            keys,
            self.solid_rects,
            self.playfield,
            self.enemies,
            self.bullets,
            self.vfx,
            mouse_pos=self.mouse_pos if self.mouse_aim_active else None,
            mouse_firing=mouse_firing,
        )

        # 3. Floor spike damage
        for trap in self.traps:
            if trap.is_active and self.player.rect.colliderect(trap.damage_rect):
                if self.player.take_damage(1):
                    self.trigger_shake(0.18, 5)

        # 4. Enemies & contact damage
        for enemy in self.enemies:
            enemy.update(dt, self.player, self.solid_rects, self.playfield, self.bullets)
            if not enemy.dying and enemy.alive and self.player.rect.colliderect(enemy.rect):
                if self.player.take_damage(1):
                    self.trigger_shake(0.18, 5)

        # 5. Bullets & hit collisions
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
                        enemy.take_damage(bullet.damage, self.vfx)
                        bullet.alive = False
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                        break
            else:
                if bullet.rect.colliderect(self.player.rect):
                    bullet.alive = False
                    if self.player.take_damage(bullet.damage):
                        self.trigger_shake(0.18, 5)
                    if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))

        # 6. Prune finished entities & VFX
        self.enemies = [e for e in self.enemies if e.alive]
        self.bullets = [b for b in self.bullets if b.alive]
        for fx in self.vfx:
            fx.update(dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

        # 7. Check player defeat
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

        # 9. Portal entry completes the level
        if self.room_cleared and self.portal and self.player.rect.colliderect(self.portal.trigger_rect):
            return "cleared"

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

        # 4. Auto-aim lock reticle ellipse under currently targeted Jaredian
        if self.player.locked_target is not None:
            t = self.player.locked_target
            ring_rect = pygame.Rect(0, 0, t.rect.width + 14, 16)
            ring_rect.center = (t.rect.centerx + offset[0], t.rect.bottom + 2 + offset[1])
            pygame.draw.ellipse(surface, settings.COLOR_CYAN, ring_rect, 2)

        # 5. Brute charge telegraphs
        for enemy in self.enemies:
            enemy.draw_telegraph(surface, offset)

        # 6. Y-sorted entities (Player + Jaredians)
        renderables = [self.player] + self.enemies
        renderables.sort(key=lambda ent: ent.rect.bottom)
        for ent in renderables:
            ent.draw(surface, offset)

        # 7. Projectiles & One-shot VFX
        for bullet in self.bullets:
            bullet.draw(surface, offset)
        for fx in self.vfx:
            fx.draw(surface, offset)

        # 8. Optional cyan pixel crosshair when mouse aiming is active
        if self.mouse_aim_active and self.playfield.collidepoint(self.mouse_pos):
            draw_pixel_crosshair(surface, self.mouse_pos)

        # 9. Beveled 64px Top HUD bar (unaffected by screen shake)
        self._draw_hud(surface)

        # 10. Brief mechanic hint / wave callout banner (beveled panel, zero Surface allocs)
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

        # Crisp metallic bottom trim + 2px shadow line separating HUD from playfield
        pygame.draw.rect(surface, settings.COLOR_WALL_TOP, (0, settings.HUD_HEIGHT - 4, settings.SCREEN_WIDTH, 2))
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, (0, settings.HUD_HEIGHT - 2, settings.SCREEN_WIDTH, 2))

        # Left Plate: Pixel Hearts
        draw_hud_plate(surface, self._hud_left_plate, settings.COLOR_WALL_TOP)
        heart_full = self.assets.tiles["heart_full"]
        heart_empty = self.assets.tiles["heart_empty"]
        for i in range(self.player.max_lives):
            icon = heart_full if i < self.player.lives else heart_empty
            surface.blit(icon, (self._hud_left_plate.x + 12 + i * 34, self._hud_left_plate.y + 6))

        # Center Plate: Chamber Name + Wave Badge
        center_border = settings.COLOR_CYAN if self.room_cleared else settings.COLOR_WALL_TOP
        draw_hud_plate(surface, self._hud_center_plate, center_border)
        title_str = f"LV {self.level_num} — {self.config['name'].upper()}"
        title_surf = self.assets.fonts["hud"].render(title_str, True, settings.COLOR_WHITE)
        surface.blit(title_surf, (self._hud_center_plate.x + 14, self._hud_center_plate.y + 13))

        # Wave / Portal badge pill inside right side of center plate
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

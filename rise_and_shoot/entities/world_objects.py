"""
Shared world objects, projectiles, one-shot VFX, and weapon blitting helper
for Rise and Shoot.

Contains OneShotVFX, Bullet, FloorTrap, ExitPortal, and draw_held_weapon.
"""

import math
import pygame

from core import settings
from core.effects import draw_contact_shadow


# ---------------------------------------------------------------------------
# Transient Visual Effects & Projectiles
# ---------------------------------------------------------------------------
class OneShotVFX:
    """Short animated pixel-art effect (muzzle flash, impact, defeat, deflect, slash)."""

    def __init__(
        self,
        x: float,
        y: float,
        kind: str,
        assets,
        angle: float = 0.0,
    ) -> None:
        self.x = x
        self.y = y
        self.frames = assets.vfx[kind]["frames"]
        self.fps = assets.vfx[kind]["fps"]
        self.angle = angle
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
        if abs(self.angle) > 0.001:
            img = pygame.transform.rotate(img, -math.degrees(self.angle))
        rect = img.get_rect(center=(int(self.x) + offset[0], int(self.y) + offset[1]))
        surface.blit(img, rect)


class Bullet:
    """Animated projectile for Player, Allied Summons, Jaredian enemies, and Boss (incl. Missiles)."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        owner: str,
        assets,
        damage: float = 1.0,
        kind: str | None = None,
        pierce: bool = False,
        max_pierce: int = 0,
        rotate_to_vel: bool = False,
        homing: bool = False,
        homing_turn_rate: float = 2.4,
        max_life: float | None = None,
        explosive_radius: float = 0.0,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = float(vx)
        self.vy = float(vy)
        self.speed = math.hypot(self.vx, self.vy)
        if self.speed < 1.0:
            self.vx = 420.0
            self.vy = 0.0
            self.speed = 420.0
        self.owner = owner  # "player" or "enemy"
        self.damage = damage
        self.kind = kind if kind else ("pistol" if owner == "player" else "enemy")
        self.pierce = pierce
        self.max_pierce = max_pierce
        self.rotate_to_vel = rotate_to_vel
        self.homing = homing
        self.homing_turn_rate = homing_turn_rate
        self.explosive_radius = explosive_radius
        self.life = max_life if max_life is not None else (1.6 if homing else 6.0)
        self.angle_deg = -math.degrees(math.atan2(vy, vx))
        self.hit_ids: set[int] = set()

        self.frames = assets.projectiles[self.kind]
        self.frame_index = 0
        self.anim_timer = 0.0
        self.alive = True
        hb = 18 if self.kind in ("jett_kunai", "boss_missile", "boss_pistol") else 12
        self.rect = pygame.Rect(0, 0, hb, hb)
        self.rect.center = (int(self.x), int(self.y))

    def update(
        self,
        dt: float,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        homing_target=None,
    ) -> bool:
        """Advance bullet by dt. Returns True if it struck a wall/cover or expired."""
        self.life -= dt
        if self.life <= 0.0:
            self.alive = False
            return self.explosive_radius > 0.0

        # Gentle missile tracking toward visible player (respects nerfed homing_turn_rate)
        if self.homing and homing_target is not None and not getattr(homing_target, "is_invisible", False):
            desired = math.atan2(homing_target.rect.centery - self.y, homing_target.rect.centerx - self.x)
            current = math.atan2(self.vy, self.vx)
            diff = (desired - current + math.pi) % math.tau - math.pi
            max_turn = self.homing_turn_rate * dt
            new_ang = current + max(-max_turn, min(max_turn, diff))
            self.vx = math.cos(new_ang) * self.speed
            self.vy = math.sin(new_ang) * self.speed
            self.angle_deg = -math.degrees(new_ang)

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

    def register_hit(self, target_id: int) -> None:
        """Record a hit for piercing projectiles and expire once max_pierce is reached."""
        if not self.pierce:
            self.alive = False
            return
        self.hit_ids.add(target_id)
        if self.max_pierce > 0 and len(self.hit_ids) >= self.max_pierce:
            self.alive = False

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        cx = int(self.x) + offset[0]
        cy = int(self.y) + offset[1]

        # Elongated directional motion blur streak behind fast projectiles / kunai / sniper / missiles
        if self.speed >= 520.0 or self.kind in ("sniper", "jett_kunai", "boss_pistol", "boss_missile"):
            inv_s = 1.0 / max(1.0, self.speed)
            nx, ny = self.vx * inv_s, self.vy * inv_s
            streak_len = 26.0 if self.kind in ("sniper", "jett_kunai") else 16.0
            if self.kind in ("jett_kunai",):
                c_outer, c_inner = settings.COLOR_CYAN, settings.COLOR_WHITE
            elif self.kind == "sniper":
                c_outer, c_inner = settings.COLOR_VIOLET, settings.COLOR_WHITE
            elif self.kind in ("boss_pistol", "boss_missile"):
                c_outer, c_inner = settings.COLOR_CRIMSON, settings.COLOR_AMBER
            else:
                c_outer, c_inner = settings.COLOR_AMBER, settings.COLOR_WHITE
            tail_x = int(round(cx - nx * streak_len))
            tail_y = int(round(cy - ny * streak_len))
            mid_x = int(round(cx - nx * (streak_len * 0.55)))
            mid_y = int(round(cy - ny * (streak_len * 0.55)))
            pygame.draw.line(surface, c_outer, (tail_x, tail_y), (cx, cy), 3)
            pygame.draw.line(surface, c_inner, (mid_x, mid_y), (cx, cy), 1)

        img = self.frames[self.frame_index]
        if self.rotate_to_vel:
            img = pygame.transform.rotate(img, self.angle_deg)
        rect = img.get_rect(center=(cx, cy))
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
# Interactive Environmental Props & Pickups (Machinery, Crates, Barrels, Loot)
# ---------------------------------------------------------------------------
class MachineryProp:
    """Solid animated industrial cover prop (power generator, server rack, cooling turbine)."""

    def __init__(self, col: int, row: int, variant: str, assets) -> None:
        ts = settings.TILE_SIZE
        self.rect = pygame.Rect(col * ts, settings.HUD_HEIGHT + row * ts, ts, ts)
        self.assets = assets
        self.frames = assets.dungeon_props["machinery"][variant]
        self.timer = (col * 0.17 + row * 0.23) % 1.0
        self.fps = 6.0 if variant == "turbine" else 4.0

    def update(self, dt: float) -> None:
        self.timer += dt

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        draw_contact_shadow(
            surface, self.assets.shadows["medium"],
            self.rect.centerx + offset[0], self.rect.bottom + offset[1] - 1,
        )
        idx = int(self.timer * self.fps) % len(self.frames)
        surface.blit(self.frames[idx], (self.rect.x + offset[0], self.rect.y + offset[1]))


class HeartPickup:
    """Glowing +1 Heart medkit dropped by destructible crates."""

    def __init__(self, x: float, y: float, assets) -> None:
        self.x = float(x)
        self.y = float(y)
        self.assets = assets
        self.rect = pygame.Rect(0, 0, 28, 28)
        self.rect.center = (int(self.x), int(self.y))
        self.frames = assets.dungeon_props["heart_pickup"]
        self.timer = 0.0
        self.alive = True

    def update(self, dt: float) -> None:
        self.timer += dt

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        idx = int(self.timer * 4.0) % len(self.frames)
        bob_f = math.sin(self.timer * 5.0)
        bob = int(round(bob_f * 2.5))
        draw_contact_shadow(
            surface, self.assets.shadows["small"],
            int(self.x) + offset[0], int(self.y) + 12 + offset[1],
            scale=0.72 - bob_f * 0.08,
            alpha=185,
        )
        img = self.frames[idx]
        surface.blit(img, img.get_rect(center=(int(self.x) + offset[0], int(self.y) + bob + offset[1])))


class DestructibleCrate:
    """Solid cover with 4 HP, cracked sprite below 50%, splinter break VFX & 20% Heart drop."""

    def __init__(self, col: int, row: int, assets) -> None:
        ts = settings.TILE_SIZE
        self.rect = pygame.Rect(col * ts, settings.HUD_HEIGHT + row * ts, ts, ts)
        self.assets = assets
        self.max_hp = float(settings.CRATE_MAX_HP)
        self.hp = self.max_hp
        self.alive = True
        self.hit_flash_timer = 0.0

    def take_damage(self, amount: float, vfx_out: list[OneShotVFX]) -> bool:
        """Apply damage; returns True on the exact frame the crate shatters."""
        if not self.alive:
            return False
        self.hp -= amount
        self.hit_flash_timer = settings.HIT_FLASH_DURATION
        if self.hp <= 0.0:
            self.alive = False
            self.assets.play_sfx("crate_break")
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.rect.centerx, self.rect.centery, "crate_break", self.assets))
            return True
        self.assets.play_sfx("enemy_hit")
        return False

    def update(self, dt: float) -> None:
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if not self.alive:
            return
        draw_contact_shadow(
            surface, self.assets.shadows["medium"],
            self.rect.centerx + offset[0], self.rect.bottom + offset[1] - 1,
            scale=0.92,
        )
        props = self.assets.dungeon_props
        if self.hit_flash_timer > 0.0:
            img = props["crate_flash"]
        elif self.hp <= self.max_hp * 0.5:
            img = props["crate_cracked"]
        else:
            img = props["crate_intact"]
        surface.blit(img, (self.rect.x + offset[0], self.rect.y + offset[1]))


class ExplosiveBarrel:
    """Solid hazard barrel (2 HP) that detonates for 8 AoE dmg & chains nearby barrels."""

    def __init__(self, col: int, row: int, assets) -> None:
        ts = settings.TILE_SIZE
        self.rect = pygame.Rect(col * ts, settings.HUD_HEIGHT + row * ts, ts, ts)
        self.assets = assets
        self.hp = float(settings.BARREL_MAX_HP)
        self.alive = True
        self.lit = False
        self.fuse_timer = 0.0
        self.hit_flash_timer = 0.0

    def ignite(self, fuse: float = settings.BARREL_CHAIN_FUSE) -> None:
        """Start short pre-detonation fuse (used for chain reactions)."""
        if not self.alive or self.lit:
            return
        self.lit = True
        self.fuse_timer = fuse

    def take_damage(self, amount: float) -> bool:
        """Apply damage; returns True if barrel should detonate immediately."""
        if not self.alive:
            return False
        self.hp -= amount
        self.hit_flash_timer = settings.HIT_FLASH_DURATION
        if self.hp <= 0.0:
            return True
        self.assets.play_sfx("enemy_hit")
        return False

    def update(self, dt: float) -> bool:
        """Returns True on the exact frame a lit fuse expires and explodes."""
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.lit and self.alive:
            self.fuse_timer -= dt
            if self.fuse_timer <= 0.0:
                return True
        return False

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if not self.alive:
            return
        draw_contact_shadow(
            surface, self.assets.shadows["small"],
            self.rect.centerx + offset[0], self.rect.bottom + offset[1] - 2,
            scale=1.1,
        )
        props = self.assets.dungeon_props
        flash = (self.hit_flash_timer > 0.0) or (self.lit and int(self.fuse_timer * 30.0) % 2 == 0)
        img = props["barrel_flash"] if flash else props["barrel_idle"]
        surface.blit(img, (self.rect.x + offset[0], self.rect.y + offset[1]))


class AerialMissileStrike:
    """Boss Aerial Sky-Drop Missile: launches straight UP off-screen -> telegraphed drop AoE."""

    def __init__(
        self,
        launch_pos: tuple[float, float],
        target_pos: tuple[float, float],
        damage: int,
        aoe_radius: float,
        delay: float,
        telegraph: float,
        assets,
    ) -> None:
        self.lx, self.ly = float(launch_pos[0]), float(launch_pos[1])
        self.tx, self.ty = float(target_pos[0]), float(target_pos[1])
        self.damage = damage
        self.aoe_radius = aoe_radius
        self.delay_total = max(0.1, delay)
        self.telegraph_total = max(0.1, telegraph)
        self.timer = self.delay_total
        self.phase = "launch"  # "launch" -> "telegraph"
        self.alive = True
        self.anim_t = 0.0

        raw_frames = assets.projectiles["boss_missile"]
        # Pre-rotate frames once for straight-up launch (+90 deg) and straight-down drop (-90 deg)
        self.up_frames = [pygame.transform.rotate(f, 90.0) for f in raw_frames]
        self.down_frames = [pygame.transform.rotate(f, -90.0) for f in raw_frames]

    def update(self, dt: float) -> bool:
        """Advance launch/drop timer. Returns True on the exact frame of ground impact."""
        self.anim_t += dt
        self.timer -= dt
        if self.phase == "launch":
            self.ly -= 760.0 * dt
            if self.timer <= 0.0:
                self.phase = "telegraph"
                self.timer = self.telegraph_total
            return False
        if self.timer <= 0.0:
            self.alive = False
            return True
        return False

    def draw_ground(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if self.phase != "telegraph":
            return
        cx = int(self.tx) + offset[0]
        cy = int(self.ty) + offset[1]
        r = int(self.aoe_radius)
        progress = 1.0 - max(0.0, self.timer / self.telegraph_total)
        pygame.draw.circle(surface, settings.COLOR_CRIMSON, (cx, cy), r, 2)
        inner_r = max(4, int(r * (1.0 - progress * 0.8)))
        pygame.draw.circle(surface, settings.COLOR_AMBER, (cx, cy), inner_r, 2)
        pygame.draw.circle(surface, settings.COLOR_WHITE, (cx, cy), 3)

    def draw_air(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        idx = int(self.anim_t * 14.0) % len(self.up_frames)
        if self.phase == "launch":
            img = self.up_frames[idx]
            surface.blit(img, img.get_rect(center=(int(self.lx) + offset[0], int(self.ly) + offset[1])))
        else:
            progress = 1.0 - max(0.0, self.timer / self.telegraph_total)
            fall_y = self.ty - (1.0 - progress) * 420.0
            img = self.down_frames[idx]
            surface.blit(img, img.get_rect(center=(int(self.tx) + offset[0], int(fall_y) + offset[1])))


class JaredsMaskDrop:
    """Boss defeat trophy drop on the chamber floor with floating prompt & arrow."""

    def __init__(self, x: float, y: float, assets) -> None:
        self.x = float(x)
        self.y = float(y)
        self.rect = pygame.Rect(0, 0, 44, 44)
        self.rect.center = (int(self.x), int(self.y))
        self.assets = assets
        self.timer = 0.0
        self.claimed = False

    def update(self, dt: float) -> None:
        self.timer += dt

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        if self.claimed:
            return
        cx = int(self.x) + offset[0]
        cy = int(self.y) + offset[1]
        bob = int(round(math.sin(self.timer * 4.5) * 4))

        # Pulsing crimson/gold ground aura ring
        ring_w = 54 + int(math.sin(self.timer * 6.0) * 6)
        ring = pygame.Rect(0, 0, ring_w, 20)
        ring.center = (cx, cy + 16)
        pygame.draw.ellipse(surface, settings.COLOR_AMBER, ring, 2)

        frames = self.assets.jareds_mask_frames
        img = frames[int(self.timer * 6.0) % len(frames)]
        surface.blit(img, img.get_rect(center=(cx, cy + bob)))

        # Bobbing downward arrow + prompt label above mask
        arrow_y = cy - 34 + bob
        pygame.draw.polygon(
            surface,
            settings.COLOR_AMBER,
            [(cx - 6, arrow_y - 8), (cx + 6, arrow_y - 8), (cx, arrow_y)],
        )
        lbl = self.assets.fonts["small"].render("JARED'S MASK — WALK OVER TO CLAIM", True, settings.COLOR_AMBER)
        bg = lbl.get_rect(center=(cx, arrow_y - 20)).inflate(14, 6)
        pygame.draw.rect(surface, (16, 18, 28), bg)
        pygame.draw.rect(surface, settings.COLOR_AMBER, bg, 1)
        surface.blit(lbl, lbl.get_rect(center=bg.center))


# ---------------------------------------------------------------------------
# Shared Weapon Blit Helper (Used by Player & NPA Allied Soldiers)
# ---------------------------------------------------------------------------
def draw_held_weapon(
    surface: pygame.Surface,
    assets,
    weapon_key: str,
    anchor: tuple[float, float],
    aim_angle: float,
    firing: bool,
    offset: tuple[int, int],
    recoil: float = 0.0,
    stealth: bool = False,
) -> None:
    """Render a rotated held-weapon sprite cleanly upright regardless of left/right aim."""
    pack = assets.weapons.get(weapon_key)
    if pack is None:
        return
    aim_left = abs(aim_angle) > (math.pi / 2.0)
    if firing:
        key = "fire_flip" if aim_left else "fire"
    else:
        key = "idle_flip" if aim_left else "idle"
    if stealth and f"{key}_stealth" in pack:
        base = pack[f"{key}_stealth"]
    else:
        base = pack[key]

    rot = pygame.transform.rotate(base, -math.degrees(aim_angle))
    dist = 11.0 - recoil
    wx = anchor[0] + math.cos(aim_angle) * dist + offset[0]
    wy = anchor[1] + math.sin(aim_angle) * dist + 3.0 + offset[1]
    surface.blit(rot, rot.get_rect(center=(int(wx), int(wy))))


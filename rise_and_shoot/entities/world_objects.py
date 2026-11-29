"""
Shared world objects, projectiles, one-shot VFX, and weapon blitting helper
for Rise and Shoot.

Contains OneShotVFX, Bullet, FloorTrap, ExitPortal, and draw_held_weapon.
"""

import math
import pygame

from core import settings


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
    """Animated projectile for Player, Allied Summons, Jaredian enemies, and Boss."""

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
        pierce: bool = False,
        rotate_to_vel: bool = False,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.owner = owner  # "player" or "enemy"
        self.damage = damage
        self.kind = kind if kind else ("pistol" if owner == "player" else "enemy")
        self.pierce = pierce
        self.rotate_to_vel = rotate_to_vel
        self.angle_deg = -math.degrees(math.atan2(vy, vx))
        self.hit_ids: set[int] = set()

        self.frames = assets.projectiles[self.kind]
        self.frame_index = 0
        self.anim_timer = 0.0
        self.alive = True
        hb = 18 if self.kind == "jett_kunai" else 12
        self.rect = pygame.Rect(0, 0, hb, hb)
        self.rect.center = (int(self.x), int(self.y))

    def update(self, dt: float, solid_rects: list[pygame.Rect], playfield: pygame.Rect) -> bool:
        """Advance bullet by dt. Returns True if it struck a wall/crate."""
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
        if self.rotate_to_vel:
            img = pygame.transform.rotate(img, self.angle_deg)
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
) -> None:
    """Render a rotated held-weapon sprite cleanly upright regardless of left/right aim."""
    pack = assets.weapons.get(weapon_key)
    if pack is None:
        return
    aim_left = abs(aim_angle) > (math.pi / 2.0)
    if firing:
        base = pack["fire_flip"] if aim_left else pack["fire"]
    else:
        base = pack["idle_flip"] if aim_left else pack["idle"]

    rot = pygame.transform.rotate(base, -math.degrees(aim_angle))
    dist = 11.0 - recoil
    wx = anchor[0] + math.cos(aim_angle) * dist + offset[0]
    wy = anchor[1] + math.sin(aim_angle) * dist + 3.0 + offset[1]
    surface.blit(rot, rot.get_rect(center=(int(wx), int(wy))))


"""
Single reusable Level engine for Levels 1-5 plus shared gameplay entities
(Player, Enemy, Bullet, FloorTrap, ExitPortal, OneShotVFX, AbilityManager,
NPASoldier, JettSummon, KanlaonVolcano, MeteorStrike).

ZERO copy-pasted level classes: all differences across Levels 1-5 are driven
strictly by settings.LEVEL_CONFIGS[level_num].
Supports Harold, MJ, and Bai with two-slot weapon switching (`Q`/Right-Click),
melee bullet destruction, and signature active abilities (`E`/`Shift`).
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


# ---------------------------------------------------------------------------
# Signature Ability Summons (NPA Call, Jett, Mt. Kanlaon + Meteors)
# ---------------------------------------------------------------------------
def _find_nearest_living(x: float, y: float, targets: list) -> object | None:
    best = None
    best_d = 9999.0
    for t in targets:
        if not getattr(t, "alive", False) or getattr(t, "dying", False):
            continue
        d = math.hypot(t.rect.centerx - x, t.rect.centery - y)
        if d < best_d:
            best_d = d
            best = t
    return best


class NPASoldier:
    """Allied Red-Bandana Soldier spawned by Harold's 'NPA Call' with randomized weapon."""

    def __init__(self, spawn: tuple[float, float], duration: float, assets) -> None:
        self.assets = assets
        self.x, self.y = float(spawn[0]), float(spawn[1])
        self.rect = pygame.Rect(0, 0, 26, 28)
        self.rect.center = (int(self.x), int(self.y))

        self.life = duration
        self.alive = True
        self.weapon_key = random.choice(["pistol", "ak47", "shotgun"])
        self.weapon_cfg = settings.WEAPON_CONFIGS[self.weapon_key]
        self.fire_cd = random.uniform(0.15, 0.45)
        self.fire_flash = 0.0
        self.aim_angle = 0.0

        self.move_dir = (random.uniform(-1.0, 1.0), random.uniform(-1.0, 1.0))
        mag = max(0.01, math.hypot(*self.move_dir))
        self.move_dir = (self.move_dir[0] / mag, self.move_dir[1] / mag)
        self.retarget_timer = random.uniform(0.7, 1.4)

        self.animator = assets.create_animator("npa_soldier", default_state="idle")

    def update(
        self,
        dt: float,
        targets: list,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
    ) -> None:
        self.life -= dt
        if self.life <= 0.0:
            self.alive = False
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(self.x, self.y, "muzzle", self.assets))
            return

        if self.fire_cd > 0.0:
            self.fire_cd = max(0.0, self.fire_cd - dt)
        if self.fire_flash > 0.0:
            self.fire_flash = max(0.0, self.fire_flash - dt)

        target = _find_nearest_living(self.x, self.y, targets)
        self.retarget_timer -= dt

        if target is not None:
            tx, ty = target.rect.centerx, target.rect.centery
            self.aim_angle = math.atan2(ty - self.y, tx - self.x)
            self.animator.set_facing(tx - self.x)
            dist = math.hypot(tx - self.x, ty - self.y)

            if self.retarget_timer <= 0.0:
                self.retarget_timer = random.uniform(0.65, 1.25)
                if dist > 230.0:
                    ang = self.aim_angle + random.uniform(-0.45, 0.45)
                elif dist < 120.0:
                    ang = self.aim_angle + math.pi + random.uniform(-0.5, 0.5)
                else:
                    ang = self.aim_angle + random.choice([-1.2, 1.2])
                self.move_dir = (math.cos(ang), math.sin(ang))

            if self.fire_cd <= 0.0 and dist <= 460.0:
                self._fire(bullets_out, vfx_out)
        elif self.retarget_timer <= 0.0:
            self.retarget_timer = random.uniform(0.8, 1.5)
            ang = random.uniform(0.0, math.tau)
            self.move_dir = (math.cos(ang), math.sin(ang))
            self.aim_angle = ang
            self.animator.set_facing(self.move_dir[0])

        # Move with wall collision & bounce
        spd = settings.ABILITY_CONFIGS["npa_call"]["soldier_speed"]
        hit_wall = False
        self.x += self.move_dir[0] * spd * dt
        self.rect.centerx = int(round(self.x))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if self.move_dir[0] > 0:
                    self.rect.right = solid.left
                elif self.move_dir[0] < 0:
                    self.rect.left = solid.right
                self.x = float(self.rect.centerx)
                self.move_dir = (-self.move_dir[0], self.move_dir[1])
                hit_wall = True

        self.y += self.move_dir[1] * spd * dt
        self.rect.centery = int(round(self.y))
        for solid in solid_rects:
            if self.rect.colliderect(solid):
                if self.move_dir[1] > 0:
                    self.rect.bottom = solid.top
                elif self.move_dir[1] < 0:
                    self.rect.top = solid.bottom
                self.y = float(self.rect.centery)
                self.move_dir = (self.move_dir[0], -self.move_dir[1])
                hit_wall = True

        inner = playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
        self.rect.clamp_ip(inner)
        self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
        if hit_wall:
            self.retarget_timer = min(self.retarget_timer, 0.25)

        if self.animator.state == "shoot" and not self.animator.finished:
            pass
        else:
            self.animator.set_state("walk")
        self.animator.update(dt)

    def _fire(self, bullets_out: list[Bullet], vfx_out: list[OneShotVFX]) -> None:
        cfg = self.weapon_cfg
        mx = self.x + math.cos(self.aim_angle) * 18.0
        my = self.y + math.sin(self.aim_angle) * 18.0
        pellets = cfg.get("pellets", 1)
        spread = math.radians(cfg["spread_deg"])

        for i in range(pellets):
            if pellets > 1:
                frac = (i / (pellets - 1)) - 0.5
                ang = self.aim_angle + frac * spread + random.uniform(-0.04, 0.04)
            else:
                ang = self.aim_angle + random.uniform(-spread, spread)
            vx = math.cos(ang) * cfg["bullet_speed"]
            vy = math.sin(ang) * cfg["bullet_speed"]
            bullets_out.append(
                Bullet(
                    mx, my, vx, vy, "player", self.assets,
                    damage=cfg["damage"], kind=cfg["proj_kind"], rotate_to_vel=True,
                )
            )

        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(mx, my, "muzzle", self.assets))
        self.assets.play_sfx(cfg["sfx"])
        self.fire_cd = cfg["cooldown"] * 1.45  # balanced allied cadence
        self.fire_flash = 0.10
        self.animator.set_state("shoot", force_reset=True)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        shadow = self.assets.shadows["small"]
        surface.blit(shadow, shadow.get_rect(center=(self.rect.centerx + offset[0], self.rect.bottom + offset[1])))
        img = self.animator.get_image()
        surface.blit(img, img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 4 + offset[1])))
        draw_held_weapon(
            surface, self.assets, self.weapon_key,
            (self.x, self.y), self.aim_angle, self.fire_flash > 0.0, offset,
        )


class JettSummon:
    """Valorant-inspired Jett summoned by MJ: rapid wind dashes + piercing Blade Storm kunai."""

    def __init__(self, spawn: tuple[float, float], duration: float, playfield: pygame.Rect, assets) -> None:
        self.assets = assets
        self.x, self.y = float(spawn[0]), float(spawn[1])
        self.rect = pygame.Rect(0, 0, 26, 28)
        self.rect.center = (int(self.x), int(self.y))

        self.life = duration
        self.alive = True
        self.vanishing = False
        self.state = "dash"  # "dash", "throw"
        self.state_timer = 0.12
        self.dash_target = self._pick_vantage(playfield)
        self.afterimage_timer = 0.0
        self.afterimages: list[list] = []  # [x, y, surface, timer]

        self.animator = assets.create_animator("jett", default_state="wind_dash")

    def _pick_vantage(self, playfield: pygame.Rect) -> tuple[float, float]:
        inner = playfield.inflate(-settings.TILE_SIZE * 3, -settings.TILE_SIZE * 3)
        return (random.uniform(inner.left, inner.right), random.uniform(inner.top, inner.bottom))

    def update(
        self,
        dt: float,
        targets: list,
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
    ) -> None:
        # Decay cyan wind afterimages
        for img_entry in self.afterimages:
            img_entry[3] -= dt
        self.afterimages = [a for a in self.afterimages if a[3] > 0.0]

        if self.vanishing:
            self.animator.update(dt)
            if self.animator.finished:
                self.alive = False
            return

        self.life -= dt
        if self.life <= 0.0:
            self.vanishing = True
            self.animator.set_state("vanish", force_reset=True)
            return

        cfg = settings.ABILITY_CONFIGS["jett"]
        if self.state == "dash":
            dx = self.dash_target[0] - self.x
            dy = self.dash_target[1] - self.y
            dist = math.hypot(dx, dy)
            if dist <= 18.0:
                self.state = "throw"
                self.state_timer = 0.36
                self._throw_blade_storm(targets, bullets_out)
                self.animator.set_state("throw_knives", force_reset=True)
            else:
                step = cfg["dash_speed"] * dt
                self.x += (dx / dist) * min(dist, step)
                self.y += (dy / dist) * min(dist, step)
                self.rect.center = (int(self.x), int(self.y))
                self.animator.set_facing(dx)
                self.animator.set_state("wind_dash")

                self.afterimage_timer -= dt
                if self.afterimage_timer <= 0.0:
                    self.afterimage_timer = 0.045
                    ghost_copy = self.animator.get_image().copy()
                    ghost_copy.set_alpha(115)
                    self.afterimages.append([self.x, self.y, ghost_copy, 0.22])
        else:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.state = "dash"
                self.dash_target = self._pick_vantage(playfield)
                self.assets.play_sfx("ability_jett")

        self.animator.update(dt)

    def _throw_blade_storm(self, targets: list, bullets_out: list[Bullet]) -> None:
        target = _find_nearest_living(self.x, self.y, targets)
        if target is None:
            return
        cfg = settings.ABILITY_CONFIGS["jett"]
        base_ang = math.atan2(target.rect.centery - self.y, target.rect.centerx - self.x)
        self.animator.set_facing(target.rect.centerx - self.x)
        for spread_i in (-1, 0, 1):
            ang = base_ang + spread_i * 0.13
            vx = math.cos(ang) * cfg["kunai_speed"]
            vy = math.sin(ang) * cfg["kunai_speed"]
            bullets_out.append(
                Bullet(
                    self.x, self.y, vx, vy, "player", self.assets,
                    damage=cfg["kunai_damage"], kind="jett_kunai",
                    pierce=True, rotate_to_vel=True,
                )
            )
        self.assets.play_sfx("ability_jett")

    def draw_trails(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        for ax, ay, surf, t in self.afterimages:
            surf.set_alpha(max(20, int(130 * (t / 0.22))))
            surface.blit(surf, surf.get_rect(midbottom=(int(ax) + offset[0], int(ay) + 18 + offset[1])))

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        shadow = self.assets.shadows["small"]
        surface.blit(shadow, shadow.get_rect(center=(self.rect.centerx + offset[0], self.rect.bottom + offset[1])))
        img = self.animator.get_image()
        surface.blit(img, img.get_rect(midbottom=(self.rect.centerx + offset[0], self.rect.bottom + 4 + offset[1])))


class MeteorStrike:
    """Flaming volcanic meteor launched by Mt. Kanlaon: warning circle -> impact AoE."""

    def __init__(self, target_pos: tuple[float, float], cfg: dict, assets) -> None:
        self.tx, self.ty = float(target_pos[0]), float(target_pos[1])
        self.warning_total = cfg["warning_time"]
        self.timer = self.warning_total
        self.aoe_radius = cfg["aoe_radius"]
        self.damage = cfg["damage"]
        self.assets = assets
        self.alive = True
        self.frames = assets.vfx["kanlaon_meteor"]["frames"]
        self.anim_t = 0.0

    def update(self, dt: float) -> bool:
        """Returns True on the exact frame the meteor impacts."""
        self.timer -= dt
        self.anim_t += dt
        if self.timer <= 0.0:
            self.alive = False
            return True
        return False

    def draw_ground_warning(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        cx = int(self.tx) + offset[0]
        cy = int(self.ty) + offset[1]
        r = int(self.aoe_radius)
        progress = 1.0 - max(0.0, self.timer / self.warning_total)
        # Outer glowing red danger ring + shrinking lock ring
        pygame.draw.circle(surface, settings.COLOR_CRIMSON, (cx, cy), r, 2)
        inner_r = max(4, int(r * (1.0 - progress * 0.75)))
        pygame.draw.circle(surface, settings.COLOR_ORANGE, (cx, cy), inner_r, 2)
        pygame.draw.circle(surface, settings.COLOR_AMBER, (cx, cy), 4)

    def draw_falling_meteor(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        progress = 1.0 - max(0.0, self.timer / self.warning_total)
        fall_y = self.ty - (1.0 - progress) * 260.0
        idx = int(self.anim_t * 14.0) % len(self.frames)
        img = self.frames[idx]
        surface.blit(img, img.get_rect(center=(int(self.tx) + offset[0], int(fall_y) + offset[1])))


class KanlaonVolcano:
    """Erupting pixel Mt. Kanlaon volcano summoned by Bai (non-blocking to player)."""

    def __init__(self, spawn: tuple[float, float], cfg: dict, assets) -> None:
        self.x, self.y = float(spawn[0]), float(spawn[1])
        self.cfg = cfg
        self.assets = assets
        self.life = cfg["duration"]
        self.meteor_timer = 0.15
        self.alive = True
        self.animator = assets.create_animator("kanlaon", default_state="erupt_idle")

    def update(self, dt: float, targets: list, playfield: pygame.Rect, meteors_out: list[MeteorStrike]) -> None:
        self.life -= dt
        if self.life <= 0.0:
            self.alive = False
            return

        self.meteor_timer -= dt
        if self.meteor_timer <= 0.0:
            self.meteor_timer = self.cfg["meteor_interval"]
            self.animator.set_state("spew_lava", force_reset=True)
            pos = self._pick_meteor_target(targets, playfield)
            meteors_out.append(MeteorStrike(pos, self.cfg, self.assets))

        if self.animator.state == "spew_lava" and self.animator.finished:
            self.animator.set_state("erupt_idle")
        self.animator.update(dt)

    def _pick_meteor_target(self, targets: list, playfield: pygame.Rect) -> tuple[float, float]:
        inner = playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
        living = [t for t in targets if getattr(t, "alive", False) and not getattr(t, "dying", False)]
        if living and random.random() < 0.78:
            chosen = random.choice(living)
            tx = max(inner.left, min(inner.right, chosen.rect.centerx + random.uniform(-26.0, 26.0)))
            ty = max(inner.top, min(inner.bottom, chosen.rect.centery + random.uniform(-26.0, 26.0)))
            return (tx, ty)
        return (random.uniform(inner.left, inner.right), random.uniform(inner.top, inner.bottom))

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        shadow = self.assets.shadows["large"]
        surface.blit(shadow, shadow.get_rect(center=(int(self.x) + offset[0], int(self.y) + 22 + offset[1])))
        img = self.animator.get_image()
        surface.blit(img, img.get_rect(midbottom=(int(self.x) + offset[0], int(self.y) + 28 + offset[1])))


class AbilityManager:
    """Owns all active character summons, meteors, and magma craters (shared by Level & BossFight)."""

    def __init__(self, assets) -> None:
        self.assets = assets
        self.npa_soldiers: list[NPASoldier] = []
        self.jetts: list[JettSummon] = []
        self.volcanoes: list[KanlaonVolcano] = []
        self.meteors: list[MeteorStrike] = []
        self.craters: list[list] = []  # [x, y, timer]

    def spawn_npa_call(
        self,
        player,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        vfx_out: list[OneShotVFX],
    ) -> None:
        cfg = settings.ABILITY_CONFIGS["npa_call"]
        inner = playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
        offsets = [(-48, -28), (48, -28), (0, 44)]
        for ox, oy in offsets[: cfg["count"]]:
            sx = max(inner.left, min(inner.right, player.x + ox))
            sy = max(inner.top, min(inner.bottom, player.y + oy))
            test_rect = pygame.Rect(0, 0, 26, 28)
            test_rect.center = (int(sx), int(sy))
            if any(test_rect.colliderect(s) for s in solid_rects):
                sx, sy = player.x, player.y
            self.npa_soldiers.append(NPASoldier((sx, sy), cfg["duration"], self.assets))
            if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                vfx_out.append(OneShotVFX(sx, sy, "muzzle", self.assets))

    def spawn_jett(self, player, playfield: pygame.Rect, vfx_out: list[OneShotVFX]) -> None:
        cfg = settings.ABILITY_CONFIGS["jett"]
        self.jetts.append(JettSummon((player.x, player.y), cfg["duration"], playfield, self.assets))
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(player.x, player.y, "deflect", self.assets))

    def spawn_kanlaon(self, player, playfield: pygame.Rect, vfx_out: list[OneShotVFX]) -> None:
        cfg = settings.ABILITY_CONFIGS["kanlaon"]
        inner = playfield.inflate(-settings.TILE_SIZE * 3, -settings.TILE_SIZE * 3)
        vx = max(inner.left, min(inner.right, player.x))
        vy = max(inner.top, min(inner.bottom, player.y - 16.0))
        self.volcanoes.append(KanlaonVolcano((vx, vy), cfg, self.assets))
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(vx, vy, "kanlaon_explosion", self.assets))

    def update(
        self,
        dt: float,
        targets: list,
        solid_rects: list[pygame.Rect],
        playfield: pygame.Rect,
        bullets_out: list[Bullet],
        vfx_out: list[OneShotVFX],
    ) -> tuple[bool, bool]:
        """Update all active summons & meteors. Returns (micro_shake, boss_phase_changed)."""
        shake = False
        phase_changed = False

        for soldier in self.npa_soldiers:
            soldier.update(dt, targets, solid_rects, playfield, bullets_out, vfx_out)
        self.npa_soldiers = [s for s in self.npa_soldiers if s.alive]

        for jett in self.jetts:
            jett.update(dt, targets, playfield, bullets_out)
        self.jetts = [j for j in self.jetts if j.alive]

        for vol in self.volcanoes:
            vol.update(dt, targets, playfield, self.meteors)
        self.volcanoes = [v for v in self.volcanoes if v.alive]

        for meteor in self.meteors:
            if meteor.update(dt):
                # Meteor impact! Deal AoE damage to enemies/boss ONLY (never player)
                self.assets.play_sfx("meteor_impact")
                shake = True
                if len(vfx_out) < settings.MAX_ACTIVE_VFX:
                    vfx_out.append(OneShotVFX(meteor.tx, meteor.ty, "kanlaon_explosion", self.assets))
                self.craters.append([meteor.tx, meteor.ty, 1.4])
                for t in targets:
                    if not getattr(t, "alive", False) or getattr(t, "dying", False):
                        continue
                    dist = math.hypot(t.rect.centerx - meteor.tx, t.rect.centery - meteor.ty)
                    if dist <= meteor.aoe_radius + max(t.rect.width, t.rect.height) * 0.4:
                        res = t.take_damage(meteor.damage, vfx_out)
                        if res is True:
                            phase_changed = True
        self.meteors = [m for m in self.meteors if m.alive]

        for c in self.craters:
            c[2] -= dt
        self.craters = [c for c in self.craters if c[2] > 0.0]

        return shake, phase_changed

    def get_sortable_entities(self) -> list:
        return list(self.npa_soldiers) + list(self.jetts)

    def draw_ground(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        # Fading magma craters
        for cx, cy, t in self.craters:
            px, py = int(cx) + offset[0], int(cy) + offset[1]
            pygame.draw.ellipse(surface, (48, 28, 30), (px - 22, py - 12, 44, 24))
            if t > 0.4:
                pygame.draw.ellipse(surface, settings.COLOR_ORANGE, (px - 14, py - 7, 28, 14), 2)

        # Erupting Mt. Kanlaon volcanoes (behind player so player walks freely around them)
        for vol in self.volcanoes:
            vol.draw(surface, offset)

        # Meteor ground danger circles
        for m in self.meteors:
            m.draw_ground_warning(surface, offset)

        # Jett wind afterimages
        for j in self.jetts:
            j.draw_trails(surface, offset)

    def draw_air(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        for m in self.meteors:
            m.draw_falling_meteor(surface, offset)


# ---------------------------------------------------------------------------
# Playable Character (Harold, MJ, Bai — Reused by both Level and BossFight)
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

        self.lives = settings.PLAYER_MAX_LIVES
        self.max_lives = settings.PLAYER_MAX_LIVES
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
        self.burst_angle = 0.0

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

        # 2. Axis-separated movement & wall/crate collision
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

        bullets_out.append(
            Bullet(
                mx, my, vx, vy, "player", self.assets,
                damage=w_cfg["damage"], kind=w_cfg["proj_kind"], rotate_to_vel=True,
            )
        )
        if len(vfx_out) < settings.MAX_ACTIVE_VFX:
            vfx_out.append(OneShotVFX(mx, my, "muzzle", self.assets))
        self.assets.play_sfx(w_cfg["sfx"])
        self.muzzle_flash_timer = 0.08
        self.recoil_offset = 4.5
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

        # 2. Destroy incoming enemy bullets caught in the melee arc!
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

        # 6. Bullets & hit collisions (supports piercing kunai!)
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

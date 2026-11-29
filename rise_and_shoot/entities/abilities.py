"""
Signature active ability summons and meteor hazards for Rise and Shoot.

Contains AbilityManager plus the three vessel summons:
- Harold: NPASoldier squad (randomized Pistol, AK-47, or Scatter Shotgun)
- MJ: JettSummon (wind-dash + piercing Blade Storm kunai)
- Bai: KanlaonVolcano & MeteorStrike (erupting volcano + player-safe AoE meteors)
"""

import math
import random
import pygame

from core import settings
from entities.world_objects import Bullet, OneShotVFX, draw_held_weapon


# ---------------------------------------------------------------------------
# Targeting Helper
# ---------------------------------------------------------------------------
def _find_nearest_living(x: float, y: float, targets: list) -> object | None:
    """Return the closest living, non-dying target to (x, y), or None."""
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


# ---------------------------------------------------------------------------
# Harold's Summon: NPA Call Allied Soldier
# ---------------------------------------------------------------------------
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

        if not (self.animator.state == "shoot" and not self.animator.finished):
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


# ---------------------------------------------------------------------------
# MJ's Summon: Jett Blade Storm Dash
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Bai's Summon: Mt. Kanlaon Volcano & Flaming Meteors
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Shared Ability Coordinator (Used by Level & BossFight)
# ---------------------------------------------------------------------------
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


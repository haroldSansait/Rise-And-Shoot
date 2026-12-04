"""
Single reusable Level engine for Campaign Levels 1-5 in Rise and Shoot.

ZERO copy-pasted level classes: all geometry, extended scrolling maps, enemies,
waves, machinery, destructible crates, explosive barrels, and trap timings
across Levels 1-5 are driven strictly by core.settings.LEVEL_CONFIGS[level_num].
"""

import math
import random
import pygame

from core import settings
from core.camera import Camera
from core.effects import (
    HitBlurController,
    compute_wall_drop_shadows,
    draw_wall_drop_shadows,
)
from entities.abilities import AbilityManager
from entities.enemies import Enemy
from entities.player import Player
from entities.world_objects import (
    Bullet,
    DestructibleCrate,
    ExitPortal,
    ExplosiveBarrel,
    FloorTrap,
    HeartPickup,
    MachineryProp,
    OneShotVFX,
)
from ui.screens import WastedSequence
from ui.widgets import (
    LevelIntroBadge,
    LowHealthOverlay,
    TutorialBanner,
    draw_beveled_panel,
    draw_hp_shield_bars,
    draw_hud_plate,
    draw_offscreen_indicators,
    draw_pixel_crosshair,
)


# ---------------------------------------------------------------------------
# Reusable Campaign Level Controller (Drives Levels 1 through 5)
# ---------------------------------------------------------------------------
class Level:
    """Single reusable scrolling chamber engine driven by settings.LEVEL_CONFIGS[level_num]."""

    def __init__(
        self,
        level_num: int,
        assets,
        char_id: str = settings.DEFAULT_CHARACTER,
        starting_hp: float | None = None,
        god_mode: bool = False,
    ) -> None:
        self.level_num = level_num
        self.config = settings.LEVEL_CONFIGS[level_num]
        self.assets = assets
        self.char_id = char_id
        self.god_mode = bool(god_mode)

        grid = self.config["map_grid"]
        self.map_rows = len(grid)
        self.map_cols = len(grid[0])
        self.map_w = self.map_cols * settings.TILE_SIZE
        self.map_h = self.map_rows * settings.TILE_SIZE

        self.viewport_rect = pygame.Rect(
            0, settings.HUD_HEIGHT, settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT - settings.HUD_HEIGHT
        )
        self.playfield = pygame.Rect(0, settings.HUD_HEIGHT, self.map_w, self.map_h)
        self.camera = Camera(self.map_w, self.map_h)

        self.floor_grid: list[list[int]] = []
        self.wall_tiles: list[tuple[pygame.Rect, int]] = []
        self.cover_tiles: list[tuple[pygame.Rect, str]] = []
        self.static_solids: list[pygame.Rect] = []
        self.solid_rects: list[pygame.Rect] = []

        self.machineries: list[MachineryProp] = []
        self.crates: list[DestructibleCrate] = []
        self.barrels: list[ExplosiveBarrel] = []
        self.pickups: list[HeartPickup] = []
        self.traps: list[FloorTrap] = []
        self.portal: ExitPortal | None = None
        self.spawn_points: list[tuple[float, float]] = []
        player_spawn = (settings.TILE_SIZE * 2.5, settings.HUD_HEIGHT + settings.TILE_SIZE * 2.5)

        self._parse_map_grid(player_spawn)
        self._rebuild_solid_rects()
        self._wall_shadows_south, self._wall_shadows_east = compute_wall_drop_shadows(grid)

        self.player = Player(
            self._player_spawn, assets, char_id=char_id, starting_hp=starting_hp, god_mode=self.god_mode
        )
        self.camera.snap_to(self.player.x, self.player.y)
        self.hit_blur = HitBlurController(self.viewport_rect.w, self.viewport_rect.h)
        self.wasted = WastedSequence(assets)

        self.abilities = AbilityManager(assets)
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.vfx: list[OneShotVFX] = []

        self.enemy_damage_mult = float(self.config["enemy_damage_mult"])
        self.waves = self.config["waves"]
        self.total_waves = len(self.waves)
        self.current_wave_idx = 0
        self.wave_delay_timer = 0.0
        self.pending_spawns: list[tuple[str, float, float]] = []
        self.room_cleared = False

        self.hint_timer = settings.HINT_BANNER_DURATION
        self.callout_text = ""
        self.callout_timer = 0.0
        self.intro_badge = LevelIntroBadge(
            tag=f"SECTOR {level_num:02d}",
            title=f"LEVEL {level_num} — {self.config['name']}",
            subtitle=self.config["subtitle"],
            fonts=assets.fonts,
            accent_color=settings.COLOR_AMBER,
            center_y=174 if level_num == 1 else 166,
        )
        self.mouse_aim_active = False
        self.mouse_pos = (settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2)
        self._portal_glow_timer = 0.0
        self.tutorial_phase = level_num == 1
        self.tutorial: TutorialBanner | None = (
            TutorialBanner(
                settings.LEVEL1_TUTORIAL_STEPS,
                settings.LEVEL1_TUTORIAL_CLEAR_TEXT,
                assets.fonts,
            )
            if level_num == 1
            else None
        )
        self.low_hp_overlay = LowHealthOverlay(self.player.hp, self.player.max_hp)
        assets.set_low_hp_muffle(
            0.0 < self.player.hp <= (self.player.max_hp * settings.LOW_HP_THRESHOLD),
            immediate=True,
        )

        self._hud_left_plate = pygame.Rect(10, 8, 224, 46)
        self._hud_center_plate = pygame.Rect(246, 8, 412, 46)
        self._hud_right_plate = pygame.Rect(670, 8, 280, 46)

        if not self.tutorial_phase:
            self._spawn_wave_immediate(0)

    def _start_level1_combat(self) -> None:
        """End Level 1 pre-combat tutorial, reset ability cooldown, and spawn Wave 1."""
        if not self.tutorial_phase:
            return
        self.tutorial_phase = False
        if self.tutorial is not None:
            self.tutorial.finish_precombat()
        self.player.ability_cooldown = 0.0
        self.player.ability_active_timer = 0.0
        self.player.jett_dash_charges = 0
        self.player.jett_dash_timer = 0.0
        self.player.jett_dash_lock = 0.0
        self._spawn_wave_immediate(0)
        self.callout_text = f"WAVE 1 / {self.total_waves} INCOMING!"
        self.callout_timer = 1.8

    # -----------------------------------------------------------------------
    # Map Parsing, Solid Collision Cache & Wave Spawning
    # -----------------------------------------------------------------------
    def _parse_map_grid(self, default_spawn: tuple[float, float]) -> None:
        grid = self.config["map_grid"]
        trap_cycle = self.config.get("trap_cycle")
        self._player_spawn = default_spawn
        ts = settings.TILE_SIZE
        mach_types = ("generator", "server", "turbine")

        for row_idx, row_str in enumerate(grid):
            floor_row = []
            for col_idx, ch in enumerate(row_str):
                floor_row.append((row_idx * 11 + col_idx * 7 + self.level_num * 3) % 4)
                rect = pygame.Rect(col_idx * ts, settings.HUD_HEIGHT + row_idx * ts, ts, ts)

                if ch == "#":
                    wall_variant = 1 if (col_idx + row_idx) % 5 == 0 else 0
                    self.wall_tiles.append((rect, wall_variant))
                    self.static_solids.append(rect)
                elif ch == "C":
                    cover_kind = "pillar" if self.level_num >= 4 else (
                        "crate_alt" if (col_idx + row_idx) % 3 == 0 else "crate"
                    )
                    self.cover_tiles.append((rect, cover_kind))
                    self.static_solids.append(rect)
                elif ch == "M":
                    variant = mach_types[(row_idx + col_idx) % len(mach_types)]
                    prop = MachineryProp(col_idx, row_idx, variant, self.assets)
                    self.machineries.append(prop)
                    self.static_solids.append(prop.rect)
                elif ch == "B":
                    self.crates.append(DestructibleCrate(col_idx, row_idx, self.assets))
                elif ch == "X":
                    self.barrels.append(ExplosiveBarrel(col_idx, row_idx, self.assets))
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
            self.portal = ExitPortal(self.map_cols - 3, self.map_rows - 3, self.assets)

    def _rebuild_solid_rects(self) -> None:
        self.solid_rects = list(self.static_solids)
        for c in self.crates:
            if c.alive:
                self.solid_rects.append(c.rect)
        for b in self.barrels:
            if b.alive:
                self.solid_rects.append(b.rect)

    def _plan_wave_spawns(self, wave_idx: int) -> list[tuple[str, float, float]]:
        wave_def = self.waves[wave_idx]
        px, py = self.player.rect.centerx, self.player.rect.centery
        valid_points = [
            pt for pt in self.spawn_points
            if math.hypot(pt[0] - px, pt[1] - py) >= settings.MIN_SPAWN_CLEARANCE
        ]
        if not valid_points:
            valid_points = list(self.spawn_points) or [(self.map_w * 0.72, settings.HUD_HEIGHT + self.map_h * 0.55)]

        planned: list[tuple[str, float, float]] = []
        pt_cursor = 0
        inner = self.playfield.inflate(-settings.TILE_SIZE * 2, -settings.TILE_SIZE * 2)
        for group in wave_def:
            e_type = group["type"]
            for _ in range(group["count"]):
                base_x, base_y = valid_points[pt_cursor % len(valid_points)]
                pt_cursor += 1
                jx = max(inner.left, min(inner.right, base_x + random.uniform(-16.0, 16.0)))
                jy = max(inner.top, min(inner.bottom, base_y + random.uniform(-16.0, 16.0)))
                planned.append((e_type, jx, jy))
        return planned

    def _spawn_wave_immediate(self, wave_idx: int) -> None:
        for e_type, sx, sy in self._plan_wave_spawns(wave_idx):
            self.enemies.append(Enemy(e_type, (sx, sy), self.assets, self.enemy_damage_mult))

    def _detonate_barrel(self, barrel: ExplosiveBarrel) -> None:
        """Explode a hazard barrel: 8 AoE dmg to enemies, shatter crates, chain nearby barrels."""
        if not barrel.alive:
            return
        barrel.alive = False
        cx, cy = float(barrel.rect.centerx), float(barrel.rect.centery)
        rad = settings.BARREL_EXPLODE_RADIUS
        dmg = float(settings.BARREL_EXPLODE_DAMAGE)

        self.assets.play_sfx("barrel_explode")
        self.camera.trigger_shake(0.26, 7)
        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
            self.vfx.append(OneShotVFX(cx, cy, "barrel_explode", self.assets))

        for enemy in self.enemies:
            if not enemy.dying and enemy.alive:
                if math.hypot(enemy.rect.centerx - cx, enemy.rect.centery - cy) <= rad:
                    enemy.take_damage(dmg, self.vfx)

        for crate in self.crates:
            if crate.alive and math.hypot(crate.rect.centerx - cx, crate.rect.centery - cy) <= rad:
                if crate.take_damage(dmg, self.vfx):
                    if random.random() < settings.CRATE_HEART_DROP_CHANCE:
                        self.pickups.append(HeartPickup(crate.rect.centerx, crate.rect.centery, self.assets))

        for other in self.barrels:
            if other.alive and other is not barrel:
                if math.hypot(other.rect.centerx - cx, other.rect.centery - cy) <= rad:
                    other.ignite(settings.BARREL_CHAIN_FUSE)

        if math.hypot(self.player.rect.centerx - cx, self.player.rect.centery - cy) <= rad:
            if self.player.take_damage(1):
                self.camera.trigger_shake(0.22, 6)
                self.hit_blur.trigger(1.1)

        self._rebuild_solid_rects()

    @property
    def is_wasted(self) -> bool:
        return self.wasted.active

    def _begin_wasted(self) -> None:
        """Lock player controls, flush queued bursts, and enter GTA slow-mo WASTED sequence."""
        self.player.burst_remaining = 0
        self.player.invuln_timer = 0.0
        self.player.hit_flash_timer = 0.0
        self.player.animator.set_state("death", force_reset=True)
        self.hit_blur.blur_timer = 0.0
        self.hit_blur.hitstop_timer = 0.0
        self.wasted.trigger()

    def _update_wasted_world(self, sim_dt: float) -> None:
        """Step world objects, enemies, bullets, and player collapse cleanly in slow-motion."""
        self.player.burst_remaining = 0
        self.player.animator.update(sim_dt)
        self.player.motion_trail.update(sim_dt)
        self.camera.update(sim_dt, self.player.x, self.player.y)
        if sim_dt <= 0.0:
            return
        for trap in self.traps:
            trap.update(sim_dt)
        for m in self.machineries:
            m.update(sim_dt)
        for crate in self.crates:
            crate.update(sim_dt)
        for enemy in self.enemies:
            enemy.update(sim_dt, self.player, self.solid_rects, self.playfield, self.bullets)
        for bullet in self.bullets:
            hit_wall = bullet.update(sim_dt, self.static_solids, self.playfield)
            if hit_wall and len(self.vfx) < settings.MAX_ACTIVE_VFX:
                self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
        self.bullets = [b for b in self.bullets if b.alive]
        for fx in self.vfx:
            fx.update(sim_dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

    # -----------------------------------------------------------------------
    # Events & Simulation Update
    # -----------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Handle weapon switching, abilities, aim, or WASTED death prompts."""
        if self.wasted.active:
            return self.wasted.handle_event(event)

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB and self.tutorial_phase:
                self._start_level1_combat()
            elif event.key == pygame.K_SPACE:
                self.mouse_aim_active = False
            elif event.key == pygame.K_q:
                self.player.switch_weapon()
                if self.tutorial_phase and self.tutorial is not None and self.tutorial.step_idx == 2:
                    self.tutorial.advance()
            elif event.key in (pygame.K_e, pygame.K_LSHIFT):
                if event.key == pygame.K_LSHIFT and self.player.is_jett_active:
                    self.player.trigger_jett_dash(self.vfx)
                else:
                    activated = self.player.trigger_ability(
                        self.abilities, self.solid_rects, self.playfield, self.vfx
                    )
                    if activated and self.tutorial_phase and self.tutorial is not None and self.tutorial.step_idx == 3:
                        self.tutorial.advance()
        elif event.type == pygame.MOUSEMOTION:
            if self.viewport_rect.collidepoint(event.pos):
                self.mouse_aim_active = True
                self.mouse_pos = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.viewport_rect.collidepoint(event.pos):
                self.mouse_aim_active = True
                self.mouse_pos = event.pos
            elif event.button == 3:
                self.player.switch_weapon()
                if self.tutorial_phase and self.tutorial is not None and self.tutorial.step_idx == 2:
                    self.tutorial.advance()
        elif event.type == pygame.MOUSEWHEEL:
            self.player.switch_weapon()
            if self.tutorial_phase and self.tutorial is not None and self.tutorial.step_idx == 2:
                self.tutorial.advance()
        return None

    def trigger_shake(self, duration: float = 0.16, intensity: int = 5) -> None:
        self.camera.trigger_shake(duration, intensity)

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        """Advance level simulation by dt. Returns 'cleared' or None (death runs WASTED sequence)."""
        if self.wasted.active:
            sim_dt = self.wasted.update(dt)
            self._update_wasted_world(sim_dt)
            return None

        sim_dt = self.hit_blur.step_timers(dt)
        if sim_dt <= 0.0:
            self.camera.update(dt, self.player.x, self.player.y)
            return None
        dt = sim_dt

        if self.hint_timer > 0.0:
            self.hint_timer = max(0.0, self.hint_timer - dt)
        if self.callout_timer > 0.0:
            self.callout_timer = max(0.0, self.callout_timer - dt)
        self.intro_badge.update(dt)
        self._portal_glow_timer += dt
        if self.tutorial is not None and self.tutorial.update(dt):
            self._start_level1_combat()

        prev_px, prev_py = self.player.x, self.player.y
        prev_bullets = len(self.bullets)
        prev_ab_cd = self.player.ability_cooldown
        prev_weapon_slot = self.player.weapon_slot

        mouse_buttons = pygame.mouse.get_pressed()
        mouse_firing = bool(mouse_buttons[0])
        if mouse_pos is not None and self.viewport_rect.collidepoint(mouse_pos):
            if mouse_firing:
                self.mouse_aim_active = True
            if self.mouse_aim_active:
                self.mouse_pos = mouse_pos
        elif mouse_firing:
            mouse_firing = False

        world_mouse = self.camera.screen_to_world(self.mouse_pos) if self.mouse_aim_active else None

        # 1. Traps, Props, Pickups & Exit Portal
        for trap in self.traps:
            trap.update(dt)
        for m in self.machineries:
            m.update(dt)
        for crate in self.crates:
            crate.update(dt)
        for barrel in list(self.barrels):
            if barrel.update(dt):
                self._detonate_barrel(barrel)
        for p in self.pickups:
            p.update(dt)
            if p.alive and self.player.rect.colliderect(p.rect):
                if self.player.heal(settings.MEDKIT_HEAL_AMOUNT):
                    p.alive = False
                    if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(p.x, p.y, "deflect", self.assets))
        self.pickups = [p for p in self.pickups if p.alive]
        if self.portal:
            self.portal.update(dt)

        # 2. Player (with world-space mouse aim!)
        self.player.update(
            dt, keys, self.solid_rects, self.playfield,
            self.enemies, self.bullets, self.vfx,
            mouse_pos=world_mouse,
            mouse_firing=mouse_firing,
        )
        self.camera.update(dt, self.player.x, self.player.y)

        # 3. Active Summons & Meteors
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
                    self.hit_blur.trigger(1.0)

        # 5. Enemies & contact damage
        for enemy in self.enemies:
            enemy.update(dt, self.player, self.solid_rects, self.playfield, self.bullets)
            if not enemy.dying and enemy.alive and self.player.rect.colliderect(enemy.rect):
                if self.player.take_damage(enemy.contact_damage):
                    self.trigger_shake(0.18, 5)
                    self.hit_blur.trigger(1.0)

        # 6. Bullets & collisions (static walls, crates, barrels, enemies, player)
        props_changed = False
        for bullet in self.bullets:
            hit_wall = bullet.update(dt, self.static_solids, self.playfield)
            if hit_wall:
                if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                    self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                continue
            if not bullet.alive:
                continue

            # Check hit against Destructible Crates
            hit_prop = False
            for crate in self.crates:
                if crate.alive and bullet.rect.colliderect(crate.rect):
                    bullet.alive = False
                    hit_prop = True
                    if crate.take_damage(bullet.damage, self.vfx):
                        props_changed = True
                        if random.random() < settings.CRATE_HEART_DROP_CHANCE:
                            self.pickups.append(HeartPickup(crate.rect.centerx, crate.rect.centery, self.assets))
                    elif len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                    break
            if hit_prop:
                continue

            # Check hit against Explosive Barrels
            for barrel in list(self.barrels):
                if barrel.alive and bullet.rect.colliderect(barrel.rect):
                    bullet.alive = False
                    hit_prop = True
                    if barrel.take_damage(bullet.damage):
                        self._detonate_barrel(barrel)
                        props_changed = True
                    elif len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                    break
            if hit_prop:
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
                        bullet.register_hit(eid)
                        if not bullet.alive:
                            break
            else:
                if bullet.rect.colliderect(self.player.rect):
                    bullet.alive = False
                    if self.player.take_damage(bullet.damage):
                        self.trigger_shake(0.18, 5)
                        self.hit_blur.trigger(1.0)
                    if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))

        if props_changed:
            self.crates = [c for c in self.crates if c.alive]
            self.barrels = [b for b in self.barrels if b.alive]
            self._rebuild_solid_rects()

        if self.tutorial_phase and self.tutorial is not None:
            prev_step = self.tutorial.step_idx
            if prev_step == 0 and (abs(self.player.x - prev_px) > 0.5 or abs(self.player.y - prev_py) > 0.5):
                self.tutorial.advance()
            elif prev_step == 1 and (len(self.bullets) > prev_bullets or self.player.attack_anim_timer > 0.0):
                self.tutorial.advance()
            elif prev_step == 2 and self.player.weapon_slot != prev_weapon_slot:
                self.tutorial.advance()
            elif prev_step == 3 and self.player.ability_cooldown > prev_ab_cd:
                self.tutorial.advance()
            elif prev_step == 4 and (props_changed or (not self.crates and not self.barrels)):
                self.tutorial.advance()
            if self.tutorial.step_idx == 3 and prev_step != 3:
                self.player.ability_cooldown = 0.0

        # 7. Prune finished entities & VFX
        self.enemies = [e for e in self.enemies if e.alive]
        self.bullets = [b for b in self.bullets if b.alive]
        for fx in self.vfx:
            fx.update(dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

        if self.player.lives <= 0:
            self._begin_wasted()
            return None

        is_low = self.low_hp_overlay.update(dt, self.player.hp, self.player.max_hp)
        self.assets.set_low_hp_muffle(is_low)

        # 8. Wave progression with 0.8s red floor spawn telegraphs & Exit Portal activation
        if not self.tutorial_phase:
            living_enemies = [e for e in self.enemies if not e.dying]
            if not living_enemies and not self.room_cleared:
                if self.current_wave_idx + 1 < self.total_waves:
                    if not self.pending_spawns:
                        self.pending_spawns = self._plan_wave_spawns(self.current_wave_idx + 1)
                        self.wave_delay_timer = 0.80
                        self.callout_text = f"WAVE {self.current_wave_idx + 2} / {self.total_waves} INCOMING!"
                        self.callout_timer = 1.8
                    else:
                        self.wave_delay_timer -= dt
                        if self.wave_delay_timer <= 0.0:
                            self.current_wave_idx += 1
                            for e_type, sx, sy in self.pending_spawns:
                                self.enemies.append(Enemy(e_type, (sx, sy), self.assets, self.enemy_damage_mult))
                            self.pending_spawns = []
                else:
                    self.room_cleared = True
                    if self.portal:
                        self.portal.activate()
                    self.assets.play_sfx("portal_open")
                    if self.tutorial is not None:
                        self.tutorial.show_clear_prompt()
                    else:
                        self.callout_text = "SECTOR CLEAR — ENTER PORTAL!"
                        self.callout_timer = 4.0

        if self.room_cleared and self.portal and self.player.rect.colliderect(self.portal.trigger_rect):
            return "cleared"

        return None

    # -----------------------------------------------------------------------
    # Rendering (Clipped Scrolled World + Pinned Top HUD & Loadout Plate)
    # -----------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        if self.wasted.active:
            self._draw_scene(self.wasted.world_surf, is_wasted=True)
            offset = self.camera.get_offset()
            focus = (self.player.x + offset[0], self.player.y + offset[1])
            self.wasted.draw_composite(surface, focus, self.viewport_rect)
            return
        self._draw_scene(surface, is_wasted=False)

    def _draw_scene(self, surface: pygame.Surface, is_wasted: bool = False) -> None:
        surface.fill(settings.COLOR_OUTLINE)
        offset = self.camera.get_offset()
        view_rect = self.camera.get_view_rect()
        ts = settings.TILE_SIZE

        surface.set_clip(self.viewport_rect)

        # 1. Floor tiles (culled to camera view)
        floor_tiles = self.assets.tiles["floors"]
        min_c = max(0, view_rect.left // ts)
        max_c = min(self.map_cols - 1, view_rect.right // ts + 1)
        min_r = max(0, (view_rect.top - settings.HUD_HEIGHT) // ts)
        max_r = min(self.map_rows - 1, (view_rect.bottom - settings.HUD_HEIGHT) // ts + 1)
        for row_idx in range(min_r, max_r + 1):
            y = settings.HUD_HEIGHT + row_idx * ts + offset[1]
            floor_row = self.floor_grid[row_idx]
            for col_idx in range(min_c, max_c + 1):
                x = col_idx * ts + offset[0]
                surface.blit(floor_tiles[floor_row[col_idx]], (x, y))

        # 1b. Architectural Wall Drop Shadows (2.5D depth along southern & eastern wall edges)
        draw_wall_drop_shadows(
            surface, self.assets, self._wall_shadows_south, self._wall_shadows_east, offset, view_rect
        )

        # 2. Floor traps, Exit Portal, Pickups & Wave Spawn Telegraphs
        for trap in self.traps:
            if view_rect.colliderect(trap.rect):
                trap.draw(surface, offset)
        if self.portal:
            if self.portal.active:
                glow_idx = int(self._portal_glow_timer * 5.0) % len(self.assets.portal_glow_frames)
                glow_img = self.assets.portal_glow_frames[glow_idx]
                surface.blit(
                    glow_img,
                    glow_img.get_rect(
                        center=(self.portal.rect.centerx + offset[0], self.portal.rect.centery + offset[1])
                    ),
                )
            self.portal.draw(surface, offset)
        for p in self.pickups:
            p.draw(surface, offset)

        if self.pending_spawns:
            pulse = int(abs(math.sin(self.wave_delay_timer * 14.0)) * 8)
            for _, sx, sy in self.pending_spawns:
                pygame.draw.circle(
                    surface, settings.COLOR_CRIMSON,
                    (int(sx) + offset[0], int(sy) + offset[1]), 14 + pulse, 2,
                )

        # 3. Solid walls, cover, machinery, crates & explosive barrels
        for rect, variant in self.wall_tiles:
            if view_rect.colliderect(rect):
                surface.blit(self.assets.tiles["walls"][variant], (rect.x + offset[0], rect.y + offset[1]))
        for rect, cover_kind in self.cover_tiles:
            if view_rect.colliderect(rect):
                surface.blit(self.assets.tiles[cover_kind], (rect.x + offset[0], rect.y + offset[1]))
        for m in self.machineries:
            if view_rect.colliderect(m.rect):
                m.draw(surface, offset)
        for crate in self.crates:
            if view_rect.colliderect(crate.rect):
                crate.draw(surface, offset)
        for barrel in self.barrels:
            if view_rect.colliderect(barrel.rect):
                barrel.draw(surface, offset)

        # 4. Ability ground visuals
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

        # 9. Off-screen enemy & unlocked portal directional indicators + optional mouse crosshair
        offscreen_targets = [
            (float(e.rect.centerx), float(e.rect.centery), False)
            for e in self.enemies
            if e.alive and not e.dying
        ]
        portal_target = (
            (float(self.portal.rect.centerx), float(self.portal.rect.centery))
            if (self.room_cleared and self.portal is not None)
            else None
        )
        if offscreen_targets or portal_target is not None:
            draw_offscreen_indicators(
                surface,
                self.camera,
                offscreen_targets,
                settings.HUD_HEIGHT,
                portal_target=portal_target,
                font_small=self.assets.fonts["small"],
                pulse=self._portal_glow_timer,
            )

        if self.mouse_aim_active and self.viewport_rect.collidepoint(self.mouse_pos):
            draw_pixel_crosshair(surface, self.mouse_pos)

        surface.set_clip(None)
        if not is_wasted:
            # Impact Hit Blur applied over world viewport ONLY (HUD & HP bar drawn after stay razor-sharp!)
            self.hit_blur.draw(surface, self.viewport_rect)
            self.low_hp_overlay.draw(surface)

        # 10. Pinned Top 64px HUD, Loadout Plate, Intro Badge & Level 1 Tutorial
        self._draw_hud(surface)
        self.player.draw_loadout_hud(surface)
        if self.player.god_mode:
            gm_surf = self.assets.fonts["small"].render("GOD MODE ON", True, settings.COLOR_AMBER)
            gm_rect = gm_surf.get_rect(bottomright=(settings.SCREEN_WIDTH - 14, settings.SCREEN_HEIGHT - 14)).inflate(14, 8)
            pygame.draw.rect(surface, (28, 20, 14), gm_rect)
            pygame.draw.rect(surface, settings.COLOR_AMBER, gm_rect, 1)
            surface.blit(gm_surf, gm_surf.get_rect(center=gm_rect.center))
        self.intro_badge.draw(surface)
        if self.tutorial is not None:
            self.tutorial.draw(surface)

        # 11. Brief mechanic hint / wave callout banner (suppressed while TutorialBanner is visible)
        banner_text = ""
        banner_col = settings.COLOR_CYAN
        if self.tutorial is None or not self.tutorial.active:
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

        # Left Plate: Stacked Crimson HP Bar & Metallic Silver Shield Bar
        draw_hp_shield_bars(
            surface,
            self._hud_left_plate,
            self.player.hp,
            self.player.max_hp,
            self.player.shield,
            self.player.max_shield,
            self.player.char_cfg["accent"],
            self.assets.fonts["small"],
        )

        # Center Plate: Chamber Name + Wave Badge
        center_border = settings.COLOR_CYAN if self.room_cleared else settings.COLOR_WALL_TOP
        draw_hud_plate(surface, self._hud_center_plate, center_border)
        title_str = f"LV {self.level_num} — {self.config['name'].upper()}"
        title_surf = self.assets.fonts["hud"].render(title_str, True, settings.COLOR_WHITE)
        surface.blit(title_surf, (self._hud_center_plate.x + 14, self._hud_center_plate.y + 13))

        if self.room_cleared:
            badge_str, badge_col, badge_bg = "PORTAL OPEN", settings.COLOR_CYAN, (16, 42, 54)
        elif self.tutorial_phase:
            badge_str, badge_col, badge_bg = "TUTORIAL", settings.COLOR_CYAN, (16, 42, 54)
        else:
            badge_str, badge_col, badge_bg = f"WAVE {self.current_wave_idx + 1}/{self.total_waves}", settings.COLOR_AMBER, (36, 30, 22)
        badge_txt = self.assets.fonts["small"].render(badge_str, True, badge_col)
        badge_rect = pygame.Rect(0, 0, badge_txt.get_width() + 16, 24)
        badge_rect.midright = (self._hud_center_plate.right - 10, self._hud_center_plate.centery - 1)
        pygame.draw.rect(surface, badge_bg, badge_rect)
        pygame.draw.rect(surface, badge_col, badge_rect, 1)
        surface.blit(badge_txt, badge_txt.get_rect(center=badge_rect.center))

        # Right Plate: Hostiles Counter (or TUTORIAL) + [ESC] Pause badge
        draw_hud_plate(surface, self._hud_right_plate, settings.COLOR_WALL_TOP)
        if self.tutorial_phase:
            enemy_surf = self.assets.fonts["hud"].render("TUTORIAL", True, settings.COLOR_CYAN)
        else:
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

"""
Final Boss Fight arena scene controller for Rise and Shoot.

Features:
- Extended 24x16 Command Chamber with smooth scrolling Camera & interactive props
- Cinematic Intro Cutscene with animated Jared close-up portrait & typewriter lines
- 3-Phase Jaredian General (Human Pistol -> Mech Missiles -> Overdrive Assault)
- Boss "Groom" ability banner & live 15s countdown bar beneath Boss Health Bar
- Boss defeat loot drop ("Jared's Mask") -> walk over to claim -> Victory!
"""

import math
import random
import pygame

from core import settings
from core.camera import Camera
from entities.abilities import AbilityManager
from entities.enemies import Enemy, JaredianGeneral
from entities.player import Player
from entities.world_objects import (
    AerialMissileStrike,
    Bullet,
    DestructibleCrate,
    ExplosiveBarrel,
    HeartPickup,
    JaredsMaskDrop,
    MachineryProp,
    OneShotVFX,
)
from ui.widgets import (
    LevelIntroBadge,
    LowHealthOverlay,
    draw_beveled_panel,
    draw_hp_shield_bars,
    draw_hud_plate,
    draw_offscreen_indicators,
    draw_pixel_crosshair,
)


# ---------------------------------------------------------------------------
# Final Boss Chamber Scene Controller
# ---------------------------------------------------------------------------
class BossFight:
    """Final Boss Chamber controller with Intro Cutscene, 3-Phase Boss, Groom & Mask Drop."""

    CUTSCENE_LINES = [
        ("talk_idle", "What can you offer?"),
        ("talk_gesture", "It's time to rise and shine, my love."),
    ]
    LINE_AUTO_ADVANCE = 2.8

    def __init__(
        self,
        assets,
        char_id: str = settings.DEFAULT_CHARACTER,
        starting_hp: float | None = None,
    ) -> None:
        self.assets = assets
        self.char_id = char_id

        grid = settings.BOSS_ARENA_GRID
        self.map_rows = len(grid)
        self.map_cols = len(grid[0])
        self.map_w = self.map_cols * settings.TILE_SIZE
        self.map_h = self.map_rows * settings.TILE_SIZE

        self.viewport_rect = pygame.Rect(
            0, settings.HUD_HEIGHT, settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT - settings.HUD_HEIGHT
        )
        self.playfield = pygame.Rect(0, settings.HUD_HEIGHT, self.map_w, self.map_h)
        self.camera = Camera(self.map_w, self.map_h)

        self.wall_tiles: list[tuple[pygame.Rect, int]] = []
        self.cover_tiles: list[pygame.Rect] = []
        self.static_solids: list[pygame.Rect] = []
        self.solid_rects: list[pygame.Rect] = []
        self.machineries: list[MachineryProp] = []
        self.crates: list[DestructibleCrate] = []
        self.barrels: list[ExplosiveBarrel] = []
        self.pickups: list[HeartPickup] = []
        player_spawn = (self.map_w / 2.0, settings.HUD_HEIGHT + settings.TILE_SIZE * 12.5)

        ts = settings.TILE_SIZE
        mach_types = ("generator", "server", "turbine")
        for r_idx, row_str in enumerate(grid):
            for c_idx, ch in enumerate(row_str):
                rect = pygame.Rect(c_idx * ts, settings.HUD_HEIGHT + r_idx * ts, ts, ts)
                if ch == "#":
                    self.wall_tiles.append((rect, 2 if (c_idx + r_idx) % 4 == 0 else 0))
                    self.static_solids.append(rect)
                elif ch == "C":
                    self.cover_tiles.append(rect)
                    self.static_solids.append(rect)
                elif ch == "M":
                    prop = MachineryProp(c_idx, r_idx, mach_types[(r_idx + c_idx) % 3], assets)
                    self.machineries.append(prop)
                    self.static_solids.append(prop.rect)
                elif ch == "B":
                    self.crates.append(DestructibleCrate(c_idx, r_idx, assets))
                elif ch == "X":
                    self.barrels.append(ExplosiveBarrel(c_idx, r_idx, assets))
                elif ch == "P":
                    player_spawn = (float(rect.centerx), float(rect.centery))

        self._rebuild_solid_rects()

        self.player = Player(player_spawn, assets, char_id=char_id, starting_hp=starting_hp)
        self.abilities = AbilityManager(assets)
        self.boss = JaredianGeneral((self.map_w / 2.0, settings.HUD_HEIGHT + ts * 3.8), assets)
        self.minions: list[Enemy] = []
        self.pending_minion_spawns: list[list] = []  # [e_type, x, y, timer]
        self.aerial_strikes: list[AerialMissileStrike] = []
        self.bullets: list[Bullet] = []
        self.vfx: list[OneShotVFX] = []

        # Sub-state machine: "CUTSCENE" -> "COMBAT" -> "LOOT_DROP" -> "LOOT_CLAIMED"
        self.sub_state = "CUTSCENE"
        self.cutscene_idx = 0
        self.cutscene_timer = 0.0
        self.cutscene_chars = 0
        self.cutscene_blip_timer = 0.0
        self.cutscene_anim = assets.create_animator("jared_cutscene", default_state="talk_idle")
        self.camera.snap_to(self.boss.x, self.boss.y)

        # Loot drop state
        self.mask_drop: JaredsMaskDrop | None = None
        self.claim_banner_timer = 0.0

        self.callout_text = ""
        self.callout_timer = 0.0
        self.intro_badge: LevelIntroBadge | None = None
        self.mouse_aim_active = False
        self.mouse_pos = (settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2)
        self.low_hp_overlay = LowHealthOverlay(self.player.hp, self.player.max_hp)
        assets.set_low_hp_muffle(False, immediate=True)

        self._hud_left_plate = pygame.Rect(10, 8, 224, 46)
        self._hud_center_plate = pygame.Rect(246, 6, 534, 50)
        self._hud_right_plate = pygame.Rect(792, 8, 158, 46)

    def _rebuild_solid_rects(self) -> None:
        self.solid_rects = list(self.static_solids)
        for c in self.crates:
            if c.alive:
                self.solid_rects.append(c.rect)
        for b in self.barrels:
            if b.alive:
                self.solid_rects.append(b.rect)

    # -----------------------------------------------------------------------
    # Cutscene Control & Events
    # -----------------------------------------------------------------------
    def _advance_cutscene(self) -> None:
        if self.sub_state != "CUTSCENE":
            return
        full_text = self.CUTSCENE_LINES[self.cutscene_idx][1]
        if self.cutscene_chars < len(full_text):
            self.cutscene_chars = len(full_text)
            return
        self.cutscene_idx += 1
        if self.cutscene_idx >= len(self.CUTSCENE_LINES):
            self.sub_state = "COMBAT"
            self.callout_text = "FINAL ENCOUNTER: JAREDIAN GENERAL — PHASE 1"
            self.callout_timer = 2.4
            self.assets.play_sfx("boss_phase")
            self.intro_badge = LevelIntroBadge(
                tag="FINAL SECTOR",
                title="JAREDIAN GENERAL",
                subtitle="Phase 1 — The Reckoning",
                fonts=self.assets.fonts,
                accent_color=settings.COLOR_CRIMSON,
                center_y=166,
            )
        else:
            self.cutscene_timer = 0.0
            self.cutscene_chars = 0
            anim_state = self.CUTSCENE_LINES[self.cutscene_idx][0]
            self.cutscene_anim.set_state(anim_state, force_reset=True)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.sub_state == "CUTSCENE":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._advance_cutscene()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._advance_cutscene()
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.mouse_aim_active = False
            elif event.key == pygame.K_q:
                self.player.switch_weapon()
            elif event.key in (pygame.K_e, pygame.K_LSHIFT):
                if event.key == pygame.K_LSHIFT and self.player.is_jett_active:
                    self.player.trigger_jett_dash(self.vfx)
                else:
                    self.player.trigger_ability(self.abilities, self.solid_rects, self.playfield, self.vfx)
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
        elif event.type == pygame.MOUSEWHEEL:
            self.player.switch_weapon()

    def trigger_shake(self, duration: float = 0.2, intensity: int = 6) -> None:
        self.camera.trigger_shake(duration, intensity)

    def _on_boss_phase_change(self) -> None:
        self.trigger_shake(0.35, 8)
        if self.boss.hp > 0:
            if self.boss.phase == 2:
                self.callout_text = "PHASE 2 — JARED BOARDED THE BATTLE MECH!"
            elif self.boss.phase == 3:
                self.callout_text = "PHASE 3 — OVERDRIVE PROTOCOL ENGAGED!"
            else:
                self.callout_text = f"JAREDIAN GENERAL — PHASE {self.boss.phase}!"
            self.callout_timer = 2.6

    def _detonate_barrel(self, barrel: ExplosiveBarrel) -> None:
        if not barrel.alive:
            return
        barrel.alive = False
        cx, cy = float(barrel.rect.centerx), float(barrel.rect.centery)
        rad = settings.BARREL_EXPLODE_RADIUS
        dmg = float(settings.BARREL_EXPLODE_DAMAGE)

        self.assets.play_sfx("barrel_explode")
        self.trigger_shake(0.28, 7)
        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
            self.vfx.append(OneShotVFX(cx, cy, "barrel_explode", self.assets))

        if not self.boss.dying and self.boss.alive:
            if math.hypot(self.boss.rect.centerx - cx, self.boss.rect.centery - cy) <= rad + 26.0:
                if self.boss.take_damage(dmg, self.vfx):
                    self._on_boss_phase_change()

        for m in self.minions:
            if not m.dying and m.alive and math.hypot(m.rect.centerx - cx, m.rect.centery - cy) <= rad:
                m.take_damage(dmg, self.vfx)

        for crate in self.crates:
            if crate.alive and math.hypot(crate.rect.centerx - cx, crate.rect.centery - cy) <= rad:
                if crate.take_damage(dmg, self.vfx) and random.random() < settings.CRATE_HEART_DROP_CHANCE:
                    self.pickups.append(HeartPickup(crate.rect.centerx, crate.rect.centery, self.assets))

        for other in self.barrels:
            if other.alive and other is not barrel:
                if math.hypot(other.rect.centerx - cx, other.rect.centery - cy) <= rad:
                    other.ignite(settings.BARREL_CHAIN_FUSE)

        if math.hypot(self.player.rect.centerx - cx, self.player.rect.centery - cy) <= rad:
            if self.player.take_damage(1):
                self.trigger_shake(0.22, 6)

        self._rebuild_solid_rects()

    def _explode_missile(self, bullet: Bullet) -> None:
        """Detonate an explosive Boss missile with blast radius damage."""
        self.assets.play_sfx("barrel_explode")
        self.trigger_shake(0.18, 5)
        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "barrel_explode", self.assets))
        dist = math.hypot(self.player.rect.centerx - bullet.x, self.player.rect.centery - bullet.y)
        if dist <= bullet.explosive_radius:
            if self.player.take_damage(int(bullet.damage)):
                self.trigger_shake(0.22, 6)

    # -----------------------------------------------------------------------
    # Simulation Update
    # -----------------------------------------------------------------------
    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        if self.callout_timer > 0.0:
            self.callout_timer = max(0.0, self.callout_timer - dt)
        if self.intro_badge is not None:
            self.intro_badge.update(dt)

        for m in self.machineries:
            m.update(dt)

        # 1. Cinematic Boss Intro Cutscene
        if self.sub_state == "CUTSCENE":
            self.assets.set_low_hp_muffle(False)
            self.camera.update(dt, self.boss.x, self.boss.y, smoothness=6.0)
            self.boss.animator.update(dt)
            self.cutscene_anim.update(dt)
            self.cutscene_timer += dt
            full_text = self.CUTSCENE_LINES[self.cutscene_idx][1]
            prev_chars = self.cutscene_chars
            self.cutscene_chars = min(len(full_text), int(self.cutscene_timer * 32.0))
            if self.cutscene_chars > prev_chars:
                self.cutscene_blip_timer -= dt
                if self.cutscene_blip_timer <= 0.0:
                    self.assets.play_sfx("boss_talk")
                    self.cutscene_blip_timer = 0.08
            if self.cutscene_timer >= self.LINE_AUTO_ADVANCE:
                self._advance_cutscene()
            return None

        # 2. Post-Claim Celebration Banner -> Victory
        if self.sub_state == "LOOT_CLAIMED":
            self.assets.set_low_hp_muffle(False, immediate=True)
            self.claim_banner_timer -= dt
            for fx in self.vfx:
                fx.update(dt)
            self.vfx = [fx for fx in self.vfx if fx.alive]
            self.camera.update(dt, self.player.x, self.player.y)
            if self.claim_banner_timer <= 0.0:
                return "victory"
            return None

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

        # 3. Loot Drop Sub-State: Player walks over Jared's Mask to claim!
        if self.sub_state == "LOOT_DROP":
            self.low_hp_overlay.update(dt, self.player.max_hp, self.player.max_hp)
            self.assets.set_low_hp_muffle(False)
            self.player.update(
                dt, keys, self.solid_rects, self.playfield,
                [], self.bullets, self.vfx,
                mouse_pos=world_mouse, mouse_firing=False,
            )
            self.camera.update(dt, self.player.x, self.player.y)
            if self.mask_drop is not None:
                self.mask_drop.update(dt)
                if self.player.rect.colliderect(self.mask_drop.rect):
                    self.mask_drop.claimed = True
                    self.sub_state = "LOOT_CLAIMED"
                    self.claim_banner_timer = 1.5
                    self.callout_text = "OBTAINED: JARED'S MASK!"
                    self.callout_timer = 1.6
                    self.assets.play_sfx("mask_pickup")
                    if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                        self.vfx.append(OneShotVFX(self.mask_drop.x, self.mask_drop.y, "deflect", self.assets))
            for fx in self.vfx:
                fx.update(dt)
            self.vfx = [fx for fx in self.vfx if fx.alive]
            return None

        # 4. Active Combat Sub-State
        all_targets = [self.boss] + self.minions
        if self.player.update(
            dt, keys, self.solid_rects, self.playfield,
            all_targets, self.bullets, self.vfx,
            mouse_pos=world_mouse,
            mouse_firing=mouse_firing,
        ):
            self._on_boss_phase_change()

        self.camera.update(dt, self.player.x, self.player.y)

        ab_shake, ab_phase = self.abilities.update(
            dt, all_targets, self.solid_rects, self.playfield, self.bullets, self.vfx
        )
        if ab_shake:
            self.trigger_shake(0.12, 3)
        if ab_phase:
            self._on_boss_phase_change()

        self.boss.update(dt, self.player, self.solid_rects, self.playfield, self.bullets, self.minions)
        if self.boss.groom_just_triggered:
            self.boss.groom_just_triggered = False
            self.callout_text = "JARED USED GROOM! (+HP / DMG / SPD — 15s)"
            self.callout_timer = 2.8
            self.trigger_shake(0.24, 6)

        # Drain Boss Aerial Sky-Drop Missile Barrage queue
        if self.boss.pending_aerial_strikes:
            self.aerial_strikes.extend(self.boss.pending_aerial_strikes)
            self.boss.pending_aerial_strikes.clear()

        # Drain Boss Minion Reinforcement queue into 0.8s red floor spawn telegraphs
        if self.boss.pending_minion_spawns:
            for e_type, sx, sy in self.boss.pending_minion_spawns:
                test_r = pygame.Rect(0, 0, 32, 32)
                test_r.center = (int(sx), int(sy))
                if any(test_r.colliderect(s) for s in self.solid_rects):
                    sx, sy = self.boss.x, min(self.playfield.bottom - 96.0, self.boss.y + 64.0)
                self.pending_minion_spawns.append([e_type, sx, sy, 0.80])
            self.boss.pending_minion_spawns.clear()

        # Update telegraphed minion spawns
        still_pending: list[list] = []
        for entry in self.pending_minion_spawns:
            entry[3] -= dt
            if entry[3] <= 0.0:
                self.minions.append(Enemy(entry[0], (entry[1], entry[2]), self.assets))
            else:
                still_pending.append(entry)
        self.pending_minion_spawns = still_pending

        # Update Aerial Sky-Drop Missiles & handle ground impact explosions
        for strike in self.aerial_strikes:
            if strike.update(dt):
                self.assets.play_sfx("meteor_impact")
                self.trigger_shake(0.20, 6)
                if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                    self.vfx.append(OneShotVFX(strike.tx, strike.ty, "barrel_explode", self.assets))
                if math.hypot(self.player.rect.centerx - strike.tx, self.player.rect.centery - strike.ty) <= strike.aoe_radius:
                    if self.player.take_damage(strike.damage):
                        self.trigger_shake(0.24, 6)
        self.aerial_strikes = [s for s in self.aerial_strikes if s.alive]

        if not self.boss.dying and self.boss.alive and self.player.rect.colliderect(self.boss.rect):
            contact_dmg = 2 if (self.boss.phase >= 2 and self.boss.dash_state == "dash") else 1
            if self.player.take_damage(contact_dmg):
                self.trigger_shake(0.20, 6)

        for minion in self.minions:
            minion.update(dt, self.player, self.solid_rects, self.playfield, self.bullets)
            if not minion.dying and minion.alive and self.player.rect.colliderect(minion.rect):
                if self.player.take_damage(minion.contact_damage):
                    self.trigger_shake(0.16, 4)

        props_changed = False
        for bullet in self.bullets:
            hit_wall = bullet.update(
                dt, self.static_solids, self.playfield,
                homing_target=self.player if bullet.owner == "enemy" else None,
            )
            if hit_wall:
                if bullet.explosive_radius > 0.0:
                    self._explode_missile(bullet)
                elif len(self.vfx) < settings.MAX_ACTIVE_VFX:
                    self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                continue
            if not bullet.alive:
                continue

            # Destructible Crates & Explosive Barrels
            hit_prop = False
            for crate in self.crates:
                if crate.alive and bullet.rect.colliderect(crate.rect):
                    bullet.alive = False
                    hit_prop = True
                    if bullet.explosive_radius > 0.0:
                        self._explode_missile(bullet)
                    if crate.take_damage(bullet.damage, self.vfx):
                        props_changed = True
                        if random.random() < settings.CRATE_HEART_DROP_CHANCE:
                            self.pickups.append(HeartPickup(crate.rect.centerx, crate.rect.centery, self.assets))
                    break
            if hit_prop:
                continue

            for barrel in list(self.barrels):
                if barrel.alive and bullet.rect.colliderect(barrel.rect):
                    bullet.alive = False
                    hit_prop = True
                    if barrel.take_damage(bullet.damage):
                        self._detonate_barrel(barrel)
                        props_changed = True
                    break
            if hit_prop:
                continue

            if bullet.owner == "player":
                if not self.boss.dying and self.boss.alive and bullet.rect.colliderect(self.boss.rect):
                    bid = id(self.boss)
                    if not (bullet.pierce and bid in bullet.hit_ids):
                        phase_changed = self.boss.take_damage(bullet.damage, self.vfx)
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                        if phase_changed:
                            self._on_boss_phase_change()
                        bullet.register_hit(bid)
                        if not bullet.alive:
                            continue

                for minion in self.minions:
                    if not minion.dying and minion.alive and bullet.rect.colliderect(minion.rect):
                        mid = id(minion)
                        if bullet.pierce and mid in bullet.hit_ids:
                            continue
                        minion.take_damage(bullet.damage, self.vfx)
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
                        bullet.register_hit(mid)
                        if not bullet.alive:
                            break
            else:
                if bullet.rect.colliderect(self.player.rect):
                    bullet.alive = False
                    if bullet.explosive_radius > 0.0:
                        self._explode_missile(bullet)
                    else:
                        if self.player.take_damage(int(bullet.damage)):
                            self.trigger_shake(0.20, 6)
                        if len(self.vfx) < settings.MAX_ACTIVE_VFX:
                            self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))

        if props_changed:
            self.crates = [c for c in self.crates if c.alive]
            self.barrels = [b for b in self.barrels if b.alive]
            self._rebuild_solid_rects()

        self.minions = [m for m in self.minions if m.alive]
        self.bullets = [b for b in self.bullets if b.alive]
        for fx in self.vfx:
            fx.update(dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

        if self.player.lives <= 0:
            self.assets.set_low_hp_muffle(False, immediate=True)
            return "game_over"

        is_low = self.low_hp_overlay.update(dt, self.player.hp, self.player.max_hp)
        self.assets.set_low_hp_muffle(is_low)

        # Boss Defeated -> Drop Jared's Mask on the arena floor!
        if not self.boss.alive and self.sub_state == "COMBAT":
            self.sub_state = "LOOT_DROP"
            self.minions.clear()
            self.pending_minion_spawns.clear()
            self.aerial_strikes.clear()
            self.bullets.clear()
            self.mask_drop = JaredsMaskDrop(self.boss.x, self.boss.y, self.assets)
            self.callout_text = "JAREDIAN GENERAL DEFEATED! CLAIM JARED'S MASK!"
            self.callout_timer = 4.0

        return None

    # -----------------------------------------------------------------------
    # Rendering (Command Chamber, Cutscene Overlay, Boss Health Bar & Groom Bar)
    # -----------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(settings.COLOR_OUTLINE)
        offset = self.camera.get_offset()
        view_rect = self.camera.get_view_rect()
        ts = settings.TILE_SIZE

        surface.set_clip(self.viewport_rect)

        # 1. Command chamber floor
        boss_tile = self.assets.tiles["floor_boss"]
        floor_tiles = self.assets.tiles["floors"]
        for r_idx in range(self.map_rows):
            y = settings.HUD_HEIGHT + r_idx * ts + offset[1]
            for c_idx in range(self.map_cols):
                x = c_idx * ts + offset[0]
                if -ts <= x <= settings.SCREEN_WIDTH and settings.HUD_HEIGHT - ts <= y <= settings.SCREEN_HEIGHT:
                    is_trim = (r_idx in (1, self.map_rows - 2) or c_idx in (1, self.map_cols - 2))
                    tile = boss_tile if is_trim else floor_tiles[(r_idx + c_idx) % 4]
                    surface.blit(tile, (x, y))

        # 2. Walls, Pillars, Machineries, Crates, Barrels & Pickups
        for rect, variant in self.wall_tiles:
            if view_rect.colliderect(rect):
                surface.blit(self.assets.tiles["walls"][variant], (rect.x + offset[0], rect.y + offset[1]))
        for rect in self.cover_tiles:
            if view_rect.colliderect(rect):
                surface.blit(self.assets.tiles["pillar"], (rect.x + offset[0], rect.y + offset[1]))
        for m in self.machineries:
            if view_rect.colliderect(m.rect):
                m.draw(surface, offset)
        for crate in self.crates:
            if view_rect.colliderect(crate.rect):
                crate.draw(surface, offset)
        for barrel in self.barrels:
            if view_rect.colliderect(barrel.rect):
                barrel.draw(surface, offset)
        for p in self.pickups:
            p.draw(surface, offset)

        # 3. Ability ground visuals, Aerial Missile ground targets, Minion spawn rings & Mask Drop
        self.abilities.draw_ground(surface, offset)
        for strike in self.aerial_strikes:
            strike.draw_ground(surface, offset)
        for _, sx, sy, st in self.pending_minion_spawns:
            pulse = int(abs(math.sin(st * 14.0)) * 8)
            pygame.draw.circle(
                surface, settings.COLOR_CRIMSON,
                (int(sx) + offset[0], int(sy) + offset[1]), 14 + pulse, 2,
            )
        if self.mask_drop is not None:
            self.mask_drop.draw(surface, offset)

        # 4. Auto-aim reticle & Boss telegraphs
        if self.sub_state == "COMBAT" and self.player.locked_target is not None:
            t = self.player.locked_target
            ring_rect = pygame.Rect(0, 0, t.rect.width + 18, 20)
            ring_rect.center = (t.rect.centerx + offset[0], t.rect.bottom + 2 + offset[1])
            pygame.draw.ellipse(surface, settings.COLOR_CYAN, ring_rect, 2)

        self.boss.draw_telegraph(surface, offset)

        # 5. Y-sorted entities
        renderables = [self.player] + self.abilities.get_sortable_entities() + self.minions
        if self.boss.alive:
            renderables.append(self.boss)
        renderables.sort(key=lambda ent: ent.rect.bottom)
        for ent in renderables:
            ent.draw(surface, offset)

        # 6. Projectiles, Falling Meteors, Aerial Barrage Missiles & VFX
        for bullet in self.bullets:
            bullet.draw(surface, offset)
        self.abilities.draw_air(surface, offset)
        for strike in self.aerial_strikes:
            strike.draw_air(surface, offset)
        for fx in self.vfx:
            fx.draw(surface, offset)

        # 7. Off-screen Enemy & Boss directional indicators + Mouse crosshair (combat only)
        if self.sub_state == "COMBAT":
            off_targets: list[tuple[float, float, bool]] = [
                (float(m.rect.centerx), float(m.rect.centery), False)
                for m in self.minions
                if m.alive and not m.dying
            ]
            if self.boss.alive and not self.boss.dying:
                off_targets.append((float(self.boss.rect.centerx), float(self.boss.rect.centery), True))
            if off_targets:
                draw_offscreen_indicators(surface, self.camera, off_targets, settings.HUD_HEIGHT)

        if self.sub_state != "CUTSCENE" and self.mouse_aim_active and self.viewport_rect.collidepoint(self.mouse_pos):
            draw_pixel_crosshair(surface, self.mouse_pos)

        surface.set_clip(None)

        # 8. Cinematic Cutscene Letterbox + Animated Jared Portrait Dialogue Box
        if self.sub_state == "CUTSCENE":
            self._draw_cutscene_overlay(surface)
            return

        # 9. Low-HP Pixel Vignette (under HUD), Beveled Top Boss HUD & Loadout Plate
        self.low_hp_overlay.draw(surface)
        self._draw_boss_hud(surface)
        self.player.draw_loadout_hud(surface)
        if self.intro_badge is not None:
            self.intro_badge.draw(surface)

        if self.callout_timer > 0.0 and self.callout_text:
            col = settings.COLOR_VIOLET if "GROOM" in self.callout_text else settings.COLOR_AMBER
            txt = self.assets.fonts["hud"].render(self.callout_text, True, col)
            y_pos = settings.HUD_HEIGHT + (56 if self.boss.is_groom_buffed else 30)
            box = txt.get_rect(center=(settings.SCREEN_WIDTH // 2, y_pos)).inflate(30, 14)
            draw_beveled_panel(
                surface,
                box,
                fill_color=(28, 16, 30),
                border_color=col,
                highlight_color=(186, 118, 60),
                shadow_color=(14, 8, 16),
            )
            surface.blit(txt, txt.get_rect(center=(box.centerx, box.centery - 1)))

    def _draw_cutscene_overlay(self, surface: pygame.Surface) -> None:
        # Cinematic letterbox bars top & bottom
        pygame.draw.rect(surface, (10, 12, 20), (0, 0, settings.SCREEN_WIDTH, settings.HUD_HEIGHT))
        pygame.draw.rect(surface, settings.COLOR_CRIMSON, (0, settings.HUD_HEIGHT - 2, settings.SCREEN_WIDTH, 2))
        hdr = self.assets.fonts["hud"].render("COMMAND CHAMBER  //  INCOMING TRANSMISSION", True, settings.COLOR_AMBER)
        surface.blit(hdr, hdr.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.HUD_HEIGHT // 2)))

        # Bottom dialogue panel with animated 192x192 Jared close-up portrait!
        box = pygame.Rect(48, settings.SCREEN_HEIGHT - 196, settings.SCREEN_WIDTH - 96, 174)
        draw_beveled_panel(
            surface,
            box,
            fill_color=(18, 20, 34),
            border_color=settings.COLOR_CRIMSON,
            highlight_color=(196, 86, 108),
            shadow_color=(10, 10, 18),
            corner_accents=True,
            accent_color=settings.COLOR_AMBER,
        )

        # Portrait frame on left inside dialogue box
        p_frame = pygame.Rect(box.x + 14, box.y - 26, 188, 188)
        pygame.draw.rect(surface, (14, 16, 28), p_frame)
        pygame.draw.rect(surface, settings.COLOR_AMBER, p_frame, 2)
        portrait = self.cutscene_anim.get_image()
        surface.blit(portrait, portrait.get_rect(center=p_frame.center))

        # Speaker nameplate + Typewriter dialogue text
        tx = p_frame.right + 24
        name_surf = self.assets.fonts["menu"].render("JAREDIAN GENERAL", True, settings.COLOR_AMBER)
        surface.blit(name_surf, (tx, box.y + 18))
        pygame.draw.line(surface, settings.COLOR_CRIMSON, (tx, box.y + 46), (box.right - 24, box.y + 46), 2)

        full_text = self.CUTSCENE_LINES[self.cutscene_idx][1]
        shown = full_text[: self.cutscene_chars]
        line_surf = self.assets.fonts["heading"].render(f'"{shown}"', True, settings.COLOR_WHITE)
        if line_surf.get_width() > (box.right - tx - 24):
            line_surf = self.assets.fonts["menu"].render(f'"{shown}"', True, settings.COLOR_WHITE)
        surface.blit(line_surf, (tx, box.y + 68))

        prompt = self.assets.fonts["small"].render(
            f"[ENTER / SPACE / CLICK] CONTINUE  ({self.cutscene_idx + 1}/{len(self.CUTSCENE_LINES)})",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(prompt, prompt.get_rect(bottomright=(box.right - 18, box.bottom - 12)))

    def _draw_boss_hud(self, surface: pygame.Surface) -> None:
        hud_rect = pygame.Rect(0, 0, settings.SCREEN_WIDTH, settings.HUD_HEIGHT)
        pygame.draw.rect(surface, settings.COLOR_HUD_BG, hud_rect)

        phase_accent = (
            settings.COLOR_CRIMSON
            if self.boss.phase == 1
            else (settings.COLOR_VIOLET if self.boss.phase == 2 else settings.COLOR_AMBER)
        )
        pygame.draw.rect(surface, phase_accent, (0, settings.HUD_HEIGHT - 4, settings.SCREEN_WIDTH, 2))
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

        # Center Plate: Wide Beveled Boss Health Bar strictly drawn via pygame.draw.rect
        draw_hud_plate(surface, self._hud_center_plate, phase_accent)
        phase_names = {1: "HUMAN FORM", 2: "BATTLE MECH", 3: "OVERDRIVE MECH"}
        label = self.assets.fonts["small"].render(
            f"JAREDIAN GENERAL — PHASE {self.boss.phase} ({phase_names[self.boss.phase]})",
            True,
            settings.COLOR_WHITE,
        )
        surface.blit(label, label.get_rect(center=(self._hud_center_plate.centerx, self._hud_center_plate.y + 12)))

        bar_w, bar_h = 496, 18
        bar_rect = pygame.Rect(0, 0, bar_w, bar_h)
        bar_rect.center = (self._hud_center_plate.centerx, self._hud_center_plate.y + 34)

        pygame.draw.rect(surface, settings.COLOR_OUTLINE, bar_rect.inflate(4, 4))
        pygame.draw.rect(surface, settings.COLOR_BOSS_TROUGH, bar_rect)

        fill_w = int(bar_w * self.boss.hp_ratio)
        if fill_w > 0:
            pygame.draw.rect(surface, phase_accent, (bar_rect.x, bar_rect.y, fill_w, bar_h))
            pygame.draw.rect(surface, settings.COLOR_WHITE, (bar_rect.x, bar_rect.y, fill_w, 2))

        for ratio in (0.33, 0.66):
            nx = bar_rect.x + int(bar_w * ratio)
            pygame.draw.rect(surface, settings.COLOR_OUTLINE, (nx - 1, bar_rect.y, 3, bar_h))

        # Right Plate: Pause / Mute badge
        draw_hud_plate(surface, self._hud_right_plate, settings.COLOR_WALL_TOP)
        esc_str = "MUTED [M]" if self.assets.muted else "[ESC] PAUSE"
        esc_col = settings.COLOR_AMBER if self.assets.muted else settings.COLOR_TEXT_DIM
        esc_surf = self.assets.fonts["small"].render(esc_str, True, esc_col)
        surface.blit(esc_surf, esc_surf.get_rect(center=(self._hud_right_plate.centerx, self._hud_right_plate.centery - 1)))

        # Live "GROOM BUFF: XX.Xs" Countdown Bar directly beneath Boss Health Bar!
        if self.boss.is_groom_buffed:
            g_rect = pygame.Rect(0, 0, 310, 22)
            g_rect.midtop = (self._hud_center_plate.centerx, settings.HUD_HEIGHT + 4)
            pygame.draw.rect(surface, settings.COLOR_OUTLINE, g_rect.inflate(4, 4))
            pygame.draw.rect(surface, (28, 16, 36), g_rect)
            g_ratio = self.boss.groom_timer / max(0.01, float(settings.BOSS_STATS["groom_duration"]))
            g_fill = int(g_rect.w * max(0.0, min(1.0, g_ratio)))
            if g_fill > 0:
                pygame.draw.rect(surface, settings.COLOR_VIOLET, (g_rect.x, g_rect.y, g_fill, g_rect.h))
            pygame.draw.rect(surface, settings.COLOR_AMBER, g_rect, 1)
            g_lbl = self.assets.fonts["small"].render(
                f"GROOM BUFF: {self.boss.groom_timer:04.1f}s (+DMG / +SPD)",
                True,
                settings.COLOR_WHITE,
            )
            surface.blit(g_lbl, g_lbl.get_rect(center=g_rect.center))

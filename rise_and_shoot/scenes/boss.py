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
from core.effects import (
    HitBlurController,
    compute_wall_drop_shadows,
    draw_speech_bubble,
    draw_wall_drop_shadows,
)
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
from ui.screens import WastedSequence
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

    # Structured in-engine Boss Intro Cutscene beats:
    # Phase A: slow dramatic walk out of smoke + in-world speech bubbles
    # Phase B: dramatic climax lines + crimson/gold aura surge + shockwave
    # Phase C: smooth zoom-out into character view & combat start
    CUTSCENE_BEATS = [
        {
            "phase": "walk",
            "text": "Still clinging to this broken vessel, little ghost?",
            "duration": 3.05,
            "climax": 0,
        },
        {
            "phase": "walk",
            "text": "Five sectors of ash... and still you crawl into my throne room.",
            "duration": 3.45,
            "climax": 0,
        },
        {
            "phase": "pause",
            "text": "",
            "duration": 0.55,
            "climax": 0,
        },
        {
            "phase": "climax_1",
            "text": "What can you offer?",
            "duration": 2.45,
            "climax": 1,
        },
        {
            "phase": "climax_2",
            "text": "It's time to rise and shine, my love.",
            "duration": 2.95,
            "climax": 2,
        },
        {
            "phase": "zoom_out",
            "text": "",
            "duration": 1.30,
            "climax": 0,
        },
    ]
    LETTERBOX_MAX_H = 84

    # Smooth Boss Phase-Transition Zoom-In -> Peak VFX -> Zoom-Out (~1.65s total)
    PT_ZOOM_TARGET = 1.55
    PT_ZOOM_IN_DUR = 0.45
    PT_PEAK_DUR = 0.70
    PT_ZOOM_OUT_DUR = 0.50
    PT_TOTAL_DUR = PT_ZOOM_IN_DUR + PT_PEAK_DUR + PT_ZOOM_OUT_DUR

    def __init__(
        self,
        assets,
        char_id: str = settings.DEFAULT_CHARACTER,
        starting_hp: float | None = None,
        god_mode: bool = False,
    ) -> None:
        self.assets = assets
        self.char_id = char_id
        self.god_mode = bool(god_mode)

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
        self._wall_shadows_south, self._wall_shadows_east = compute_wall_drop_shadows(grid)

        self.player = Player(
            player_spawn, assets, char_id=char_id, starting_hp=starting_hp, god_mode=self.god_mode
        )
        self.abilities = AbilityManager(assets)
        self._boss_combat_start = (self.map_w / 2.0, settings.HUD_HEIGHT + ts * 4.5)
        self._boss_intro_start = (self.map_w / 2.0, settings.HUD_HEIGHT + ts * 2.15)
        self.boss = JaredianGeneral(self._boss_intro_start, assets)
        self.boss.animator.set_state("walk", force_reset=True)
        self.minions: list[Enemy] = []
        self.pending_minion_spawns: list[list] = []  # [e_type, x, y, timer]
        self.aerial_strikes: list[AerialMissileStrike] = []
        self.bullets: list[Bullet] = []
        self.vfx: list[OneShotVFX] = []

        # Sub-state machine: "CUTSCENE" -> "COMBAT" -> "LOOT_DROP" -> "LOOT_CLAIMED"
        self.sub_state = "CUTSCENE"
        self.cutscene_idx = 0
        self.cutscene_timer = 0.0
        self.cutscene_total_time = 0.0
        self.cutscene_chars = 0
        self.cutscene_blip_timer = 0.0
        self.cam_zoom = 1.78
        self.letterbox_h = 0.0
        self._hud_slide_t = 0.0
        self._footstep_timer = 0.25
        self._dust_puffs: list[list] = []   # [x, y, vx, vy, timer, max_t]
        self._climax_embers: list[list] = []  # [x, y, vx, vy, col, sz]
        self._shockwaves: list[list] = []   # [x, y, radius, max_r, alpha]
        self._aura_alpha = 0.0
        self._aura_angle = 0.0
        self._eye_glint_timer = 0.0
        self._zoom_start_focus = self._boss_combat_start
        self._cutscene_rng = random.Random(7701)
        self._smoke_clouds: list[list] = []  # [wx, wy, vx, vy, variant, layer, alpha]
        self._init_cutscene_smoke()

        # Pre-allocated world scratch canvas for crisp zoomed cutscene framing, phase zoom & Hit Blur
        self._world_canvas = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._crimson_rim = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._pt_dim_veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._pt_flash_veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.hit_blur = HitBlurController(self.viewport_rect.w, self.viewport_rect.h)
        self.wasted = WastedSequence(assets)
        self.camera.snap_to(self.boss.x, self.boss.y)

        # Phase-transition state (fired ONCE per boundary: 1->2, 2->3)
        self._pt_timer = 0.0
        self._pt_target_phase = 2
        self._pt_peak_fired = False
        self._pt_dim_alpha = 0.0
        self._pt_flash_alpha = 0.0
        self._pt_banner_alpha = 0.0
        self._pt_sparks: list[list] = []  # [x, y, vx, vy, col, sz, mode]
        self._pt_waves: list[list] = []   # [x, y, r, max_r, alpha, speed, col]
        self._pt_flare_p2, self._pt_flare_p3 = self._build_phase_flare_variants()
        self._pt_banners = self._build_phase_banners()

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

    def _init_cutscene_smoke(self) -> None:
        """Spawn multi-depth drifting volumetric smoke plumes framing the boss entrance."""
        self._smoke_clouds.clear()
        cx = self.map_w * 0.5
        cy = settings.HUD_HEIGHT + settings.TILE_SIZE * 3.6
        for i in range(16):
            layer = 0 if i < 10 else 1  # 0 = behind boss, 1 = wispy foreground
            wx = cx + self._cutscene_rng.uniform(-320.0, 320.0)
            wy = cy + self._cutscene_rng.uniform(-140.0, 170.0)
            vx = self._cutscene_rng.uniform(-22.0, 22.0)
            if abs(vx) < 7.0:
                vx = 11.0 if i % 2 == 0 else -11.0
            vy = self._cutscene_rng.uniform(-12.0, -3.5)
            alpha = self._cutscene_rng.randint(135, 200) if layer == 0 else self._cutscene_rng.randint(62, 108)
            self._smoke_clouds.append([wx, wy, vx, vy, i % 10, layer, alpha])

    def _finish_cutscene(self) -> None:
        """Cleanly snap camera/letterbox/boss state and unlock Boss Combat."""
        self.sub_state = "COMBAT"
        self.cam_zoom = 1.0
        self.letterbox_h = 0.0
        self._hud_slide_t = 1.0
        self._smoke_clouds.clear()
        self._shockwaves.clear()
        self._climax_embers.clear()
        self._aura_alpha = 0.0
        self.boss.x, self.boss.y = self._boss_combat_start
        self.boss.rect.center = (int(round(self.boss.x)), int(round(self.boss.y)))
        self.boss.animator.set_state("idle", force_reset=True)
        self.camera.snap_to(self.player.x, self.player.y)
        self.callout_text = "FINAL ENCOUNTER: JAREDIAN GENERAL — PHASE 1"
        self.callout_timer = 2.4
        self.assets.play_sfx("boss_phase")
        self.assets.play_bgm("boss", fade_time=0.35)
        self.intro_badge = LevelIntroBadge(
            tag="FINAL SECTOR",
            title="JAREDIAN GENERAL",
            subtitle="Phase 1 — The Reckoning",
            fonts=self.assets.fonts,
            accent_color=settings.COLOR_CRIMSON,
            center_y=166,
        )

    def skip_cutscene(self) -> None:
        """Skip Boss Intro Cutscene cleanly and launch straight into combat."""
        if self.sub_state != "CUTSCENE":
            return
        self.assets.play_sfx("ui_select")
        self._finish_cutscene()

    def _enter_cutscene_beat(self, idx: int) -> None:
        if idx >= len(self.CUTSCENE_BEATS):
            self._finish_cutscene()
            return
        self.cutscene_idx = idx
        self.cutscene_timer = 0.0
        self.cutscene_chars = 0
        self.cutscene_blip_timer = 0.0
        beat = self.CUTSCENE_BEATS[idx]
        phase = beat["phase"]

        if phase == "walk":
            self.boss.animator.set_state("walk")
        elif phase == "pause":
            self.boss.x, self.boss.y = self._boss_combat_start
            self.boss.rect.center = (int(round(self.boss.x)), int(round(self.boss.y)))
            self.boss.animator.set_state("idle", force_reset=True)
        elif phase == "climax_1":
            self.boss.x, self.boss.y = self._boss_combat_start
            self.boss.rect.center = (int(round(self.boss.x)), int(round(self.boss.y)))
            self.boss.animator.set_state("command_groom", force_reset=True)
            self.assets.play_sfx("sfx_boss_sting")
            self.trigger_shake(0.28, 4)
            self._eye_glint_timer = 0.55
            for _ in range(24):
                self._climax_embers.append([
                    self.boss.x + self._cutscene_rng.uniform(-75.0, 75.0),
                    self.boss.y + self._cutscene_rng.uniform(-10.0, 35.0),
                    self._cutscene_rng.uniform(-22.0, 22.0),
                    self._cutscene_rng.uniform(-78.0, -28.0),
                    self._cutscene_rng.choice([settings.COLOR_CRIMSON, settings.COLOR_AMBER, settings.COLOR_WHITE]),
                    self._cutscene_rng.randint(2, 4),
                ])
        elif phase == "climax_2":
            self.boss.animator.set_state("command_groom", force_reset=True)
            self.assets.play_sfx("sfx_boss_sting")
            self.assets.play_sfx("sfx_boss_shockwave")
            self.trigger_shake(0.45, 7)
            self._eye_glint_timer = 0.85
            self._shockwaves.append([self.boss.x, self.boss.y - 6.0, 14.0, 260.0, 230.0])
            self._shockwaves.append([self.boss.x, self.boss.y - 6.0, 4.0, 185.0, 255.0])
        elif phase == "zoom_out":
            self.assets.play_sfx("sfx_camera_whoosh")
            self.assets.play_bgm("boss", fade_time=0.45)
            self._zoom_start_focus = (self.boss.x, self.boss.y)
            self.boss.animator.set_state("idle", force_reset=True)

    def _advance_cutscene(self) -> None:
        if self.sub_state != "CUTSCENE":
            return
        beat = self.CUTSCENE_BEATS[self.cutscene_idx]
        full_text = beat["text"]
        if full_text and self.cutscene_chars < len(full_text):
            self.cutscene_chars = len(full_text)
            return
        self._enter_cutscene_beat(self.cutscene_idx + 1)

    def _build_phase_flare_variants(self) -> tuple[list[pygame.Surface], list[pygame.Surface]]:
        """Pre-cache enlarged tinted boss_aura_flare_sheet frames for Phase 2 & Phase 3 once."""
        p2_frames: list[pygame.Surface] = []
        p3_frames: list[pygame.Surface] = []
        for frame in self.assets.boss_aura_flare_frames:
            enlarged = pygame.transform.scale(
                frame, (int(frame.get_width() * 1.35), int(frame.get_height() * 1.35))
            )
            f2 = enlarged.copy()
            f2.fill((255, 196, 130, 255), special_flags=pygame.BLEND_RGBA_MULT)
            p2_frames.append(f2.convert_alpha())

            f3 = enlarged.copy()
            f3.fill((255, 118, 245, 255), special_flags=pygame.BLEND_RGBA_MULT)
            p3_frames.append(f3.convert_alpha())
        return p2_frames, p3_frames

    @property
    def is_wasted(self) -> bool:
        return self.wasted.active

    def _begin_wasted(self) -> None:
        """Lock combat, flush queued bursts, cancel phase zoom cleanly & launch WASTED sequence."""
        self.player.burst_remaining = 0
        self.player.invuln_timer = 0.0
        self.player.hit_flash_timer = 0.0
        self.player.animator.set_state("death", force_reset=True)
        self.hit_blur.blur_timer = 0.0
        self.hit_blur.hitstop_timer = 0.0
        if self.sub_state == "PHASE_TRANSITION":
            self.boss.apply_pending_phase_visuals(self.vfx)
            self.boss.invulnerable = False
            self.cam_zoom = 1.0
            self.sub_state = "COMBAT"
        self.wasted.trigger()

    def _update_wasted_world(self, sim_dt: float) -> None:
        """Step arena entities, boss, projectiles, and player collapse smoothly in slow-motion."""
        self.player.burst_remaining = 0
        self.player.animator.update(sim_dt)
        self.player.motion_trail.update(sim_dt)
        self.camera.update(sim_dt, self.player.x, self.player.y)
        if sim_dt <= 0.0:
            return
        for m in self.machineries:
            m.update(sim_dt)
        for crate in self.crates:
            crate.update(sim_dt)
        if self.boss.alive and not self.boss.dying:
            self.boss.animator.update(sim_dt)
            self.boss.motion_trail.update(sim_dt)
        for minion in self.minions:
            minion.update(sim_dt, self.player, self.solid_rects, self.playfield, self.bullets)
        self._update_stray_bullets(sim_dt)
        for fx in self.vfx:
            fx.update(sim_dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if self.wasted.active:
            return self.wasted.handle_event(event)

        if self.sub_state == "PHASE_TRANSITION":
            return None

        if self.sub_state == "CUTSCENE":
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_TAB, pygame.K_ESCAPE):
                    self.skip_cutscene()
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._advance_cutscene()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._advance_cutscene()
            return None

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
        return None

    def trigger_shake(self, duration: float = 0.2, intensity: int = 6) -> None:
        self.camera.trigger_shake(duration, intensity)

    def _on_boss_phase_change(self) -> None:
        """Launch smooth 1.0x -> 1.55x -> 1.0x phase transition zoom & VFX once per boundary."""
        if self.wasted.active or self.boss.hp <= 0.0 or self.boss.dying:
            self.trigger_shake(0.35, 8)
            return
        if self.boss.pending_phase is None or self.sub_state != "COMBAT":
            return

        self.sub_state = "PHASE_TRANSITION"
        self._pt_target_phase = int(self.boss.pending_phase)
        self._pt_timer = 0.0
        self._pt_peak_fired = False
        self._pt_dim_alpha = 0.0
        self._pt_flash_alpha = 0.0
        self._pt_banner_alpha = 0.0
        self._pt_sparks.clear()
        self._pt_waves.clear()

        # Fairness guards: both temporarily invulnerable, burst flushed, enemy shots dissipated
        self.boss.invulnerable = True
        self.player.invuln_timer = max(self.player.invuln_timer, self.PT_TOTAL_DUR + 0.25)
        self.player.burst_remaining = 0
        self.player.fire_cooldown = max(self.player.fire_cooldown, 0.25)

        remaining_bullets: list[Bullet] = []
        dissipated_vfx = 0
        for b in self.bullets:
            if b.owner == "enemy":
                if dissipated_vfx < 16 and len(self.vfx) < settings.MAX_ACTIVE_VFX:
                    self.vfx.append(OneShotVFX(b.x, b.y, "deflect", self.assets))
                    dissipated_vfx += 1
            else:
                remaining_bullets.append(b)
        self.bullets = remaining_bullets
        self.aerial_strikes.clear()

        # Spawn converging inward energy sparks pulling toward the General
        p_cols = (
            [settings.COLOR_CRIMSON, settings.COLOR_AMBER, settings.COLOR_WHITE]
            if self._pt_target_phase == 2
            else [settings.COLOR_CRIMSON, settings.COLOR_VIOLET, settings.COLOR_WHITE]
        )
        for i in range(26):
            ang = i * (math.tau / 26.0) + self._cutscene_rng.uniform(-0.15, 0.15)
            dist = self._cutscene_rng.uniform(75.0, 155.0)
            sx = self.boss.x + math.cos(ang) * dist
            sy = self.boss.y + math.sin(ang) * dist
            self._pt_sparks.append([sx, sy, 0.0, 0.0, self._cutscene_rng.choice(p_cols), self._cutscene_rng.randint(2, 4), "in"])

        self.assets.play_sfx("sfx_camera_whoosh")
        self.trigger_shake(0.18, 3)

    def _update_phase_transition(self, dt: float) -> None:
        """Advance Stage 1 Zoom-In (0.45s) -> Stage 2 Peak VFX (0.70s) -> Stage 3 Zoom-Out (0.50s)."""
        self._pt_timer += dt
        self.player.burst_remaining = 0
        self.player.motion_trail.update(dt)
        self.boss.animator.update(dt)
        self._update_stray_bullets(dt)
        for fx in self.vfx:
            fx.update(dt)
        self.vfx = [fx for fx in self.vfx if fx.alive]

        if self._pt_flash_alpha > 0.0:
            self._pt_flash_alpha = max(0.0, self._pt_flash_alpha - dt * 520.0)

        t1 = self.PT_ZOOM_IN_DUR
        t2 = t1 + self.PT_PEAK_DUR
        t3 = t2 + self.PT_ZOOM_OUT_DUR

        if self._pt_timer < t1:
            # Stage 1: Smooth cubic ease-out zoom-in (1.0x -> 1.55x) centered on General
            u = min(1.0, self._pt_timer / max(0.01, t1))
            ease = 1.0 - (1.0 - u) ** 3
            self.cam_zoom = 1.0 + (self.PT_ZOOM_TARGET - 1.0) * ease
            self._pt_dim_alpha = 95.0 * ease
            self._pt_banner_alpha = 0.0
            self.camera.update(dt, self.boss.x, self.boss.y, smoothness=9.0)

        elif self._pt_timer < t2:
            # Stage 2: Zoomed focus peak VFX (converging sparks -> flash + visual swap + shockwaves)
            u = min(1.0, (self._pt_timer - t1) / max(0.01, self.PT_PEAK_DUR))
            self.cam_zoom = self.PT_ZOOM_TARGET
            self._pt_dim_alpha = 95.0
            self._pt_banner_alpha = min(255.0, (u / 0.28) * 255.0)
            self.camera.update(dt, self.boss.x, self.boss.y, smoothness=10.0)

            if u >= 0.50 and not self._pt_peak_fired:
                self._pt_peak_fired = True
                self.boss.apply_pending_phase_visuals(self.vfx)
                self.assets.play_sfx("sfx_boss_shockwave")
                self.assets.play_sfx("sfx_boss_sting")
                self.trigger_shake(0.32, 6)
                self._pt_flash_alpha = 185.0

                accent = settings.COLOR_AMBER if self._pt_target_phase == 2 else settings.COLOR_VIOLET
                self._pt_waves.append([self.boss.x, self.boss.y - 4.0, 12.0, 230.0, 245.0, 340.0, settings.COLOR_WHITE])
                self._pt_waves.append([self.boss.x, self.boss.y - 4.0, 6.0, 200.0, 235.0, 270.0, accent])
                self._pt_waves.append([self.boss.x, self.boss.y - 4.0, 2.0, 165.0, 225.0, 210.0, settings.COLOR_CRIMSON])

                self._pt_sparks.clear()
                burst_cols = [settings.COLOR_CRIMSON, accent, settings.COLOR_WHITE]
                for i in range(28):
                    ang = i * (math.tau / 28.0) + self._cutscene_rng.uniform(-0.1, 0.1)
                    spd = self._cutscene_rng.uniform(110.0, 250.0)
                    self._pt_sparks.append([
                        self.boss.x,
                        self.boss.y - 4.0,
                        math.cos(ang) * spd,
                        math.sin(ang) * spd,
                        self._cutscene_rng.choice(burst_cols),
                        self._cutscene_rng.randint(2, 4),
                        "out",
                    ])

        elif self._pt_timer < t3:
            # Stage 3: Smooth cubic ease-in-out zoom-out (1.55x -> 1.0x) back to combat!
            u = min(1.0, (self._pt_timer - t2) / max(0.01, self.PT_ZOOM_OUT_DUR))
            ease = 3.0 * u * u - 2.0 * u * u * u
            self.cam_zoom = self.PT_ZOOM_TARGET + (1.0 - self.PT_ZOOM_TARGET) * ease
            self._pt_dim_alpha = 95.0 * (1.0 - ease)
            self._pt_banner_alpha = 255.0 * max(0.0, 1.0 - u * 1.45)
            fx = self.boss.x + (self.player.x - self.boss.x) * ease
            fy = self.boss.y + (self.player.y - self.boss.y) * ease
            self.camera.update(dt, fx, fy, smoothness=10.0)

        else:
            # Seamlessly unlock full combat at zoom == 1.0
            if self.boss.pending_phase is not None:
                self.boss.apply_pending_phase_visuals(self.vfx)
            self.cam_zoom = 1.0
            self._pt_dim_alpha = 0.0
            self._pt_flash_alpha = 0.0
            self._pt_banner_alpha = 0.0
            self._pt_sparks.clear()
            self._pt_waves.clear()
            self.boss.invulnerable = False
            self.boss.attack_timer = max(self.boss.attack_timer, 0.75)
            self.sub_state = "COMBAT"
            return

        # Animate sparks & expanding concentric shockwave rings
        alive_sparks: list[list] = []
        for sp in self._pt_sparks:
            if sp[6] == "in":
                dx = self.boss.x - sp[0]
                dy = (self.boss.y - 4.0) - sp[1]
                dist = math.hypot(dx, dy)
                if dist > 6.0:
                    pull = min(dist, 220.0 * dt)
                    sp[0] += (dx / dist) * pull
                    sp[1] += (dy / dist) * pull
                    alive_sparks.append(sp)
            else:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[2] *= max(0.0, 1.0 - 2.2 * dt)
                sp[3] *= max(0.0, 1.0 - 2.2 * dt)
                alive_sparks.append(sp)
        self._pt_sparks = alive_sparks

        alive_waves: list[list] = []
        for sw in self._pt_waves:
            sw[2] += sw[5] * dt
            sw[4] = max(0.0, sw[4] - 280.0 * dt)
            if sw[2] < sw[3] and sw[4] > 4.0:
                alive_waves.append(sw)
        self._pt_waves = alive_waves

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

        if self.sub_state == "COMBAT" and math.hypot(self.player.rect.centerx - cx, self.player.rect.centery - cy) <= rad:
            if self.player.take_damage(1):
                self.trigger_shake(0.22, 6)
                self.hit_blur.trigger(1.1)

        self._rebuild_solid_rects()

    def _find_safe_mask_pos(self, x: float, y: float) -> tuple[float, float]:
        """Snap/nudge the 44x44 Jared's Mask drop to the nearest open spot outside solid_rects."""
        mask_size = 44
        half = mask_size // 2
        inner = self.playfield.inflate(
            -(settings.TILE_SIZE * 2 + mask_size),
            -(settings.TILE_SIZE * 2 + mask_size),
        )
        cx = max(float(inner.left + half), min(float(inner.right - half), float(x)))
        cy = max(float(inner.top + half), min(float(inner.bottom - half), float(y)))
        test_rect = pygame.Rect(0, 0, mask_size, mask_size)
        test_rect.center = (int(round(cx)), int(round(cy)))
        if not any(test_rect.colliderect(s) for s in self.solid_rects):
            return (cx, cy)

        for radius in (16.0, 32.0, 48.0, 64.0, 80.0, 96.0, 120.0, 144.0, 192.0):
            for step in range(16):
                ang = step * (math.tau / 16.0)
                tx = max(float(inner.left + half), min(float(inner.right - half), cx + math.cos(ang) * radius))
                ty = max(float(inner.top + half), min(float(inner.bottom - half), cy + math.sin(ang) * radius))
                test_rect.center = (int(round(tx)), int(round(ty)))
                if not any(test_rect.colliderect(s) for s in self.solid_rects):
                    return (tx, ty)

        # Fallback: center of Row 6 (open arena lane)
        return (float(self.playfield.centerx), float(self.playfield.top + settings.TILE_SIZE * 6.5))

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
                self.hit_blur.trigger(1.15)

    # -----------------------------------------------------------------------
    # Simulation Update
    # -----------------------------------------------------------------------
    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        if self.wasted.active:
            sim_dt = self.wasted.update(dt)
            self._update_wasted_world(sim_dt)
            return None

        if self.callout_timer > 0.0:
            self.callout_timer = max(0.0, self.callout_timer - dt)
        if self.intro_badge is not None:
            self.intro_badge.update(dt)

        for m in self.machineries:
            m.update(dt)

        # 1. Revamped Cinematic In-Engine Boss Intro Cutscene
        if self.sub_state == "CUTSCENE":
            self._update_cutscene(dt)
            return None

        # 1b. Smooth Boss Phase-Transition Zoom-In -> Peak VFX -> Zoom-Out
        if self.sub_state == "PHASE_TRANSITION":
            self._update_phase_transition(dt)
            return None

        sim_dt = self.hit_blur.step_timers(dt)
        if sim_dt <= 0.0:
            self.camera.update(dt, self.player.x, self.player.y)
            return None
        dt = sim_dt

        # 2. Post-Claim Celebration Banner -> Victory
        if self.sub_state == "LOOT_CLAIMED":
            self.assets.set_low_hp_muffle(False, immediate=True)
            self.claim_banner_timer -= dt
            self._update_stray_bullets(dt)
            self.player.motion_trail.update(dt)
            for fx in self.vfx:
                fx.update(dt)
            self.vfx = [fx for fx in self.vfx if fx.alive]
            self.camera.update(dt, self.player.x, self.player.y)
            if self.claim_banner_timer <= 0.0:
                self.sub_state = "VICTORY"
                self.callout_timer = 0.0
                self.callout_text = ""
                self.intro_badge = None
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
        if self.sub_state == "COMBAT":
            for barrel in list(self.barrels):
                if barrel.update(dt):
                    self._detonate_barrel(barrel)
            if self.sub_state == "PHASE_TRANSITION":
                self.crates = [c for c in self.crates if c.alive]
                self.barrels = [b for b in self.barrels if b.alive]
                self._rebuild_solid_rects()
                return None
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
                mouse_pos=world_mouse, mouse_firing=False, allow_attack=False,
            )
            self._update_stray_bullets(dt)
            self.camera.update(dt, self.player.x, self.player.y)
            if self.mask_drop is not None:
                self.mask_drop.update(dt)
                if self.player.rect.colliderect(self.mask_drop.rect):
                    self.mask_drop.claimed = True
                    self.sub_state = "LOOT_CLAIMED"
                    self.claim_banner_timer = 1.5
                    self.bullets.clear()
                    self.player.burst_remaining = 0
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
            if self.sub_state == "PHASE_TRANSITION":
                self.camera.update(dt, self.player.x, self.player.y)
                return None

        self.camera.update(dt, self.player.x, self.player.y)

        ab_shake, ab_phase = self.abilities.update(
            dt, all_targets, self.solid_rects, self.playfield, self.bullets, self.vfx
        )
        if ab_shake:
            self.trigger_shake(0.12, 3)
        if ab_phase:
            self._on_boss_phase_change()
            if self.sub_state == "PHASE_TRANSITION":
                return None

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
                        self.hit_blur.trigger(1.15)
        self.aerial_strikes = [s for s in self.aerial_strikes if s.alive]

        if not self.boss.dying and self.boss.alive and self.player.rect.colliderect(self.boss.rect):
            contact_dmg = 2 if (self.boss.phase >= 2 and self.boss.dash_state == "dash") else 1
            if self.player.take_damage(contact_dmg):
                self.trigger_shake(0.20, 6)
                self.hit_blur.trigger(1.05)

        for minion in self.minions:
            minion.update(dt, self.player, self.solid_rects, self.playfield, self.bullets)
            if not minion.dying and minion.alive and self.player.rect.colliderect(minion.rect):
                if self.player.take_damage(minion.contact_damage):
                    self.trigger_shake(0.16, 4)
                    self.hit_blur.trigger(0.95)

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
            if self.sub_state == "PHASE_TRANSITION":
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
                        bullet.register_hit(bid)
                        if phase_changed:
                            self._on_boss_phase_change()
                            if self.sub_state == "PHASE_TRANSITION":
                                break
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
                            self.hit_blur.trigger(1.05)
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
            self._begin_wasted()
            return None

        is_low = self.low_hp_overlay.update(dt, self.player.hp, self.player.max_hp)
        self.assets.set_low_hp_muffle(is_low)

        # Boss Defeated -> Drop Jared's Mask on the arena floor!
        if not self.boss.alive and self.sub_state == "COMBAT":
            self.sub_state = "LOOT_DROP"
            self.minions.clear()
            self.pending_minion_spawns.clear()
            self.aerial_strikes.clear()
            self.bullets.clear()
            self.player.burst_remaining = 0
            for barrel in self.barrels:
                barrel.lit = False
                barrel.fuse_timer = 0.0
            self.abilities.npa_soldiers.clear()
            self.abilities.volcanoes.clear()
            self.abilities.meteors.clear()
            mask_x, mask_y = self._find_safe_mask_pos(self.boss.x, self.boss.y)
            self.mask_drop = JaredsMaskDrop(mask_x, mask_y, self.assets)
            self.callout_text = "JAREDIAN GENERAL DEFEATED! CLAIM JARED'S MASK!"
            self.callout_timer = 4.0

        return None

    def _update_stray_bullets(self, dt: float) -> None:
        """Keep any remaining projectiles flying and despawning cleanly outside COMBAT."""
        if not self.bullets:
            return
        for bullet in self.bullets:
            hit_wall = bullet.update(dt, self.static_solids, self.playfield)
            if hit_wall and len(self.vfx) < settings.MAX_ACTIVE_VFX:
                self.vfx.append(OneShotVFX(bullet.x, bullet.y, "impact", self.assets))
        self.bullets = [b for b in self.bullets if b.alive]

    # -----------------------------------------------------------------------
    # Revamped Cinematic Boss Intro Cutscene Update
    # -----------------------------------------------------------------------
    def _update_cutscene(self, dt: float) -> None:
        """Advance letterbox framing, smoke drift, boss walk + dialogue, climax aura & zoom-out."""
        self.assets.set_low_hp_muffle(False)
        self.cutscene_total_time += dt
        self.cutscene_timer += dt
        if self._eye_glint_timer > 0.0:
            self._eye_glint_timer = max(0.0, self._eye_glint_timer - dt)

        beat = self.CUTSCENE_BEATS[self.cutscene_idx]
        phase = beat["phase"]
        dur = max(0.01, float(beat["duration"]))

        # Smooth cubic ease-out letterbox entry (first 0.75s) and smooth retract during zoom_out
        if phase == "zoom_out":
            u = min(1.0, self.cutscene_timer / dur)
            ease = u * u * (3.0 - 2.0 * u)  # smooth cubic ease-in-out
            self.letterbox_h = self.LETTERBOX_MAX_H * (1.0 - ease)
            self.cam_zoom = 1.92 + (1.0 - 1.92) * ease
            self._hud_slide_t = ease
            fx = self._zoom_start_focus[0] + (self.player.x - self._zoom_start_focus[0]) * ease
            fy = self._zoom_start_focus[1] + (self.player.y - self._zoom_start_focus[1]) * ease
            self.camera.update(dt, fx, fy, smoothness=10.0)
            self._aura_alpha = max(0.0, self._aura_alpha - dt * 260.0)
        else:
            lb_t = min(1.0, self.cutscene_total_time / 0.75)
            lb_ease = 1.0 - (1.0 - lb_t) ** 3  # cubic ease-out
            self.letterbox_h = self.LETTERBOX_MAX_H * lb_ease
            self._hud_slide_t = 0.0

            if phase == "walk":
                # Slow authoritative walk forward toward center stage
                target_y = self._boss_combat_start[1]
                if self.boss.y < target_y:
                    self.boss.y = min(target_y, self.boss.y + 22.0 * dt)
                    self.boss.rect.center = (int(round(self.boss.x)), int(round(self.boss.y)))
                    self.boss.animator.set_state("walk")
                    self.boss.animator.update(dt * 0.70)
                    # Heavy footstep SFX + subtle 2-3px camera tremor + dust puff!
                    self._footstep_timer -= dt
                    if self._footstep_timer <= 0.0:
                        self._footstep_timer = 0.60
                        self.assets.play_sfx("sfx_boss_footstep")
                        self.trigger_shake(0.11, 2)
                        for side in (-10.0, 10.0):
                            self._dust_puffs.append([
                                self.boss.x + side,
                                float(self.boss.rect.bottom),
                                side * 1.4,
                                self._cutscene_rng.uniform(-16.0, -6.0),
                                0.0,
                                0.42,
                            ])
                else:
                    self.boss.animator.set_state("idle")
                    self.boss.animator.update(dt)
                self.cam_zoom += (1.78 - self.cam_zoom) * min(1.0, dt * 4.0)
                self.camera.update(dt, self.boss.x, self.boss.y - 10.0, smoothness=6.5)

            elif phase == "pause":
                self.boss.animator.set_state("idle")
                self.boss.animator.update(dt)
                self.cam_zoom += (1.84 - self.cam_zoom) * min(1.0, dt * 3.5)
                self.camera.update(dt, self.boss.x, self.boss.y - 10.0, smoothness=6.0)

            elif phase in ("climax_1", "climax_2"):
                target_z = 1.88 if phase == "climax_1" else 1.92
                self.cam_zoom += (target_z - self.cam_zoom) * min(1.0, dt * 3.5)
                self.boss.animator.update(dt)
                self._aura_angle = (self._aura_angle + dt * (1.8 if phase == "climax_1" else 3.2)) % math.tau
                target_aura = 175.0 if phase == "climax_1" else 235.0
                self._aura_alpha += (target_aura - self._aura_alpha) * min(1.0, dt * 5.0)
                self.camera.update(dt, self.boss.x, self.boss.y - 12.0, smoothness=6.5)

        # Update layered drifting volumetric smoke (billows faster during climax!)
        smoke_spd = 1.85 if phase in ("climax_1", "climax_2") else 1.0
        for sm in self._smoke_clouds:
            sm[0] += sm[2] * smoke_spd * dt
            sm[1] += sm[3] * smoke_spd * dt
            if phase == "zoom_out":
                sm[6] = max(0, int(sm[6] - dt * 155.0))
            if sm[0] < self.boss.x - 360.0:
                sm[0] = self.boss.x + 340.0
            elif sm[0] > self.boss.x + 360.0:
                sm[0] = self.boss.x - 340.0
            if sm[1] < settings.HUD_HEIGHT - 60.0:
                sm[1] = self.boss.y + 150.0

        # Update footstep dust puffs, rising crimson/gold climax embers & shockwave rings
        alive_dust: list[list] = []
        for d in self._dust_puffs:
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[4] += dt
            if d[4] < d[5]:
                alive_dust.append(d)
        self._dust_puffs = alive_dust

        for e in self._climax_embers:
            e[0] += e[2] * dt
            e[1] += e[3] * dt
            if e[1] < self.boss.y - 160.0:
                e[0] = self.boss.x + self._cutscene_rng.uniform(-75.0, 75.0)
                e[1] = self.boss.y + self._cutscene_rng.uniform(10.0, 40.0)

        alive_waves: list[list] = []
        for sw in self._shockwaves:
            sw[2] += 235.0 * dt
            sw[4] = max(0.0, sw[4] - 190.0 * dt)
            if sw[2] < sw[3] and sw[4] > 4.0:
                alive_waves.append(sw)
        self._shockwaves = alive_waves

        # Typewriter dialogue progression + authoritative boss speech blip
        full_text = beat["text"]
        if full_text:
            prev_c = self.cutscene_chars
            self.cutscene_chars = min(len(full_text), max(self.cutscene_chars, int(self.cutscene_timer * 34.0)))
            if self.cutscene_chars > prev_c:
                self.cutscene_blip_timer -= dt
                if self.cutscene_blip_timer <= 0.0:
                    self.assets.play_sfx("sfx_dialogue_blip")
                    self.cutscene_blip_timer = 0.075

        if self.cutscene_timer >= dur:
            self._enter_cutscene_beat(self.cutscene_idx + 1)

    @staticmethod
    def _wrap_bubble_text(font: pygame.font.Font, text: str, max_w: int) -> list[str]:
        words = text.split()
        lines: list[str] = []
        curr = ""
        for w in words:
            cand = f"{curr} {w}".strip()
            if font.size(cand)[0] <= max_w:
                curr = cand
            else:
                if curr:
                    lines.append(curr)
                curr = w
        if curr:
            lines.append(curr)
        return lines or [""]

    # -----------------------------------------------------------------------
    # Rendering (Command Chamber, Zoomed Cutscene, Boss Health Bar & Groom Bar)
    # -----------------------------------------------------------------------
    def _draw_world_layer(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        """Render the live Boss Command Chamber onto surface (used directly or zoomed)."""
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

        # 1b. Architectural Wall Drop Shadows (2.5D depth)
        draw_wall_drop_shadows(
            surface, self.assets, self._wall_shadows_south, self._wall_shadows_east, offset, view_rect
        )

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

        # 2b. Cutscene Background 10-Frame Animated Volumetric Smoke Layer (behind boss!)
        if self.sub_state == "CUTSCENE":
            smoke_frames = self.assets.smoke_plume_frames
            n_smoke = len(smoke_frames)
            for sm in self._smoke_clouds:
                if sm[5] == 0 and sm[6] > 4:
                    sf = (int(self.cutscene_total_time * 9.0) + sm[4]) % n_smoke
                    plume = smoke_frames[sf]
                    plume.set_alpha(sm[6])
                    surface.blit(plume, plume.get_rect(center=(int(sm[0]) + offset[0], int(sm[1]) + offset[1])))

            # Climax 10-frame animated crimson/gold energy aura flare & shockwaves behind the Jaredian General
            if self._aura_alpha > 4.0:
                flare_frames = self.assets.boss_aura_flare_frames
                f_idx = int(self.cutscene_total_time * 10.0) % len(flare_frames)
                flare = flare_frames[f_idx]
                flare.set_alpha(min(245, int(self._aura_alpha)))
                surface.blit(
                    flare,
                    flare.get_rect(center=(int(self.boss.x) + offset[0], int(self.boss.y) - 6 + offset[1])),
                )
            for sw in self._shockwaves:
                r = max(2, int(sw[2]))
                col = settings.COLOR_AMBER if sw[4] > 165 else settings.COLOR_CRIMSON
                pygame.draw.circle(surface, col, (int(sw[0]) + offset[0], int(sw[1]) + offset[1]), r, 3)

            # Footstep dust puffs
            for d in self._dust_puffs:
                t_d = 1.0 - d[4] / d[5]
                rad = max(1, int(round(4.5 * t_d)))
                pygame.draw.circle(surface, (118, 122, 140), (int(d[0]) + offset[0], int(d[1]) + offset[1]), rad)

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

        # 5b. Cutscene Foreground Wispy Smoke, Eye Glint & Rising Crimson/Gold Embers
        if self.sub_state == "CUTSCENE":
            if self._eye_glint_timer > 0.0:
                glint_len = int(round(14.0 * (self._eye_glint_timer / 0.85)))
                gx = int(self.boss.x) + offset[0]
                gy = int(self.boss.rect.top) + 12 + offset[1]
                pygame.draw.line(surface, settings.COLOR_AMBER, (gx - glint_len, gy), (gx + glint_len, gy), 2)
                pygame.draw.line(surface, settings.COLOR_WHITE, (gx, gy - glint_len // 2), (gx, gy + glint_len // 2), 1)
            for e in self._climax_embers:
                pygame.draw.rect(surface, e[4], (int(e[0]) + offset[0], int(e[1]) + offset[1], e[5], e[5]))
            smoke_frames = self.assets.smoke_plume_frames
            n_smoke = len(smoke_frames)
            for sm in self._smoke_clouds:
                if sm[5] == 1 and sm[6] > 4:
                    sf = (int(self.cutscene_total_time * 9.0) + sm[4]) % n_smoke
                    plume = smoke_frames[sf]
                    plume.set_alpha(sm[6])
                    surface.blit(plume, plume.get_rect(center=(int(sm[0]) + offset[0], int(sm[1]) + offset[1])))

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

        if self.sub_state not in ("CUTSCENE", "PHASE_TRANSITION") and not self.wasted.active and self.mouse_aim_active and self.viewport_rect.collidepoint(self.mouse_pos):
            draw_pixel_crosshair(surface, self.mouse_pos)

        surface.set_clip(None)

    def draw(self, surface: pygame.Surface, suppress_banners: bool = False) -> None:
        if self.wasted.active:
            self._draw_active_frame(self.wasted.world_surf, suppress_banners=True, is_wasted=True)
            offset = self.camera.get_offset()
            focus = (self.player.x + offset[0], self.player.y + offset[1])
            self.wasted.draw_composite(surface, focus, self.viewport_rect)
            return
        self._draw_active_frame(surface, suppress_banners=suppress_banners, is_wasted=False)

    def _draw_active_frame(
        self,
        surface: pygame.Surface,
        suppress_banners: bool = False,
        is_wasted: bool = False,
    ) -> None:
        surface.fill(settings.COLOR_OUTLINE)
        offset = self.camera.get_offset()

        # 1. Cutscene Zoomed World Projection + In-World Speech Bubbles + Letterbox Bars
        if self.sub_state == "CUTSCENE":
            self._world_canvas.fill(settings.COLOR_OUTLINE)
            self._draw_world_layer(self._world_canvas, offset)

            z = max(1.0, float(self.cam_zoom))
            vw, vh = self.viewport_rect.w, self.viewport_rect.h
            crop_w = max(120, int(round(vw / z)))
            crop_h = max(80, int(round(vh / z)))

            # Center zoom crop tightly on the Jaredian General (blending smoothly to full viewport at z=1.0)
            boss_cx = self.boss.x + offset[0]
            boss_cy = self.boss.y - 6.0 + offset[1]
            crop_x = int(round(boss_cx - crop_w * 0.5))
            crop_y = int(round(boss_cy - crop_h * 0.5))
            crop_x = max(0, min(vw - crop_w, crop_x))
            crop_y = max(settings.HUD_HEIGHT, min(settings.SCREEN_HEIGHT - crop_h, crop_y))

            crop_rect = pygame.Rect(crop_x, crop_y, crop_w, crop_h)
            if z > 1.005:
                zoomed = pygame.transform.scale(self._world_canvas.subsurface(crop_rect), (vw, vh))
                surface.blit(zoomed, self.viewport_rect.topleft)
            else:
                surface.blit(self._world_canvas, self.viewport_rect.topleft, self.viewport_rect)

            # Subtle atmospheric crimson rim vignette during cutscene
            beat = self.CUTSCENE_BEATS[min(self.cutscene_idx, len(self.CUTSCENE_BEATS) - 1)]
            rim_a = 48 if beat["climax"] >= 1 else 26
            self._crimson_rim.fill((120, 14, 30, rim_a))
            surface.blit(self._crimson_rim, (0, 0))

            # Project boss head position into final screen coordinates for in-world chat bubble!
            head_cx = self.boss.x + offset[0]
            head_cy = float(self.boss.rect.top) - 10.0 + offset[1]
            boss_screen_x = int(round((head_cx - crop_rect.x) * (vw / float(crop_rect.w))))
            boss_screen_y = int(round(settings.HUD_HEIGHT + (head_cy - crop_rect.y) * (vh / float(crop_rect.h))))

            self._draw_cutscene_overlay(surface, boss_screen_x, boss_screen_y)
            return

        # 1b. Smooth Boss Phase-Transition Zoom-In -> Peak VFX -> Zoom-Out
        if self.sub_state == "PHASE_TRANSITION":
            self._world_canvas.fill(settings.COLOR_OUTLINE)
            self._draw_world_layer(self._world_canvas, offset)
            self._draw_phase_transition_world_vfx(self._world_canvas, offset)

            z = max(1.0, float(self.cam_zoom))
            vw, vh = self.viewport_rect.w, self.viewport_rect.h
            crop_w = max(160, int(round(vw / z)))
            crop_h = max(96, int(round(vh / z)))
            boss_cx = self.boss.x + offset[0]
            boss_cy = self.boss.y - 4.0 + offset[1]
            crop_x = max(0, min(vw - crop_w, int(round(boss_cx - crop_w * 0.5))))
            crop_y = max(settings.HUD_HEIGHT, min(settings.SCREEN_HEIGHT - crop_h, int(round(boss_cy - crop_h * 0.5))))
            crop_rect = pygame.Rect(crop_x, crop_y, crop_w, crop_h)
            if z > 1.003:
                zoomed = pygame.transform.scale(self._world_canvas.subsurface(crop_rect), (vw, vh))
                surface.blit(zoomed, self.viewport_rect.topleft)
            else:
                surface.blit(self._world_canvas, self.viewport_rect.topleft, self.viewport_rect)

            if self._pt_dim_alpha > 2.0:
                self._pt_dim_veil.fill((8, 6, 16, min(140, int(round(self._pt_dim_alpha)))))
                surface.blit(self._pt_dim_veil, (0, 0))
            if self._pt_flash_alpha > 2.0:
                fc = (255, 224, 175) if self._pt_target_phase == 2 else (240, 178, 255)
                self._pt_flash_veil.fill((fc[0], fc[1], fc[2], min(220, int(round(self._pt_flash_alpha)))))
                surface.blit(self._pt_flash_veil, (0, 0))

            self._draw_boss_hud(surface)
            self._draw_phase_transition_banner(surface)
            return

        # 2. Normal Gameplay World Layer + Impact Hit Blur + Low-HP Vignette + Crisp HUD
        self._draw_world_layer(surface, offset)
        if not is_wasted:
            self.hit_blur.draw(surface, self.viewport_rect)
            self.low_hp_overlay.draw(surface)
        self._draw_boss_hud(surface)
        self.player.draw_loadout_hud(surface)
        if self.player.god_mode:
            gm_surf = self.assets.fonts["small"].render("GOD MODE ON", True, settings.COLOR_AMBER)
            gm_rect = gm_surf.get_rect(bottomright=(settings.SCREEN_WIDTH - 14, settings.SCREEN_HEIGHT - 14)).inflate(14, 8)
            pygame.draw.rect(surface, (28, 20, 14), gm_rect)
            pygame.draw.rect(surface, settings.COLOR_AMBER, gm_rect, 1)
            surface.blit(gm_surf, gm_surf.get_rect(center=gm_rect.center))
        if not suppress_banners and self.sub_state != "VICTORY":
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

    def _draw_phase_transition_world_vfx(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        """Render enlarged tinted boss_aura_flare_sheet, converging sparks, embers & concentric shockwaves."""
        surface.set_clip(self.viewport_rect)
        bx = int(round(self.boss.x)) + offset[0]
        by = int(round(self.boss.y - 4.0)) + offset[1]

        # Animated enlarged & phase-tinted boss_aura_flare_sheet centered on the General
        flare_list = self._pt_flare_p2 if self._pt_target_phase == 2 else self._pt_flare_p3
        f_idx = int(self._pt_timer * 12.0) % len(flare_list)
        flare = flare_list[f_idx]
        t1 = self.PT_ZOOM_IN_DUR
        t2 = t1 + self.PT_PEAK_DUR
        if self._pt_timer < t1:
            flare_a = int(round(190.0 * (self._pt_timer / max(0.01, t1))))
        elif self._pt_timer < t2:
            flare_a = 235
        else:
            u3 = min(1.0, (self._pt_timer - t2) / max(0.01, self.PT_ZOOM_OUT_DUR))
            flare_a = int(round(235.0 * (1.0 - u3)))
        if flare_a > 4:
            flare.set_alpha(max(0, min(245, flare_a)))
            surface.blit(flare, flare.get_rect(center=(bx, by)))

        # Expanding concentric shockwave rings
        for sw in self._pt_waves:
            r = max(2, int(round(sw[2])))
            pygame.draw.circle(surface, sw[6], (int(round(sw[0])) + offset[0], int(round(sw[1])) + offset[1]), r, 3)

        # Converging inward sparks & radial burst embers
        for sp in self._pt_sparks:
            pygame.draw.rect(surface, sp[4], (int(round(sp[0])) + offset[0], int(round(sp[1])) + offset[1], sp[5], sp[5]))

        surface.set_clip(None)

    def _build_phase_banners(self) -> dict[int, pygame.Surface]:
        """Pre-render Phase 2 & Phase 3 transition banners once at init (zero per-frame allocations)."""
        banners: dict[int, pygame.Surface] = {}
        specs = {
            2: ("PHASE 2 — BATTLE MECH ENGAGED!", settings.COLOR_AMBER),
            3: ("PHASE 3 — OVERDRIVE MECH PROTOCOL!", settings.COLOR_VIOLET),
        }
        for phase_num, (title, accent) in specs.items():
            txt = self.assets.fonts["hud"].render(title, True, accent)
            bw, bh = txt.get_width() + 44, 42
            panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
            draw_beveled_panel(
                panel,
                pygame.Rect(0, 0, bw, bh),
                fill_color=(24, 14, 30),
                border_color=accent,
                highlight_color=(186, 118, 80),
                shadow_color=(12, 8, 18),
                corner_accents=True,
                accent_color=settings.COLOR_CRIMSON,
            )
            panel.blit(txt, txt.get_rect(center=(bw // 2, bh // 2 - 1)))
            banners[phase_num] = panel
        return banners

    def _draw_phase_transition_banner(self, surface: pygame.Surface) -> None:
        """Render pre-baked non-intrusive phase banner fading out cleanly before combat resumes."""
        if self._pt_banner_alpha <= 4.0:
            return
        panel = self._pt_banners.get(self._pt_target_phase)
        if panel is None:
            return
        panel.set_alpha(min(255, int(round(self._pt_banner_alpha))))
        surface.blit(panel, panel.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.HUD_HEIGHT + 44)))

    def _draw_cutscene_overlay(self, surface: pygame.Surface, boss_sx: int, boss_sy: int) -> None:
        """Render in-world 9-sliced chat bubble above the boss, cinematic letterbox bars & HUD slide-in."""
        beat = self.CUTSCENE_BEATS[min(self.cutscene_idx, len(self.CUTSCENE_BEATS) - 1)]
        full_text = beat["text"]
        climax = beat["climax"]

        # 1. In-World Chat Bubble anchored cleanly above the walking / monologuing Boss
        if full_text and self.cutscene_chars > 0:
            shown = full_text[: self.cutscene_chars]
            font = self.assets.fonts["menu"] if climax >= 2 else self.assets.fonts["hud"]
            max_text_w = 560 if climax >= 2 else 460
            lines = self._wrap_bubble_text(font, shown, max_text_w)
            text_w = max(font.size(line)[0] for line in lines)
            line_h = 28 if climax >= 2 else 22
            bubble_w = max(220, text_w + 40)
            bubble_h = max(56, len(lines) * line_h + 36)

            lb_top = int(round(self.letterbox_h))
            bx = max(24, min(settings.SCREEN_WIDTH - bubble_w - 24, boss_sx - bubble_w // 2))
            by = max(lb_top + 14, min(settings.SCREEN_HEIGHT - lb_top - bubble_h - 32, boss_sy - bubble_h - 24))
            bubble_rect = pygame.Rect(bx, by, bubble_w, bubble_h)

            # Subtle dramatic glow behind climax bubbles
            if climax >= 1:
                glow_col = settings.COLOR_AMBER if climax == 2 else settings.COLOR_CRIMSON
                pygame.draw.rect(surface, glow_col, bubble_rect.inflate(6, 6), 2)

            accent = settings.COLOR_AMBER if climax == 2 else (settings.COLOR_CRIMSON if climax == 1 else settings.COLOR_WALL_TOP)
            draw_speech_bubble(surface, self.assets, bubble_rect, boss_sx, border_accent=accent)

            speaker_col = settings.COLOR_AMBER if climax >= 1 else settings.COLOR_CRIMSON
            sp_surf = self.assets.fonts["small"].render("JAREDIAN GENERAL", True, speaker_col)
            surface.blit(sp_surf, (bubble_rect.x + 16, bubble_rect.y + 8))

            txt_col = settings.COLOR_AMBER if climax == 2 else settings.COLOR_WHITE
            for i, line in enumerate(lines):
                l_surf = font.render(line, True, txt_col)
                surface.blit(l_surf, (bubble_rect.x + 18, bubble_rect.y + 26 + i * line_h))

        # 2. Sliding Boss Health Bar reveal during Phase C zoom-out
        if self._hud_slide_t > 0.02:
            self._draw_boss_hud(surface, y_offset=-int(round((1.0 - self._hud_slide_t) * settings.HUD_HEIGHT)), hp_fill_scale=self._hud_slide_t)

        # 3. Thick Black Cinematic Letterbox Bars (top & bottom)
        lb_h = int(round(self.letterbox_h))
        if lb_h > 0:
            pygame.draw.rect(surface, (8, 10, 16), (0, 0, settings.SCREEN_WIDTH, lb_h))
            pygame.draw.rect(surface, settings.COLOR_CRIMSON, (0, lb_h - 2, settings.SCREEN_WIDTH, 2))
            pygame.draw.rect(surface, (8, 10, 16), (0, settings.SCREEN_HEIGHT - lb_h, settings.SCREEN_WIDTH, lb_h))
            pygame.draw.rect(surface, settings.COLOR_CRIMSON, (0, settings.SCREEN_HEIGHT - lb_h, settings.SCREEN_WIDTH, 2))

            if lb_h >= 28:
                hdr = self.assets.fonts["small"].render(
                    "COMMAND CHAMBER  //  JAREDIAN GENERAL", True, settings.COLOR_AMBER
                )
                surface.blit(hdr, hdr.get_rect(midleft=(24, lb_h // 2)))

                skip = self.assets.fonts["small"].render(
                    "[SPACE] Advance   |   [TAB / ESC] Skip",
                    True,
                    settings.COLOR_TEXT_DIM,
                )
                surface.blit(
                    skip,
                    skip.get_rect(midright=(settings.SCREEN_WIDTH - 24, settings.SCREEN_HEIGHT - lb_h // 2)),
                )

    def _draw_boss_hud(
        self,
        surface: pygame.Surface,
        y_offset: int = 0,
        hp_fill_scale: float = 1.0,
    ) -> None:
        hud_rect = pygame.Rect(0, y_offset, settings.SCREEN_WIDTH, settings.HUD_HEIGHT)
        pygame.draw.rect(surface, settings.COLOR_HUD_BG, hud_rect)

        phase_accent = (
            settings.COLOR_CRIMSON
            if self.boss.phase == 1
            else (settings.COLOR_VIOLET if self.boss.phase == 2 else settings.COLOR_AMBER)
        )
        pygame.draw.rect(surface, phase_accent, (0, y_offset + settings.HUD_HEIGHT - 4, settings.SCREEN_WIDTH, 2))
        pygame.draw.rect(surface, settings.COLOR_OUTLINE, (0, y_offset + settings.HUD_HEIGHT - 2, settings.SCREEN_WIDTH, 2))

        left_plate = self._hud_left_plate.move(0, y_offset)
        center_plate = self._hud_center_plate.move(0, y_offset)
        right_plate = self._hud_right_plate.move(0, y_offset)

        # Left Plate: Stacked Crimson HP Bar & Metallic Silver Shield Bar
        draw_hp_shield_bars(
            surface,
            left_plate,
            self.player.hp,
            self.player.max_hp,
            self.player.shield,
            self.player.max_shield,
            self.player.char_cfg["accent"],
            self.assets.fonts["small"],
        )

        # Center Plate: Wide Beveled Boss Health Bar strictly drawn via pygame.draw.rect
        draw_hud_plate(surface, center_plate, phase_accent)
        phase_names = {1: "HUMAN FORM", 2: "BATTLE MECH", 3: "OVERDRIVE MECH"}
        label = self.assets.fonts["small"].render(
            f"JAREDIAN GENERAL — PHASE {self.boss.phase} ({phase_names[self.boss.phase]})",
            True,
            settings.COLOR_WHITE,
        )
        surface.blit(label, label.get_rect(center=(center_plate.centerx, center_plate.y + 12)))

        bar_w, bar_h = 496, 18
        bar_rect = pygame.Rect(0, 0, bar_w, bar_h)
        bar_rect.center = (center_plate.centerx, center_plate.y + 34)

        pygame.draw.rect(surface, settings.COLOR_OUTLINE, bar_rect.inflate(4, 4))
        pygame.draw.rect(surface, settings.COLOR_BOSS_TROUGH, bar_rect)

        fill_w = int(bar_w * self.boss.hp_ratio * max(0.0, min(1.0, hp_fill_scale)))
        if fill_w > 0:
            pygame.draw.rect(surface, phase_accent, (bar_rect.x, bar_rect.y, fill_w, bar_h))
            pygame.draw.rect(surface, settings.COLOR_WHITE, (bar_rect.x, bar_rect.y, fill_w, 2))

        for ratio in (0.33, 0.66):
            nx = bar_rect.x + int(bar_w * ratio)
            pygame.draw.rect(surface, settings.COLOR_OUTLINE, (nx - 1, bar_rect.y, 3, bar_h))

        # Right Plate: Pause / Mute badge
        draw_hud_plate(surface, right_plate, settings.COLOR_WALL_TOP)
        esc_str = "MUTED [M]" if self.assets.muted else "[ESC] PAUSE"
        esc_col = settings.COLOR_AMBER if self.assets.muted else settings.COLOR_TEXT_DIM
        esc_surf = self.assets.fonts["small"].render(esc_str, True, esc_col)
        surface.blit(esc_surf, esc_surf.get_rect(center=(right_plate.centerx, right_plate.centery - 1)))

        # Live "GROOM BUFF: XX.Xs" Countdown Bar directly beneath Boss Health Bar!
        if self.boss.is_groom_buffed and y_offset == 0:
            g_rect = pygame.Rect(0, 0, 310, 22)
            g_rect.midtop = (center_plate.centerx, settings.HUD_HEIGHT + 4)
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

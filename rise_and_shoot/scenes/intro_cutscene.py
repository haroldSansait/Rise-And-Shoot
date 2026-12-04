"""
Duration-Matched Animated Opening Lore Cutscene ("How You Became a Ghost")
for Rise and Shoot.

Every scene plays a continuous, non-looping pixel-art sprite-sheet animation
at settings.CUTSCENE_FPS spanning the full beat duration, layered with live
60 FPS particles, camera tremor, volumetric smoke, and RPG Pixel SFX cues.
"""

import math
import random
import pygame

from core import settings
from ui.widgets import draw_beveled_panel


class IntroCutscene:
    """Multi-scene duration-matched animated sci-fi lore cutscene leading into the Sanctuary Lobby."""

    SCENES = settings.INTRO_CUTSCENE_SCENES

    FADE_TIME = 0.45
    TYPE_SPEED = settings.CUTSCENE_TYPE_SPEED
    CUTSCENE_FPS = settings.CUTSCENE_FPS

    def __init__(self, assets) -> None:
        self.assets = assets
        self.scene_idx = 0
        self.scene_timer = 0.0
        self.post_text_timer = 0.0
        self.total_timer = 0.0
        self.chars_shown = 0
        self._blip_cd = 0.0
        self._done = False
        self.was_skipped = False
        self._transitioning_out = False
        self._out_fade_timer = 0.0

        self._scene_flags: set[str] = set()
        self._flash_alpha = 0.0
        self._flash_color = (255, 48, 76)
        self._shake_timer = 0.0
        self._shake_mag = 0

        self._veil = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self._fade_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._fade_surf.fill((8, 10, 18))

        self._rng = random.Random(1337)
        self._smoke: list[list] = []
        self._particles: list[list] = []
        self.reset()

    def reset(self) -> None:
        """Reset cutscene cleanly back to Scene 1."""
        self.scene_idx = 0
        self.scene_timer = 0.0
        self.post_text_timer = 0.0
        self.total_timer = 0.0
        self.chars_shown = 0
        self._blip_cd = 0.0
        self._done = False
        self.was_skipped = False
        self._transitioning_out = False
        self._out_fade_timer = 0.0
        self._scene_flags.clear()
        self._flash_alpha = 0.0
        self._shake_timer = 0.0
        self._shake_mag = 0
        self._init_scene_fx(0)

    def _init_scene_fx(self, idx: int) -> None:
        self._scene_flags.clear()
        self._smoke.clear()
        self._particles.clear()
        kind = self.SCENES[idx]["kind"]
        accent = self.SCENES[idx]["accent"]

        if kind in ("breach", "hero_fall"):
            for i in range(6):
                self._smoke.append([
                    self._rng.uniform(-60.0, settings.SCREEN_WIDTH + 60.0),
                    self._rng.uniform(120.0, 410.0),
                    self._rng.uniform(-24.0, -10.0),
                    self._rng.uniform(-8.0, -2.0),
                    i % 10,
                    self._rng.randint(75, 130),
                ])

        for _ in range(26):
            if kind == "space":
                vx, vy = self._rng.uniform(-48.0, -14.0), self._rng.uniform(-4.0, 4.0)
                col = self._rng.choice([settings.COLOR_CYAN, settings.COLOR_WHITE, settings.COLOR_AMBER])
            elif kind == "breach":
                vx, vy = self._rng.uniform(-90.0, -20.0), self._rng.uniform(-22.0, 48.0)
                col = self._rng.choice([settings.COLOR_AMBER, settings.COLOR_ORANGE, settings.COLOR_CRIMSON])
            elif kind == "hero_fall":
                vx, vy = self._rng.uniform(-16.0, 16.0), self._rng.uniform(-54.0, -18.0)
                col = self._rng.choice([settings.COLOR_CYAN, settings.COLOR_WHITE, (120, 232, 255)])
            else:
                vx, vy = self._rng.uniform(-12.0, 12.0), self._rng.uniform(-32.0, -10.0)
                col = self._rng.choice([accent, settings.COLOR_WHITE, settings.COLOR_CYAN])
            self._particles.append([
                self._rng.uniform(20.0, settings.SCREEN_WIDTH - 20.0),
                self._rng.uniform(60.0, 460.0),
                vx,
                vy,
                col,
                self._rng.randint(2, 3),
            ])

    def _begin_next_scene(self) -> str | None:
        self.scene_idx += 1
        if self.scene_idx >= len(self.SCENES):
            self._done = True
            return "done"
        self.scene_timer = 0.0
        self.post_text_timer = 0.0
        self.chars_shown = 0
        self._blip_cd = 0.0
        self._transitioning_out = False
        self._out_fade_timer = 0.0
        self._init_scene_fx(self.scene_idx)
        return None

    def _advance_scene(self) -> str | None:
        if self._done:
            return "done"
        caption = self.SCENES[self.scene_idx]["caption"]
        if self.chars_shown < len(caption):
            self.chars_shown = len(caption)
            self.post_text_timer = 0.0
            return None
        return self._begin_next_scene()

    def skip(self) -> str:
        self._done = True
        self.was_skipped = True
        self.assets.play_sfx("ui_select")
        return "done"

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """SPACE/ENTER/Click completes caption or advances scene; TAB/ESC skips cleanly."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_TAB, pygame.K_ESCAPE):
                return self.skip()
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.assets.play_sfx("ui_move")
                return self._advance_scene()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.assets.play_sfx("ui_move")
            return self._advance_scene()
        return None

    def update(self, dt: float) -> str | None:
        """Advance 10-frame animations, RPG Pixel SFX triggers, particles & reading-paced holds."""
        if self._done:
            return "done"

        self.total_timer += dt
        self.scene_timer += dt
        if self._flash_alpha > 0.0:
            self._flash_alpha = max(0.0, self._flash_alpha - dt * 360.0)
        if self._shake_timer > 0.0:
            self._shake_timer = max(0.0, self._shake_timer - dt)
            if self._shake_timer <= 0.0:
                self._shake_mag = 0

        scene_cfg = self.SCENES[self.scene_idx]
        kind = scene_cfg["kind"]
        scene_dur = max(0.5, float(scene_cfg["duration"]))
        beat_t = min(1.0, self.scene_timer / scene_dur)

        # Synced RPG Pixel SFX beats per scene
        if kind == "space":
            if self.scene_timer >= 0.45 and "sp_alarm" not in self._scene_flags:
                self._scene_flags.add("sp_alarm")
                self.assets.play_sfx("sfx_alarm_klaxon")
                self._flash_color = (235, 36, 68)
                self._flash_alpha = 95.0
            if beat_t >= 0.24 and "sp_fire" not in self._scene_flags:
                self._scene_flags.add("sp_fire")
                self.assets.play_sfx("sfx_plasma_fire")
            if beat_t >= 0.32 and "sp_boom" not in self._scene_flags:
                self._scene_flags.add("sp_boom")
                self.assets.play_sfx("sfx_hull_explosion")
                self._shake_timer = 0.42
                self._shake_mag = 5

        elif kind == "breach":
            if self.scene_timer >= 0.20 and "br_boom" not in self._scene_flags:
                self._scene_flags.add("br_boom")
                self.assets.play_sfx("sfx_hull_explosion")
                self._flash_color = (255, 118, 48)
                self._flash_alpha = 125.0
                self._shake_timer = 0.45
                self._shake_mag = 6
            if self.scene_timer >= 1.35 and "br_fire" not in self._scene_flags:
                self._scene_flags.add("br_fire")
                self.assets.play_sfx("sfx_plasma_fire")
            if self.scene_timer >= 2.50 and "br_alarm" not in self._scene_flags:
                self._scene_flags.add("br_alarm")
                self.assets.play_sfx("sfx_alarm_klaxon")

        elif kind == "hero_fall":
            if beat_t >= 0.22 and "hf_hit" not in self._scene_flags:
                self._scene_flags.add("hf_hit")
                self.assets.play_sfx("sfx_hero_fall")
                self._flash_color = (255, 48, 82)
                self._flash_alpha = 175.0
                self._shake_timer = 0.42
                self._shake_mag = 7
            if beat_t >= 0.60 and "hf_ghost" not in self._scene_flags:
                self._scene_flags.add("hf_ghost")
                self.assets.play_sfx("sfx_ghost_awaken")
                self._flash_color = (56, 242, 255)
                self._flash_alpha = 115.0

        elif kind == "vessel":
            if self.scene_timer >= 0.25 and "vs_pod" not in self._scene_flags:
                self._scene_flags.add("vs_pod")
                self.assets.play_sfx("sfx_pod_powerup")

        elif kind == "lobby":
            if self.scene_timer >= 0.30 and "lb_awaken" not in self._scene_flags:
                self._scene_flags.add("lb_awaken")
                self.assets.play_sfx("sfx_ghost_awaken")
            if self.scene_timer >= 1.80 and "lb_pod" not in self._scene_flags:
                self._scene_flags.add("lb_pod")
                self.assets.play_sfx("sfx_pod_powerup")

        # Update drifting animated smoke & particles
        for sm in self._smoke:
            sm[0] += sm[2] * dt
            sm[1] += sm[3] * dt
            if sm[0] < -220.0:
                sm[0] = settings.SCREEN_WIDTH + 90.0
                sm[1] = self._rng.uniform(120.0, 410.0)
            if sm[1] < 40.0:
                sm[1] = 410.0

        for p in self._particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[0] < -8.0:
                p[0] = settings.SCREEN_WIDTH + 6.0
                p[1] = self._rng.uniform(52.0, 460.0)
            elif p[0] > settings.SCREEN_WIDTH + 8.0:
                p[0] = -6.0
            if p[1] < 48.0:
                p[1] = 468.0
                p[0] = self._rng.uniform(40.0, settings.SCREEN_WIDTH - 40.0)
            elif p[1] > 480.0:
                p[1] = 60.0

        # Typewriter text progression (NEVER auto-advances until 100% typed + hold_after_text!)
        caption = scene_cfg["caption"]
        prev_c = self.chars_shown
        self.chars_shown = min(len(caption), max(self.chars_shown, int(self.scene_timer * self.TYPE_SPEED)))
        if self.chars_shown > prev_c:
            self._blip_cd -= dt
            if self._blip_cd <= 0.0:
                self.assets.play_sfx("sfx_narrator_blip")
                self._blip_cd = 0.08

        if self.chars_shown >= len(caption):
            self.post_text_timer += dt
            hold = float(scene_cfg["hold_after_text"])
            if self.post_text_timer >= hold:
                if not self._transitioning_out:
                    self._transitioning_out = True
                    self._out_fade_timer = 0.0
                self._out_fade_timer += dt
                if self._out_fade_timer >= self.FADE_TIME:
                    return self._begin_next_scene()

        return None

    def get_current_frame_index(self) -> int:
        """Return strictly non-looping clamped frame index 0..num_frames-1 for the active scene."""
        cfg = self.SCENES[min(self.scene_idx, len(self.SCENES) - 1)]
        num_frames = int(cfg["num_frames"])
        fps = float(cfg.get("fps", self.CUTSCENE_FPS))
        return min(num_frames - 1, max(0, int(self.scene_timer * fps)))

    @staticmethod
    def _wrap_text(font: pygame.font.Font, text: str, max_w: int) -> list[str]:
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

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((8, 10, 18))
        scene_cfg = self.SCENES[min(self.scene_idx, len(self.SCENES) - 1)]
        kind = scene_cfg["kind"]
        f_idx = self.get_current_frame_index()

        ox, oy = 0, 0
        if self._shake_timer > 0.0 and self._shake_mag > 0:
            ox = self._rng.randint(-self._shake_mag, self._shake_mag)
            oy = self._rng.randint(-self._shake_mag, self._shake_mag)

        frame_rect = pygame.Rect(0, 44, settings.SCREEN_WIDTH, 464)
        surface.set_clip(frame_rect)

        # Render the active 10-frame animated scene plate!
        if kind == "space":
            frame_img = self.assets.cutscene["space_frames"][f_idx]
            surface.blit(frame_img, (ox, 44 + oy))
            for px_p, py_p, _, _, col, sz in self._particles:
                pygame.draw.rect(surface, col, (int(px_p), int(py_p), sz, sz))

        elif kind == "breach":
            frame_img = self.assets.cutscene["breach_frames"][f_idx]
            surface.blit(frame_img, (ox, 44 + oy))
            for sm in self._smoke:
                sf = (int(self.total_timer * 8.0) + sm[4]) % len(self.assets.smoke_plume_frames)
                plume = self.assets.smoke_plume_frames[sf]
                plume.set_alpha(sm[5])
                surface.blit(plume, (int(sm[0]) + ox, int(sm[1]) + oy))
            for px_p, py_p, _, _, col, sz in self._particles:
                pygame.draw.rect(surface, col, (int(px_p), int(py_p), sz, sz))

        elif kind == "hero_fall":
            # Hold the final breach backdrop darkly behind the continuous defender-fall -> Ghost arc
            surface.blit(self.assets.cutscene["breach_frames"][-1], (ox, 44 + oy))
            self._veil.fill((10, 14, 26, 152))
            surface.blit(self._veil, (0, 0))
            for sm in self._smoke[:4]:
                sf = (int(self.total_timer * 8.0) + sm[4]) % len(self.assets.smoke_plume_frames)
                plume = self.assets.smoke_plume_frames[sf]
                plume.set_alpha(int(sm[5] * 0.65))
                surface.blit(plume, (int(sm[0]) + ox, int(sm[1]) + oy))
            hero_frames = self.assets.cutscene["hero_fall_frames"]
            hero_img = hero_frames[f_idx]
            progress = f_idx / float(max(1, len(hero_frames) - 1))
            bob = int(round(math.sin(self.scene_timer * 5.0) * 5.0)) if progress >= 0.80 else 0
            surface.blit(hero_img, hero_img.get_rect(center=(settings.SCREEN_WIDTH // 2 + ox, 286 + bob + oy)))
            if progress >= 0.58:
                for px_p, py_p, _, _, col, sz in self._particles:
                    pygame.draw.rect(surface, col, (int(px_p), int(py_p), sz, sz))

        elif kind == "vessel":
            cid = scene_cfg["vessel"]
            frame_img = self.assets.cutscene["vessel_closeups"][cid][f_idx]
            surface.blit(frame_img, (ox, 44 + oy))
            for px_p, py_p, _, _, col, sz in self._particles[:14]:
                pygame.draw.rect(surface, col, (int(px_p), int(py_p), sz, sz))

        else:  # lobby
            frame_img = self.assets.cutscene["lobby_frames"][f_idx]
            surface.blit(frame_img, (ox, 44 + oy))
            for px_p, py_p, _, _, col, sz in self._particles:
                pygame.draw.rect(surface, col, (int(px_p), int(py_p), sz, sz))

        if self._flash_alpha > 2.0:
            c = self._flash_color
            self._veil.fill((c[0], c[1], c[2], min(220, int(self._flash_alpha))))
            surface.blit(self._veil, (0, 0))

        surface.set_clip(None)

        # Top cinematic letterbox bar + scene telemetry log header
        pygame.draw.rect(surface, (8, 10, 18), (0, 0, settings.SCREEN_WIDTH, 44))
        pygame.draw.rect(surface, scene_cfg["accent"], (0, 42, settings.SCREEN_WIDTH, 2))
        tag_surf = self.assets.fonts["small"].render(scene_cfg["tag"], True, scene_cfg["accent"])
        surface.blit(tag_surf, tag_surf.get_rect(midleft=(22, 22)))

        # Scene progress dots in top-right letterbox
        total_dots = len(self.SCENES)
        start_dot_x = settings.SCREEN_WIDTH - 24 - total_dots * 16
        for i in range(total_dots):
            dot_x = start_dot_x + i * 16
            col = scene_cfg["accent"] if i == self.scene_idx else (settings.COLOR_WALL_TOP if i < self.scene_idx else (34, 40, 58))
            pygame.draw.rect(surface, col, (dot_x, 18, 10, 8))

        # Bottom cinematic letterbox & beveled narration caption box
        pygame.draw.rect(surface, (8, 10, 18), (0, 504, settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT - 504))
        pygame.draw.rect(surface, scene_cfg["accent"], (0, 504, settings.SCREEN_WIDTH, 2))

        cap_box = pygame.Rect(32, 514, settings.SCREEN_WIDTH - 64, 92)
        draw_beveled_panel(
            surface,
            cap_box,
            fill_color=(16, 20, 34),
            border_color=scene_cfg["accent"],
            highlight_color=(72, 92, 134),
            shadow_color=(10, 12, 22),
            corner_accents=True,
            accent_color=scene_cfg["accent"],
        )

        shown_text = scene_cfg["caption"][: self.chars_shown]
        lines = self._wrap_text(self.assets.fonts["hud"], shown_text, cap_box.w - 44)
        line_h = 26
        total_h = len(lines) * line_h
        start_y = cap_box.centery - total_h // 2 + 2
        for idx, line in enumerate(lines):
            l_surf = self.assets.fonts["hud"].render(line, True, settings.COLOR_WHITE)
            surface.blit(l_surf, l_surf.get_rect(centerx=cap_box.centerx, top=start_y + idx * line_h))

        prompt = self.assets.fonts["small"].render(
            "[SPACE] Next   |   [TAB / ESC] Skip",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(prompt, prompt.get_rect(bottomright=(settings.SCREEN_WIDTH - 24, settings.SCREEN_HEIGHT - 8)))

        # Smooth cross-fade in/out between scenes and into Sanctuary Lobby
        fade_a = 0
        if self.scene_timer < self.FADE_TIME:
            fade_a = int(round(255.0 * (1.0 - self.scene_timer / self.FADE_TIME)))
        elif self._transitioning_out:
            fade_a = int(round(255.0 * min(1.0, self._out_fade_timer / self.FADE_TIME)))
        if fade_a > 2:
            self._fade_surf.set_alpha(max(0, min(255, fade_a)))
            surface.blit(self._fade_surf, (0, 0))

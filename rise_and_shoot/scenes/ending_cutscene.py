"""
Per-Vessel Animated Ending Cutscene (Harold, MJ, Bai, Dale) for Rise and Shoot.

Dynamically plays a unique 2-scene duration-matched animated ending for whichever
vessel defeated the Jaredian General (non-looping at settings.CUTSCENE_FPS),
then smoothly cross-fades straight into the ScrollingCredits sequence.
"""

import random
import pygame

from core import settings
from ui.widgets import draw_beveled_panel


class EndingCutscene:
    """Vessel-specific 2-scene duration-matched non-looping animated ending cutscene."""

    VESSEL_SCRIPTS = settings.ENDING_CUTSCENE_SCRIPTS

    FADE_TIME = 0.55
    TYPE_SPEED = settings.CUTSCENE_TYPE_SPEED
    FPS = settings.CUTSCENE_FPS

    def __init__(self, assets) -> None:
        self.assets = assets
        self.char_id = settings.DEFAULT_CHARACTER
        self.scene_idx = 0
        self.scene_timer = 0.0
        self.post_text_timer = 0.0
        self.chars_shown = 0
        self._blip_cd = 0.0
        self._done = False
        self._transitioning_out = False
        self._out_fade_timer = 0.0
        self._flags: set[str] = set()

        self._fade_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)).convert()
        self._fade_surf.fill((6, 8, 16))
        self._rng = random.Random(6201)
        self._particles: list[list] = []
        self.start(settings.DEFAULT_CHARACTER)

    def start(self, char_id: str) -> None:
        """Start the 2-scene animated ending for char_id ('harold', 'mj', 'bai', or 'dale')."""
        self.char_id = char_id if char_id in self.VESSEL_SCRIPTS else settings.DEFAULT_CHARACTER
        self.scene_idx = 0
        self.scene_timer = 0.0
        self.post_text_timer = 0.0
        self.chars_shown = 0
        self._blip_cd = 0.0
        self._done = False
        self._transitioning_out = False
        self._out_fade_timer = 0.0
        self._flags.clear()
        self._init_particles()

    def _init_particles(self) -> None:
        self._particles.clear()
        accent = settings.CHARACTER_CONFIGS[self.char_id]["accent"]
        for _ in range(28):
            self._particles.append([
                self._rng.uniform(24.0, settings.SCREEN_WIDTH - 24.0),
                self._rng.uniform(56.0, 480.0),
                self._rng.uniform(-12.0, 12.0),
                self._rng.uniform(-34.0, -10.0),
                self._rng.choice([accent, settings.COLOR_CYAN, settings.COLOR_AMBER, settings.COLOR_WHITE]),
                self._rng.randint(2, 3),
            ])

    @property
    def _scenes(self) -> list[dict]:
        return self.VESSEL_SCRIPTS[self.char_id]

    def _begin_next_scene(self) -> str | None:
        self.scene_idx += 1
        if self.scene_idx >= len(self._scenes):
            self._done = True
            return "done"
        self.scene_timer = 0.0
        self.post_text_timer = 0.0
        self.chars_shown = 0
        self._blip_cd = 0.0
        self._transitioning_out = False
        self._out_fade_timer = 0.0
        self._flags.clear()
        self._init_particles()
        return None

    def _advance(self) -> str | None:
        if self._done:
            return "done"
        caption = self._scenes[self.scene_idx]["caption"]
        if self.chars_shown < len(caption):
            self.chars_shown = len(caption)
            self.post_text_timer = 0.0
            return None
        return self._begin_next_scene()

    def skip(self) -> str:
        self._done = True
        self.assets.play_sfx("ui_select")
        return "done"

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """SPACE/ENTER/Click advances text or scene; TAB/ESC skips directly to Credits."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_TAB, pygame.K_ESCAPE):
                return self.skip()
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.assets.play_sfx("ui_move")
                return self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.assets.play_sfx("ui_move")
            return self._advance()
        return None

    def update(self, dt: float) -> str | None:
        if self._done:
            return "done"

        self.scene_timer += dt
        scene_cfg = self._scenes[self.scene_idx]

        # Synced RPG Pixel SFX flourishes
        if self.scene_idx == 0:
            if self.scene_timer >= 0.25 and "e0_win" not in self._flags:
                self._flags.add("e0_win")
                self.assets.play_sfx("sfx_ending_victory")
            if self.scene_timer >= 1.45 and "e0_mask" not in self._flags:
                self._flags.add("e0_mask")
                self.assets.play_sfx("mask_pickup")
        else:
            if self.scene_timer >= 0.30 and "e1_ghost" not in self._flags:
                self._flags.add("e1_ghost")
                self.assets.play_sfx("sfx_ghost_awaken")

        for p in self._particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[1] < 48.0:
                p[1] = 480.0
                p[0] = self._rng.uniform(24.0, settings.SCREEN_WIDTH - 24.0)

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
            if self.post_text_timer >= float(scene_cfg["hold_after_text"]):
                if not self._transitioning_out:
                    self._transitioning_out = True
                    self._out_fade_timer = 0.0
                self._out_fade_timer += dt
                if self._out_fade_timer >= self.FADE_TIME:
                    return self._begin_next_scene()

        return None

    def get_current_frame_index(self) -> int:
        """Return strictly non-looping clamped frame index 0..num_frames-1 for the active epilogue scene."""
        safe_idx = min(self.scene_idx, len(self._scenes) - 1)
        cfg = self._scenes[safe_idx]
        num_frames = int(cfg["num_frames"])
        fps = float(cfg.get("fps", self.FPS))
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
        surface.fill((6, 8, 16))
        safe_idx = min(self.scene_idx, len(self._scenes) - 1)
        scene_cfg = self._scenes[safe_idx]
        accent = scene_cfg["accent"]
        f_idx = self.get_current_frame_index()

        # 1. Active 10-frame animated vessel ending scene plate
        frame_rect = pygame.Rect(0, 44, settings.SCREEN_WIDTH, 464)
        surface.set_clip(frame_rect)
        frames = self.assets.cutscene["endings"][self.char_id][safe_idx]
        surface.blit(frames[f_idx], (0, 44))
        for px_p, py_p, _, _, col, sz in self._particles:
            pygame.draw.rect(surface, col, (int(px_p), int(py_p), sz, sz))
        surface.set_clip(None)

        # 2. Top cinematic letterbox + vessel epilogue header
        pygame.draw.rect(surface, (8, 10, 18), (0, 0, settings.SCREEN_WIDTH, 44))
        pygame.draw.rect(surface, accent, (0, 42, settings.SCREEN_WIDTH, 2))
        tag_surf = self.assets.fonts["small"].render(scene_cfg["tag"], True, accent)
        surface.blit(tag_surf, tag_surf.get_rect(midleft=(22, 22)))

        for i in range(len(self._scenes)):
            dot_x = settings.SCREEN_WIDTH - 64 + i * 20
            col = accent if i == self.scene_idx else settings.COLOR_WALL_TOP
            pygame.draw.rect(surface, col, (dot_x, 18, 12, 8))

        # 3. Bottom cinematic letterbox & narration box
        pygame.draw.rect(surface, (8, 10, 18), (0, 504, settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT - 504))
        pygame.draw.rect(surface, accent, (0, 504, settings.SCREEN_WIDTH, 2))
        cap_box = pygame.Rect(32, 514, settings.SCREEN_WIDTH - 64, 92)
        draw_beveled_panel(
            surface,
            cap_box,
            fill_color=(16, 20, 34),
            border_color=accent,
            highlight_color=(72, 92, 134),
            shadow_color=(10, 12, 22),
            corner_accents=True,
            accent_color=accent,
        )

        shown = scene_cfg["caption"][: self.chars_shown]
        lines = self._wrap_text(self.assets.fonts["hud"], shown, cap_box.w - 44)
        line_h = 26
        start_y = cap_box.centery - (len(lines) * line_h) // 2 + 2
        for idx, line in enumerate(lines):
            l_surf = self.assets.fonts["hud"].render(line, True, settings.COLOR_WHITE)
            surface.blit(l_surf, l_surf.get_rect(centerx=cap_box.centerx, top=start_y + idx * line_h))

        prompt = self.assets.fonts["small"].render(
            "[SPACE] Next   |   [TAB / ESC] Skip to Credits",
            True,
            settings.COLOR_TEXT_DIM,
        )
        surface.blit(prompt, prompt.get_rect(bottomright=(settings.SCREEN_WIDTH - 24, settings.SCREEN_HEIGHT - 8)))

        # 4. Smooth cross-fade in/out directly into ScrollingCredits
        fade_a = 0
        if self.scene_timer < self.FADE_TIME:
            fade_a = int(round(255.0 * (1.0 - self.scene_timer / self.FADE_TIME)))
        elif self._transitioning_out:
            fade_a = int(round(255.0 * min(1.0, self._out_fade_timer / self.FADE_TIME)))
        if fade_a > 2:
            self._fade_surf.set_alpha(max(0, min(255, fade_a)))
            surface.blit(self._fade_surf, (0, 0))


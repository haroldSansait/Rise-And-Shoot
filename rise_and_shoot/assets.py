"""
Asset loading, integer scaling, horizontal flip caching, hit-flash silhouette
generation, dt-driven SpriteAnimator, and safe pygame.mixer SFX manager.

Golden Rules (Animation Standards.md, SFX Library.md & Asset Import Pipeline.md):
- Load all PNGs and WAVs ONCE at startup AFTER pygame.display.set_mode().
- Always use os.path.join relative to __file__ and .convert_alpha().
- Always scale pixel art using integer pygame.transform.scale() (NEVER smoothscale).
- Pre-cache left/right flips and white hit-flash masks at load time.
- Wrap pygame.mixer calls safely so machines without an audio device never crash.
"""

import os
import pygame

import settings

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def load_image(subfolder: str, filename: str, alpha: bool = True) -> pygame.Surface:
    """Load an image relative to rise_and_shoot/assets/ and optimize its surface."""
    path = os.path.join(ASSETS_DIR, subfolder, filename)
    img = pygame.image.load(path)
    return img.convert_alpha() if alpha else img.convert()


def make_hit_flash(surface: pygame.Surface) -> pygame.Surface:
    """Create a pure white silhouette mask without mutating the source surface."""
    mask = pygame.mask.from_surface(surface)
    return mask.to_surface(
        setcolor=(255, 255, 255, 255),
        unsetcolor=(0, 0, 0, 0),
    ).convert_alpha()


def slice_row(
    sheet: pygame.Surface,
    row: int,
    frame_w: int,
    frame_h: int,
    count: int,
    scale: int = settings.PIXEL_SCALE,
    start_col: int = 0,
    with_flash: bool = True,
) -> dict:
    """Slice one animation row using subsurface(), integer-scale, and pre-cache flips & flashes."""
    right_frames = []
    left_frames = []
    right_flash = []
    left_flash = []

    for offset in range(count):
        col = start_col + offset
        rect = pygame.Rect(col * frame_w, row * frame_h, frame_w, frame_h)
        raw = sheet.subsurface(rect)
        scaled = pygame.transform.scale(raw, (frame_w * scale, frame_h * scale))
        flipped = pygame.transform.flip(scaled, True, False)

        right_frames.append(scaled)
        left_frames.append(flipped)
        if with_flash:
            right_flash.append(make_hit_flash(scaled))
            left_flash.append(make_hit_flash(flipped))

    result = {"right": right_frames, "left": left_frames}
    if with_flash:
        result["right_flash"] = right_flash
        result["left_flash"] = left_flash
    return result


class SpriteAnimator:
    """dt-driven animation state machine sharing pre-cached frame lists."""

    def __init__(self, animations: dict, default_state: str = "idle"):
        self.animations = animations
        self.state = default_state
        self.facing = "right"
        self.frame_index = 0
        self.timer = 0.0
        self.finished = False

    def set_state(self, new_state: str, force_reset: bool = False) -> None:
        if new_state != self.state or force_reset:
            self.state = new_state
            self.frame_index = 0
            self.timer = 0.0
            self.finished = False

    def set_facing(self, dx: float) -> None:
        if dx > 0.01:
            self.facing = "right"
        elif dx < -0.01:
            self.facing = "left"

    def update(self, dt: float) -> None:
        anim = self.animations[self.state]
        frames = anim[self.facing]
        frame_duration = 1.0 / anim["fps"]
        self.timer += dt
        while self.timer >= frame_duration:
            self.timer -= frame_duration
            if self.frame_index + 1 < len(frames):
                self.frame_index += 1
            elif anim.get("loop", True):
                self.frame_index = 0
            else:
                self.finished = True
                break

    def get_image(self, flash: bool = False) -> pygame.Surface:
        anim = self.animations[self.state]
        if flash and (f"{self.facing}_flash" in anim):
            return anim[f"{self.facing}_flash"][self.frame_index]
        return anim[self.facing][self.frame_index]


class AssetManager:
    """Loads and caches every sprite sheet, tile, VFX strip, SFX, shadow, and font once at startup."""

    def __init__(self) -> None:
        self.scale = settings.PIXEL_SCALE

        # 1. Character sprite animations (4x4 uniform grid contract)
        self.character_anims: dict[str, dict] = {}
        character_specs = [
            ("hero", "hero_sheet.png", 16),
            ("scout", "jaredian_scout.png", 16),
            ("trooper", "jaredian_trooper.png", 16),
            ("guard", "jaredian_guard.png", 16),
            ("brute", "jaredian_brute.png", 24),
            ("general_p1", "jaredian_general_p1.png", 32),
            ("general_p2", "jaredian_general_p2.png", 32),
        ]
        hero_sheet = None
        for key, filename, cell_size in character_specs:
            sheet = load_image("sprites", filename, alpha=True)
            if key == "hero":
                hero_sheet = sheet
            self.character_anims[key] = self._build_character_animations(sheet, cell_size)

        # Pre-cached 5x integer-scaled Hero showcase idle animation (80x80) for Main Menu balance
        self.hero_showcase_anims = {
            "idle": {
                **slice_row(hero_sheet, 0, 16, 16, 4, scale=5, with_flash=False),
                "fps": 6.0,
                "loop": True,
            }
        }

        # 2. Dungeon tileset (16x16 native, 8x4 grid -> 48x48 display tiles)
        tileset = load_image("tiles", "dungeon_tileset.png", alpha=True)
        self.tiles = self._slice_tileset(tileset)

        # 3. Projectiles (8x8 native, 4x3 grid -> 24x24 display)
        proj_sheet = load_image("vfx", "projectiles.png", alpha=True)
        self.projectiles = {
            "player": slice_row(proj_sheet, 0, 8, 8, 4, scale=self.scale, with_flash=False)["right"],
            "enemy": slice_row(proj_sheet, 1, 8, 8, 4, scale=self.scale, with_flash=False)["right"],
            "boss": slice_row(proj_sheet, 2, 8, 8, 4, scale=self.scale, with_flash=False)["right"],
        }

        # 4. One-shot VFX strips (16x16 native, 4x3 grid -> 48x48 display)
        fx_sheet = load_image("vfx", "effects.png", alpha=True)
        self.vfx = {
            "muzzle": {
                "frames": slice_row(fx_sheet, 0, 16, 16, 3, scale=self.scale, with_flash=False)["right"],
                "fps": 20.0,
            },
            "impact": {
                "frames": slice_row(fx_sheet, 1, 16, 16, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 18.0,
            },
            "defeat": {
                "frames": slice_row(fx_sheet, 2, 16, 16, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 14.0,
            },
        }

        # 5. Pre-cached grounded shadow ellipses (zero per-frame surface creation)
        self.shadows = {
            "small": self._make_shadow(34, 14),
            "medium": self._make_shadow(52, 20),
            "large": self._make_shadow(74, 26),
        }

        # 6. Pre-cached UI fonts
        self.fonts = {
            "title": pygame.font.SysFont("consolas", 52, bold=True),
            "heading": pygame.font.SysFont("consolas", 30, bold=True),
            "menu": pygame.font.SysFont("consolas", 22, bold=True),
            "hud": pygame.font.SysFont("consolas", 18, bold=True),
            "body": pygame.font.SysFont("consolas", 15, bold=False),
            "small": pygame.font.SysFont("consolas", 13, bold=True),
        }

        # 7. Safe pygame.mixer audio initialization & one-time SFX loading
        self.mixer_ready = False
        self.muted = False
        self.sfx: dict[str, pygame.mixer.Sound] = {}
        self._load_all_sfx()

    def _load_all_sfx(self) -> None:
        """Safely initialize pygame.mixer and load all canonical .wav files once."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.mixer_ready = bool(pygame.mixer.get_init())
        except pygame.error:
            self.mixer_ready = False
            return

        if not self.mixer_ready:
            return

        sfx_dir = os.path.join(ASSETS_DIR, "sfx")
        for key, (filename, volume) in settings.SFX_FILES.items():
            path = os.path.join(sfx_dir, filename)
            if not os.path.isfile(path):
                continue
            try:
                sound = pygame.mixer.Sound(path)
                sound.set_volume(volume)
                self.sfx[key] = sound
            except pygame.error:
                continue

    def play_sfx(self, name: str) -> None:
        """Play a pre-loaded SFX if available and unmuted (no-op otherwise)."""
        if self.muted or not self.mixer_ready:
            return
        sound = self.sfx.get(name)
        if sound is not None:
            try:
                sound.play()
            except pygame.error:
                pass

    def toggle_mute(self) -> bool:
        """Toggle sound mute state and return the new muted boolean."""
        self.muted = not self.muted
        if not self.muted:
            self.play_sfx("ui_select")
        return self.muted

    def _build_character_animations(self, sheet: pygame.Surface, cell_size: int) -> dict:
        """Build standard idle/walk/attack/hit/death animation dictionary from a 4x4 sheet."""
        idle = slice_row(sheet, 0, cell_size, cell_size, 4, scale=self.scale)
        idle.update({"fps": 6.0, "loop": True})

        walk = slice_row(sheet, 1, cell_size, cell_size, 4, scale=self.scale)
        walk.update({"fps": 10.0, "loop": True})

        attack = slice_row(sheet, 2, cell_size, cell_size, 4, scale=self.scale)
        attack.update({"fps": 14.0, "loop": False})

        hit = slice_row(sheet, 3, cell_size, cell_size, 2, scale=self.scale)
        hit.update({"fps": 12.0, "loop": False})

        death = slice_row(sheet, 3, cell_size, cell_size, 4, scale=self.scale)
        death.update({"fps": 10.0, "loop": False})

        return {
            "idle": idle,
            "walk": walk,
            "attack": attack,
            "hit": hit,
            "death": death,
        }

    def _slice_tileset(self, sheet: pygame.Surface) -> dict:
        """Slice dungeon_tileset.png (16x16 cells, 8x4) into named pre-scaled surfaces."""
        def get_tile(col: int, row: int, scale: int = self.scale) -> pygame.Surface:
            raw = sheet.subsurface(pygame.Rect(col * 16, row * 16, 16, 16))
            return pygame.transform.scale(raw, (16 * scale, 16 * scale))

        return {
            "floors": [get_tile(c, 0) for c in range(4)],
            "floor_boss": get_tile(4, 0),
            "walls": [get_tile(5, 0), get_tile(6, 0), get_tile(7, 0)],
            "crate": get_tile(0, 1),
            "pillar": get_tile(1, 1),
            "barricade": get_tile(2, 1),
            "crate_alt": get_tile(3, 1),
            # UI icons scaled 2x -> 32x32 for crisp HUD and level cards
            "heart_full": get_tile(4, 1, scale=2),
            "heart_empty": get_tile(5, 1, scale=2),
            "lock_icon": get_tile(6, 1, scale=2),
            "clear_badge": get_tile(7, 1, scale=2),
            # Spikes (Row 2)
            "spike_safe": get_tile(0, 2),
            "spike_telegraph": get_tile(1, 2),
            "spike_active": [get_tile(2, 2), get_tile(3, 2)],
            # Exit Portal (Row 3)
            "portal_dormant": get_tile(0, 3),
            "portal_active": [get_tile(c, 3) for c in range(1, 5)],
        }

    @staticmethod
    def _make_shadow(width: int, height: int) -> pygame.Surface:
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (10, 12, 20, 115), (0, 0, width, height))
        return surf

    def create_animator(self, entity_key: str) -> SpriteAnimator:
        """Return a fresh SpriteAnimator backed by pre-cached frames."""
        return SpriteAnimator(self.character_anims[entity_key], default_state="idle")

    def create_hero_showcase_animator(self) -> SpriteAnimator:
        """Return a 5x-scaled idle SpriteAnimator for balanced Main Menu display."""
        return SpriteAnimator(self.hero_showcase_anims, default_state="idle")

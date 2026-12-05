"""
Asset loading, integer scaling, horizontal flip caching, hit-flash silhouette
generation, dt-driven SpriteAnimator, and safe pygame.mixer SFX manager.

Golden Rules (Animation Standards.md & SFX Library.md):
- Load all PNGs and WAVs ONCE at startup AFTER pygame.display.set_mode().
- Resolve ASSETS_DIR relative to PROJECT_ROOT using os.path.join (ZIP-safe).
- Always scale pixel art using integer pygame.transform.scale() (NEVER smoothscale).
- Pre-cache left/right flips and white hit-flash masks at load time.
- Wrap pygame.mixer calls safely so machines without an audio device never crash.
"""

from array import array
import os
import sys
import pygame

from core import settings

# ---------------------------------------------------------------------------
# Root-Relative & PyInstaller-Safe Asset Paths
# ---------------------------------------------------------------------------
def get_base_dir() -> str:
    """Return PyInstaller _MEIPASS bundle dir when frozen, else rise_and_shoot/ root."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return str(sys._MEIPASS)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PROJECT_ROOT = get_base_dir()
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")


# ---------------------------------------------------------------------------
# Surface Loading & Sprite Sheet Slicing Helpers
# ---------------------------------------------------------------------------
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


def make_stealth_copy(surface: pygame.Surface, alpha: int = 92) -> pygame.Surface:
    """Create a pre-cached reduced-opacity stealth copy with subtle violet tint (never mutates source)."""
    copy = surface.copy()
    tint = pygame.Surface(copy.get_size(), pygame.SRCALPHA)
    tint.fill((190, 145, 255, alpha))
    copy.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return copy.convert_alpha()


def slice_row(
    sheet: pygame.Surface,
    row: int,
    frame_w: int,
    frame_h: int,
    count: int,
    scale: int = settings.PIXEL_SCALE,
    start_col: int = 0,
    with_flash: bool = True,
    with_stealth: bool = False,
) -> dict:
    """Slice one animation row using subsurface(), integer-scale, and pre-cache flips, flashes & stealth."""
    right_frames = []
    left_frames = []
    right_flash = []
    left_flash = []
    right_stealth = []
    left_stealth = []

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
        if with_stealth:
            right_stealth.append(make_stealth_copy(scaled))
            left_stealth.append(make_stealth_copy(flipped))

    result = {"right": right_frames, "left": left_frames}
    if with_flash:
        result["right_flash"] = right_flash
        result["left_flash"] = left_flash
    if with_stealth:
        result["right_stealth"] = right_stealth
        result["left_stealth"] = left_stealth
    return result


# ---------------------------------------------------------------------------
# Delta-Time Animation Controller
# ---------------------------------------------------------------------------
class SpriteAnimator:
    """dt-driven animation state machine sharing pre-cached frame lists."""

    def __init__(self, animations: dict, default_state: str = "idle") -> None:
        self.animations = animations
        self.state = default_state if default_state in animations else next(iter(animations))
        self.facing = "right"
        self.frame_index = 0
        self.timer = 0.0
        self.finished = False

    def set_state(self, new_state: str, force_reset: bool = False) -> None:
        if new_state not in self.animations:
            return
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

    def get_image(self, flash: bool = False, stealth: bool = False) -> pygame.Surface:
        anim = self.animations[self.state]
        if flash and (f"{self.facing}_flash" in anim):
            return anim[f"{self.facing}_flash"][self.frame_index]
        if stealth and (f"{self.facing}_stealth" in anim):
            return anim[f"{self.facing}_stealth"][self.frame_index]
        return anim[self.facing][self.frame_index]


# ---------------------------------------------------------------------------
# Central Asset & Audio Registry (Loaded Once Before Main Loop)
# ---------------------------------------------------------------------------
class AssetManager:
    """Loads and caches every sprite sheet, weapon, summon, tileset, VFX, SFX, and font once."""

    def __init__(self) -> None:
        self.scale = settings.PIXEL_SCALE  # 2x integer pixel scaling (zero mixels)

        # 1. Character & Summon Sprite Animations
        self.character_anims: dict[str, dict] = {}

        # 1a. Ghost (24x24, 4x3)
        ghost_sheet = load_image("sprites", "ghost_sheet.png", alpha=True)
        self.character_anims["ghost"] = {
            "float_idle": {**slice_row(ghost_sheet, 0, 24, 24, 4, scale=self.scale, with_flash=False), "fps": 6.0, "loop": True},
            "float_move": {**slice_row(ghost_sheet, 1, 24, 24, 4, scale=self.scale, with_flash=False), "fps": 10.0, "loop": True},
            "possess_dive": {**slice_row(ghost_sheet, 2, 24, 24, 4, scale=self.scale, with_flash=False), "fps": 14.0, "loop": False},
        }

        # 1b. Playable Squad (Harold, MJ, Bai, Dale: 24x24, 4x6) + 4x Menu Showcase (96x96)
        self.showcase_anims: dict[str, dict] = {}
        for char_id in ("harold", "mj", "bai", "dale"):
            sheet = load_image("sprites", f"{char_id}_sheet.png", alpha=True)
            self.character_anims[char_id] = self._build_playable_animations(
                sheet, 24, with_stealth=(char_id == "dale")
            )
            self.showcase_anims[char_id] = {
                "idle": {**slice_row(sheet, 2, 24, 24, 4, scale=4, with_flash=False), "fps": 6.0, "loop": True}
            }

        # 1c. Standard 4x4 Entities (Hero fallback, Jaredians, Boss Mech P2 & P3)
        standard_specs = [
            ("hero", "hero_sheet.png", 24),
            ("scout", "jaredian_scout.png", 24),
            ("trooper", "jaredian_trooper.png", 24),
            ("guard", "jaredian_guard.png", 24),
            ("brute", "jaredian_brute.png", 32),
            ("general_p2", "jaredian_general_p2.png", 48),
            ("general_p3", "jaredian_general_p3.png", 48),
        ]
        for key, filename, cell_size in standard_specs:
            sheet = load_image("sprites", filename, alpha=True)
            self.character_anims[key] = self._build_character_animations(sheet, cell_size)
        # Keep general_p1 alias pointing to P2 mech for Main Menu showcase compatibility
        self.character_anims["general_p1"] = self.character_anims["general_p2"]

        # 1c-2. Jaredian General Phase 1 Human Form (32x32, 4x5) & Intro Cutscene Portrait (64x64 @ 3x)
        jared_human = load_image("sprites", "jared_human_sheet.png", alpha=True)
        self.character_anims["jared_human"] = {
            "idle": {**slice_row(jared_human, 0, 32, 32, 4, scale=self.scale), "fps": 6.0, "loop": True},
            "walk": {**slice_row(jared_human, 1, 32, 32, 4, scale=self.scale), "fps": 9.0, "loop": True},
            "pistol_shoot": {**slice_row(jared_human, 2, 32, 32, 4, scale=self.scale), "fps": 14.0, "loop": False},
            "attack": {**slice_row(jared_human, 2, 32, 32, 4, scale=self.scale), "fps": 14.0, "loop": False},
            "command_groom": {**slice_row(jared_human, 3, 32, 32, 4, scale=self.scale), "fps": 10.0, "loop": False},
            "hit": {**slice_row(jared_human, 4, 32, 32, 2, scale=self.scale, start_col=0), "fps": 12.0, "loop": False},
            "mount": {**slice_row(jared_human, 4, 32, 32, 2, scale=self.scale, start_col=2), "fps": 8.0, "loop": False},
            "death": {**slice_row(jared_human, 4, 32, 32, 2, scale=self.scale, start_col=0), "fps": 8.0, "loop": False},
        }

        jared_cut = load_image("sprites", "jared_cutscene_sheet.png", alpha=True)
        self.character_anims["jared_cutscene"] = {
            "talk_idle": {**slice_row(jared_cut, 0, 64, 64, 4, scale=3, with_flash=False), "fps": 8.0, "loop": True},
            "talk_gesture": {**slice_row(jared_cut, 1, 64, 64, 4, scale=3, with_flash=False), "fps": 9.0, "loop": True},
        }

        # 1c-3. Jared's Mask Loot Drop & Lobby Trophy (24x24 @ 2x -> 48x48, 4 frames)
        mask_sheet = load_image("sprites", "jareds_mask.png", alpha=True)
        self.jareds_mask_frames = slice_row(mask_sheet, 0, 24, 24, 4, scale=self.scale, with_flash=False)["right"]
        self.jareds_mask_icon = slice_row(mask_sheet, 0, 24, 24, 1, scale=2, with_flash=False)["right"][0]

        # 1d. Ability Summons (Reinforcements Red-Bandana Soldier, Mt. Kanlaon)
        npa_sheet = load_image("sprites", "summon_npa_soldier.png", alpha=True)
        self.character_anims["npa_soldier"] = {
            "idle": {**slice_row(npa_sheet, 0, 24, 24, 4, scale=self.scale, with_flash=False), "fps": 6.0, "loop": True},
            "walk": {**slice_row(npa_sheet, 1, 24, 24, 4, scale=self.scale, with_flash=False), "fps": 10.0, "loop": True},
            "shoot": {**slice_row(npa_sheet, 2, 24, 24, 4, scale=self.scale, with_flash=False), "fps": 14.0, "loop": False},
        }

        kanlaon_sheet = load_image("sprites", "summon_kanlaon.png", alpha=True)
        self.character_anims["kanlaon"] = {
            "erupt_idle": {**slice_row(kanlaon_sheet, 0, 48, 48, 4, scale=self.scale, with_flash=False), "fps": 7.0, "loop": True},
            "spew_lava": {**slice_row(kanlaon_sheet, 1, 48, 48, 4, scale=self.scale, with_flash=False), "fps": 12.0, "loop": False},
        }

        # 2. Held Weapon Sprites (weapons.png: 24x12 cells, 2 cols x 9 rows)
        weapons_sheet = load_image("sprites", "weapons.png", alpha=True)
        weapon_order = ["pistol", "ak47", "vandal", "karambit", "m16", "hands", "shotgun", "glock17", "sniper"]
        self.weapons: dict[str, dict[str, pygame.Surface]] = {}
        for row_idx, w_key in enumerate(weapon_order):
            raw_idle = weapons_sheet.subsurface(pygame.Rect(0, row_idx * 12, 24, 12))
            raw_fire = weapons_sheet.subsurface(pygame.Rect(24, row_idx * 12, 24, 12))
            scaled_idle = pygame.transform.scale(raw_idle, (48, 24))
            scaled_fire = pygame.transform.scale(raw_fire, (48, 24))
            idle_flip = pygame.transform.flip(scaled_idle, False, True)
            fire_flip = pygame.transform.flip(scaled_fire, False, True)
            pack = {
                "idle": scaled_idle,
                "fire": scaled_fire,
                "idle_flip": idle_flip,
                "fire_flip": fire_flip,
                "icon": pygame.transform.scale(raw_idle, (36, 18)),
            }
            if w_key in ("glock17", "sniper"):
                pack["idle_stealth"] = make_stealth_copy(scaled_idle)
                pack["fire_stealth"] = make_stealth_copy(scaled_fire)
                pack["idle_flip_stealth"] = make_stealth_copy(idle_flip)
                pack["fire_flip_stealth"] = make_stealth_copy(fire_flip)
            self.weapons[w_key] = pack

        # 3. Dungeon Tileset, Dungeon Props & Lobby Tileset
        tileset = load_image("tiles", "dungeon_tileset.png", alpha=True)
        self.tiles = self._slice_dungeon_tileset(tileset)

        props_sheet = load_image("tiles", "dungeon_props.png", alpha=True)
        self.dungeon_props = self._slice_dungeon_props(props_sheet)

        lobby_sheet = load_image("tiles", "lobby_tileset.png", alpha=True)
        self.lobby_tiles = self._slice_lobby_tileset(lobby_sheet)

        # 4. Projectiles (12x12 native @ 2x -> 24x24, 4x10 grid)
        proj_sheet = load_image("vfx", "projectiles.png", alpha=True)
        self.projectiles = {
            "pistol": slice_row(proj_sheet, 0, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "ak47": slice_row(proj_sheet, 1, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "vandal": slice_row(proj_sheet, 2, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "m16": slice_row(proj_sheet, 3, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "shotgun": slice_row(proj_sheet, 4, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "enemy": slice_row(proj_sheet, 5, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "boss": slice_row(proj_sheet, 6, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "sniper": slice_row(proj_sheet, 7, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "boss_pistol": slice_row(proj_sheet, 8, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
            "boss_missile": slice_row(proj_sheet, 9, 12, 12, 4, scale=self.scale, with_flash=False)["right"],
        }
        self.projectiles["player"] = self.projectiles["pistol"]

        # 5. Combat & Ability VFX Strips (24x24 native @ 2x -> 48x48)
        fx_sheet = load_image("vfx", "effects.png", alpha=True)
        ab_sheet = load_image("vfx", "ability_vfx.png", alpha=True)
        self.projectiles["jett_kunai"] = slice_row(ab_sheet, 2, 24, 24, 4, scale=self.scale, with_flash=False)["right"]
        # Pre-cached 50%-scale mini kunai indicator (24x24) for MJ's orbiting halo
        kunai_base = self.projectiles["jett_kunai"][0]
        self.jett_kunai_mini = pygame.transform.scale(
            kunai_base, (max(1, kunai_base.get_width() // 2), max(1, kunai_base.get_height() // 2))
        )

        self.vfx = {
            "muzzle": {
                "frames": slice_row(fx_sheet, 0, 24, 24, 3, scale=self.scale, with_flash=False)["right"],
                "fps": 22.0,
            },
            "impact": {
                "frames": slice_row(fx_sheet, 1, 24, 24, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 18.0,
            },
            "defeat": {
                "frames": slice_row(fx_sheet, 2, 24, 24, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 14.0,
            },
            "deflect": {
                "frames": slice_row(fx_sheet, 3, 24, 24, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 20.0,
            },
            "crate_break": {
                "frames": slice_row(fx_sheet, 4, 24, 24, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 16.0,
            },
            "barrel_explode": {
                "frames": slice_row(fx_sheet, 5, 24, 24, 4, scale=4, with_flash=False)["right"],
                "fps": 16.0,
            },
            "karambit_slash": {
                "frames": slice_row(ab_sheet, 0, 24, 24, 4, scale=3, with_flash=False)["right"],
                "fps": 22.0,
            },
            "hands_punch": {
                "frames": slice_row(ab_sheet, 1, 24, 24, 4, scale=3, with_flash=False)["right"],
                "fps": 24.0,
            },
            "kanlaon_explosion": {
                "frames": slice_row(ab_sheet, 3, 24, 24, 4, scale=4, with_flash=False)["right"],
                "fps": 14.0,
            },
            "kanlaon_meteor": {
                "frames": slice_row(ab_sheet, 4, 24, 24, 4, scale=self.scale, with_flash=False)["right"],
                "fps": 14.0,
            },
        }

        # 6. Pre-cached grounded shadow ellipses & soft portal lighting (zero per-frame Surface allocation)
        portal_glow_sheet = load_image("", "portal_glow.png", alpha=True)
        portal_count = max(1, portal_glow_sheet.get_width() // 112)
        self.portal_glow_frames: list[pygame.Surface] = slice_row(
            portal_glow_sheet, 0, 112, 112, portal_count, scale=1, with_flash=False
        )["right"]
        self.portal_glow_lobby_frames: list[pygame.Surface] = [
            pygame.transform.smoothscale(f, (156, 156)).convert_alpha()
            for f in self.portal_glow_frames
        ]

        self.shadows = {
            "small": load_image("vfx", "shadow_small.png", alpha=True),
            "medium": load_image("vfx", "shadow_medium.png", alpha=True),
            "large": load_image("vfx", "shadow_large.png", alpha=True),
            "boss": load_image("vfx", "shadow_boss.png", alpha=True),
        }

        # Pre-baked architectural wall drop shadows (southern overhang + subtle eastern rim)
        self.wall_shadow_south = self._make_wall_shadow_south(settings.TILE_SIZE, 14)
        self.wall_shadow_east = self._make_wall_shadow_east(8, settings.TILE_SIZE)

        # 6b. Duration-Matched 10-Column Grid Cutscene Sheets, Vessel Close-Ups & Per-Vessel Endings
        def _slice_cutscene_grid(sheet_key: str, scale: int) -> list[pygame.Surface]:
            meta = settings.CUTSCENE_SHEETS[sheet_key]
            alpha = bool(meta["alpha"])
            sheet = load_image("cutscene", meta["filename"], alpha=alpha)
            fw = int(meta["frame_w"])
            fh = int(meta["frame_h"])
            num_frames = int(meta["num_frames"])
            cols = int(meta["cols"])
            frames: list[pygame.Surface] = []
            for idx in range(num_frames):
                col = idx % cols
                row = idx // cols
                raw = sheet.subsurface(pygame.Rect(col * fw, row * fh, fw, fh))
                scaled = pygame.transform.scale(raw, (fw * scale, fh * scale))
                frames.append(scaled.convert_alpha() if alpha else scaled.convert())
            return frames

        self.cutscene = {
            "space_frames": _slice_cutscene_grid("space", scale=4),
            "breach_frames": _slice_cutscene_grid("breach", scale=4),
            "hero_fall_frames": _slice_cutscene_grid("hero_fall", scale=3),
            "lobby_frames": _slice_cutscene_grid("lobby", scale=4),
            "vessel_closeups": {
                cid: _slice_cutscene_grid(f"vessel_{cid}", scale=4)
                for cid in ("harold", "mj", "bai", "dale")
            },
            "endings": {
                cid: [
                    _slice_cutscene_grid(f"ending_{cid}_1", scale=4),
                    _slice_cutscene_grid(f"ending_{cid}_2", scale=4),
                ]
                for cid in ("harold", "mj", "bai", "dale")
            },
            "chat_bubble_panel": load_image("cutscene", "chat_bubble_panel.png", alpha=True),
            "chat_bubble_tail": pygame.transform.scale(
                load_image("cutscene", "chat_bubble_tail.png", alpha=True), (32, 24)
            ).convert_alpha(),
        }

        # 10-frame animated volumetric smoke, boss aura flare, and vessel indicator arrow sheets
        smoke_sheet = load_image("vfx", "smoke_plume_sheet.png", alpha=True)
        self.smoke_plume_frames: list[pygame.Surface] = slice_row(
            smoke_sheet, 0, 96, 64, 10, scale=2, with_flash=False
        )["right"]
        self.smoke_plumes: list[pygame.Surface] = self.smoke_plume_frames

        flare_sheet = load_image("vfx", "boss_aura_flare_sheet.png", alpha=True)
        self.boss_aura_flare_frames: list[pygame.Surface] = slice_row(
            flare_sheet, 0, 96, 96, 10, scale=2, with_flash=False
        )["right"]
        self.boss_aura_flare: pygame.Surface = self.boss_aura_flare_frames[0]

        arrow_sheet = load_image("vfx", "vessel_indicator_arrow_sheet.png", alpha=True)
        self.vessel_indicator_arrow_frames: list[pygame.Surface] = slice_row(
            arrow_sheet, 0, 16, 16, 10, scale=2, with_flash=False
        )["right"]
        self.vessel_indicator_arrow: pygame.Surface = self.vessel_indicator_arrow_frames[0]

        # 7. Pre-cached UI fonts
        self.fonts = {
            "title": pygame.font.SysFont("consolas", 52, bold=True),
            "heading": pygame.font.SysFont("consolas", 30, bold=True),
            "menu": pygame.font.SysFont("consolas", 22, bold=True),
            "hud": pygame.font.SysFont("consolas", 18, bold=True),
            "body": pygame.font.SysFont("consolas", 15, bold=False),
            "small": pygame.font.SysFont("consolas", 13, bold=True),
        }

        # 8. Safe pygame.mixer audio initialization, one-time SFX loading & BGM registry
        self.mixer_ready = False
        self.muted = False
        self.music_volume = settings.DEFAULT_MUSIC_VOLUME
        self.sfx_volume = settings.DEFAULT_SFX_VOLUME
        self.sfx: dict[str, pygame.mixer.Sound] = {}
        self.sfx_muffled: dict[str, pygame.mixer.Sound] = {}
        self._sfx_base_volumes: dict[str, float] = {}
        self._sfx_muffle_scales: dict[str, float] = {}
        self._low_hp_muffle_active = False
        self._muffle_factor = 0.0
        self._bgm_duck = 1.0

        # Root-relative BGM paths (resolved once at startup, Clean-Copy ZIP safe)
        bgm_dir = os.path.join(ASSETS_DIR, "bgm")
        self.bgm_paths: dict[str, str] = {
            key: os.path.join(bgm_dir, filename)
            for key, filename in settings.BGM_FILES.items()
        }
        self._bgm_current: str | None = None
        self._bgm_target: str | None = None
        self._bgm_state = "idle"  # "idle", "fading_out", "fading_in", "playing"
        self._bgm_fade_time = 0.65
        self._bgm_fade_level = 0.0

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
        mixer_info = pygame.mixer.get_init()
        for key, (filename, base_volume) in settings.SFX_FILES.items():
            path = os.path.join(sfx_dir, filename)
            if not os.path.isfile(path):
                continue
            try:
                sound = pygame.mixer.Sound(path)
                self._sfx_base_volumes[key] = base_volume
                sound.set_volume(base_volume * self.sfx_volume)
                self.sfx[key] = sound
                muffled, m_scale = self._build_muffled_sound(sound, mixer_info)
                if muffled is not None:
                    muffled.set_volume(base_volume * self.sfx_volume * m_scale)
                    self.sfx_muffled[key] = muffled
                    self._sfx_muffle_scales[key] = m_scale
            except pygame.error:
                continue

    @staticmethod
    def _build_muffled_sound(
        sound: pygame.mixer.Sound,
        mixer_info: tuple[int, int, int] | None,
    ) -> tuple[pygame.mixer.Sound | None, float]:
        """Pre-build a low-pass filtered Sound copy (pure stdlib array) with safe fallback."""
        try:
            raw = sound.get_raw()
        except pygame.error:
            return (None, 1.0)

        if mixer_info and mixer_info[1] == -16 and mixer_info[2] in (1, 2):
            try:
                channels = mixer_info[2]
                samples = array("h")
                samples.frombytes(raw)
                n = len(samples)
                if channels == 1:
                    prev = 0
                    for i in range(n):
                        prev = prev + ((samples[i] - prev) >> 3)
                        samples[i] = prev
                else:
                    prev_l = 0
                    prev_r = 0
                    for i in range(0, n - 1, 2):
                        prev_l = prev_l + ((samples[i] - prev_l) >> 3)
                        prev_r = prev_r + ((samples[i + 1] - prev_r) >> 3)
                        samples[i] = prev_l
                        samples[i + 1] = prev_r
                return (pygame.mixer.Sound(buffer=samples.tobytes()), 0.65)
            except (pygame.error, ValueError, TypeError):
                pass

        # Safe fallback: volume-ducked copy when mixer format is non-16-bit
        try:
            return (pygame.mixer.Sound(buffer=raw), 0.50)
        except (pygame.error, ValueError, TypeError):
            return (None, 1.0)

    def _apply_music_volume(self) -> None:
        """Apply current music volume * fade * low-HP duck * cinematic duck safely to pygame.mixer.music."""
        if not self.mixer_ready:
            return
        duck = (1.0 - 0.65 * self._muffle_factor) * self._bgm_duck
        vol = 0.0 if self.muted else max(0.0, min(1.0, self.music_volume * self._bgm_fade_level * duck))
        try:
            pygame.mixer.music.set_volume(vol)
        except pygame.error:
            pass

    def set_bgm_duck(self, factor: float) -> None:
        """Temporarily duck BGM volume (0.0..1.0) during cinematic sequences without altering user volume."""
        self._bgm_duck = max(0.0, min(1.0, float(factor)))
        self._apply_music_volume()

    def set_low_hp_muffle(self, active: bool, immediate: bool = False) -> None:
        """Enable/disable low-HP muffled BGM & SFX without altering user volume settings."""
        self._low_hp_muffle_active = bool(active)
        if immediate:
            self._muffle_factor = 1.0 if self._low_hp_muffle_active else 0.0
            self._apply_music_volume()

    def _start_bgm_track(self, track_key: str) -> None:
        """Load and loop the requested BGM track starting at 0 volume for smooth fade-in."""
        self._bgm_current = track_key
        self._bgm_fade_level = 0.0
        if not self.mixer_ready:
            return
        path = self.bgm_paths.get(track_key, "")
        if not path or not os.path.isfile(path):
            return
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.0)
            pygame.mixer.music.play(loops=-1)
        except pygame.error:
            pass

    def play_bgm(self, track_key: str, fade_time: float = 0.65, restart: bool = False) -> None:
        """Request a BGM track with non-blocking smooth fade-out -> fade-in transition."""
        if track_key not in self.bgm_paths:
            return
        if not restart:
            if self._bgm_target == track_key and self._bgm_state in ("playing", "fading_in"):
                return
            if self._bgm_current == track_key and self._bgm_state in ("playing", "fading_in"):
                self._bgm_target = track_key
                return
            if self._bgm_current == track_key and self._bgm_state == "fading_out" and self._bgm_fade_level > 0.0:
                self._bgm_target = track_key
                self._bgm_fade_time = max(0.05, fade_time)
                self._bgm_state = "fading_in"
                return

        self._bgm_target = track_key
        self._bgm_fade_time = max(0.05, fade_time)
        if not restart and self._bgm_current is not None and self._bgm_fade_level > 0.01:
            self._bgm_state = "fading_out"
        else:
            self._start_bgm_track(track_key)
            self._bgm_state = "fading_in"

    def update_music(self, dt: float) -> None:
        """Advance non-blocking BGM fade-out / fade-in and low-HP muffle transitions."""
        target_muffle = 1.0 if self._low_hp_muffle_active else 0.0
        if self._muffle_factor != target_muffle:
            step = dt / 0.35
            if self._muffle_factor < target_muffle:
                self._muffle_factor = min(1.0, self._muffle_factor + step)
            else:
                self._muffle_factor = max(0.0, self._muffle_factor - step)
            self._apply_music_volume()

        if self._bgm_state == "fading_out":
            self._bgm_fade_level = max(0.0, self._bgm_fade_level - (dt / self._bgm_fade_time))
            self._apply_music_volume()
            if self._bgm_fade_level <= 0.0:
                if self._bgm_target is not None:
                    self._start_bgm_track(self._bgm_target)
                    self._bgm_state = "fading_in"
                else:
                    self._bgm_state = "idle"
        elif self._bgm_state == "fading_in":
            self._bgm_fade_level = min(1.0, self._bgm_fade_level + (dt / self._bgm_fade_time))
            self._apply_music_volume()
            if self._bgm_fade_level >= 1.0:
                self._bgm_state = "playing"

    def set_music_volume(self, value: float) -> None:
        """Set master BGM volume (0.0..1.0) and apply immediately."""
        self.music_volume = max(0.0, min(1.0, round(value, 2)))
        self._apply_music_volume()

    def set_sfx_volume(self, value: float) -> None:
        """Set master SFX volume multiplier (0.0..1.0) across all loaded sounds."""
        self.sfx_volume = max(0.0, min(1.0, round(value, 2)))
        for key, sound in self.sfx.items():
            base = self._sfx_base_volumes.get(key, 0.5)
            try:
                sound.set_volume(base * self.sfx_volume)
            except pygame.error:
                pass
        for key, m_sound in self.sfx_muffled.items():
            base = self._sfx_base_volumes.get(key, 0.5)
            m_scale = self._sfx_muffle_scales.get(key, 0.65)
            try:
                m_sound.set_volume(base * self.sfx_volume * m_scale)
            except pygame.error:
                pass

    def play_sfx(self, name: str) -> None:
        """Play a pre-loaded SFX (muffled variant when low-HP muffle is active)."""
        if self.muted or not self.mixer_ready or self.sfx_volume <= 0.0:
            return
        if self._low_hp_muffle_active and name in self.sfx_muffled:
            sound = self.sfx_muffled[name]
        else:
            sound = self.sfx.get(name)
        if sound is not None:
            try:
                sound.play()
            except pygame.error:
                pass

    def toggle_mute(self) -> bool:
        """Toggle master sound mute state (BGM + SFX) and return the new muted boolean."""
        self.muted = not self.muted
        self._apply_music_volume()
        if not self.muted:
            self.play_sfx("ui_select")
        return self.muted

    def _build_playable_animations(
        self, sheet: pygame.Surface, cell_size: int, with_stealth: bool = False
    ) -> dict:
        """Build 6-row playable character animations (dormant, eyes_ignite, idle, walk, attack, ability, hit, death)."""
        dormant = slice_row(sheet, 0, cell_size, cell_size, 4, scale=self.scale, with_stealth=with_stealth)
        dormant.update({"fps": 4.0, "loop": True})

        eyes_ignite = slice_row(sheet, 1, cell_size, cell_size, 4, scale=self.scale, with_stealth=with_stealth)
        eyes_ignite.update({"fps": 9.0, "loop": False})

        idle = slice_row(sheet, 2, cell_size, cell_size, 4, scale=self.scale, with_stealth=with_stealth)
        idle.update({"fps": 6.0, "loop": True})

        walk = slice_row(sheet, 3, cell_size, cell_size, 4, scale=self.scale, with_stealth=with_stealth)
        walk.update({"fps": 10.0, "loop": True})

        attack = slice_row(sheet, 4, cell_size, cell_size, 4, scale=self.scale, with_stealth=with_stealth)
        attack.update({"fps": 14.0, "loop": False})

        ability = slice_row(sheet, 5, cell_size, cell_size, 2, scale=self.scale, start_col=0, with_stealth=with_stealth)
        ability.update({"fps": 10.0, "loop": False})

        hit = slice_row(sheet, 5, cell_size, cell_size, 1, scale=self.scale, start_col=2, with_stealth=with_stealth)
        hit.update({"fps": 12.0, "loop": False})

        death = slice_row(sheet, 5, cell_size, cell_size, 2, scale=self.scale, start_col=2, with_stealth=with_stealth)
        death.update({"fps": 8.0, "loop": False})

        return {
            "dormant": dormant,
            "eyes_ignite": eyes_ignite,
            "idle": idle,
            "walk": walk,
            "attack": attack,
            "ability": ability,
            "hit": hit,
            "death": death,
        }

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

    def _slice_dungeon_tileset(self, sheet: pygame.Surface) -> dict:
        """Slice dungeon_tileset.png (24x24 cells, 8x4) into pre-scaled surfaces."""
        def get_tile(col: int, row: int, scale: int = self.scale) -> pygame.Surface:
            raw = sheet.subsurface(pygame.Rect(col * 24, row * 24, 24, 24))
            return pygame.transform.scale(raw, (24 * scale, 24 * scale))

        return {
            "floors": [get_tile(c, 0) for c in range(4)],
            "floor_boss": get_tile(4, 0),
            "walls": [get_tile(5, 0), get_tile(6, 0), get_tile(7, 0)],
            "crate": get_tile(0, 1),
            "pillar": get_tile(1, 1),
            "barricade": get_tile(2, 1),
            "crate_alt": get_tile(3, 1),
            # Crisp 1x UI icons (24x24 native -> 24x24 clean pixel icons)
            "heart_full": get_tile(4, 1, scale=1),
            "heart_empty": get_tile(5, 1, scale=1),
            "lock_icon": get_tile(6, 1, scale=1),
            "clear_badge": get_tile(7, 1, scale=1),
            # Spikes (Row 2)
            "spike_safe": get_tile(0, 2),
            "spike_telegraph": get_tile(1, 2),
            "spike_active": [get_tile(2, 2), get_tile(3, 2)],
            # Exit Portal (Row 3)
            "portal_dormant": get_tile(0, 3),
            "portal_active": [get_tile(c, 3) for c in range(1, 5)],
        }

    def _slice_dungeon_props(self, sheet: pygame.Surface) -> dict:
        """Slice dungeon_props.png (24x24 cells, 4x5) into pre-scaled prop surfaces."""
        def get24(col: int, row: int) -> pygame.Surface:
            raw = sheet.subsurface(pygame.Rect(col * 24, row * 24, 24, 24))
            return pygame.transform.scale(raw, (24 * self.scale, 24 * self.scale))

        return {
            "machinery": {
                "generator": [get24(f, 0) for f in range(4)],
                "server": [get24(f, 1) for f in range(4)],
                "turbine": [get24(f, 2) for f in range(4)],
            },
            "crate_intact": get24(0, 3),
            "crate_cracked": get24(1, 3),
            "crate_flash": make_hit_flash(get24(0, 3)),
            "barrel_idle": get24(0, 4),
            "barrel_flash": get24(1, 4),
            "heart_pickup": [get24(2, 4), get24(3, 4)],
        }

    def _slice_lobby_tileset(self, sheet: pygame.Surface) -> dict:
        """Slice upgraded lobby_tileset.png (240x144: 24x24 auto-carpet, props + 48x48 portal)."""
        def get24(col: int, row: int) -> pygame.Surface:
            raw = sheet.subsurface(pygame.Rect(col * 24, row * 24, 24, 24))
            return pygame.transform.scale(raw, (24 * self.scale, 24 * self.scale))

        portal_frames = []
        for f in range(4):
            raw = sheet.subsurface(pygame.Rect(f * 48, 96, 48, 48))
            portal_frames.append(pygame.transform.scale(raw, (48 * self.scale, 48 * self.scale)))

        return {
            "floors": [get24(c, 0) for c in range(4)],
            "walls": [get24(4, 0), get24(5, 0)],
            "rug_center": get24(6, 0),
            "rug_top": get24(7, 0),
            "rug_bottom": get24(8, 0),
            "rug_left": get24(9, 0),
            "rug_right": get24(0, 1),
            "rug_tl": get24(1, 1),
            "rug_tr": get24(2, 1),
            "rug_bl": get24(3, 1),
            "rug_br": get24(4, 1),
            "rug_itl": get24(5, 1),
            "rug_itr": get24(6, 1),
            "rug_ibl": get24(7, 1),
            "rug_ibr": get24(8, 1),
            "trophy_pedestal": get24(9, 1),
            "pedestals": {
                "harold": get24(0, 2),
                "mj": get24(1, 2),
                "bai": get24(2, 2),
                "dale": get24(3, 2),
            },
            "torches": [get24(4 + f, 2) for f in range(4)],
            "consoles": [get24(8, 2), get24(9, 2), get24(8, 3), get24(9, 3)],
            "weapon_rack": get24(0, 3),
            "locker": get24(1, 3),
            "bookshelf": get24(2, 3),
            "plant": get24(3, 3),
            "banners": [get24(4, 3), get24(5, 3), get24(6, 3)],
            "portal": portal_frames,
        }

    @staticmethod
    def _make_shadow(width: int, height: int) -> pygame.Surface:
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (10, 12, 20, 115), (0, 0, width, height))
        return surf

    @staticmethod
    def _make_wall_shadow_south(width: int, height: int) -> pygame.Surface:
        """Stepped translucent drop shadow cast southward from walls onto walkable floor."""
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(height):
            t = 1.0 - (y / float(max(1, height)))
            alpha = int(round(108 * (t * t)))
            if alpha > 0:
                pygame.draw.line(surf, (8, 10, 18, alpha), (0, y), (width - 1, y))
        return surf.convert_alpha()

    @staticmethod
    def _make_wall_shadow_east(width: int, height: int) -> pygame.Surface:
        """Subtle translucent shadow strip cast eastward from vertical wall faces."""
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        for x in range(width):
            t = 1.0 - (x / float(max(1, width)))
            alpha = int(round(62 * (t * t)))
            if alpha > 0:
                pygame.draw.line(surf, (8, 10, 18, alpha), (x, 0), (x, height - 1))
        return surf.convert_alpha()

    def create_animator(self, entity_key: str, default_state: str = "idle") -> SpriteAnimator:
        """Return a fresh SpriteAnimator backed by pre-cached frames."""
        return SpriteAnimator(self.character_anims[entity_key], default_state=default_state)

    def create_showcase_animator(self, char_id: str = "harold") -> SpriteAnimator:
        """Return a 4x-scaled idle SpriteAnimator (96x96) for balanced Main Menu display."""
        key = char_id if char_id in self.showcase_anims else "harold"
        return SpriteAnimator(self.showcase_anims[key], default_state="idle")


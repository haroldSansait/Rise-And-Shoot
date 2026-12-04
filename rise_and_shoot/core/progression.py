"""
Persistent progression & settings state enforcing the canonical Level Lock Rule.

Rules (Data and Progression System.md):
- Level 1 is unlocked by default; Levels 2-5 and the Final Boss start locked.
- Clearing Level n (1..4) unlocks Level n+1.
- Clearing Level 5 unlocks the Jaredian General Final Boss.
- Progress & settings auto-save to a local JSON file in the user's app-data dir.
"""

import json
import os

from core import settings


def get_save_path() -> str:
    """Return the platform-specific user save.json path."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "RiseAndShoot", "save.json")
    return os.path.join(os.path.expanduser("~"), ".rise_and_shoot", "save.json")


# ---------------------------------------------------------------------------
# Canonical Persistent Progression & Settings State
# ---------------------------------------------------------------------------
class ProgressionState:
    """Encapsulates the canonical Level Lock Rule and local JSON save persistence."""

    def __init__(self, save_path: str | None = None) -> None:
        self.save_path = save_path if save_path is not None else get_save_path()
        self.unlocked = [True, False, False, False, False]
        self.cleared = [False, False, False, False, False]
        self.boss_unlocked = False
        self.has_jareds_mask = False

        self.music_volume: float = settings.DEFAULT_MUSIC_VOLUME
        self.sfx_volume: float = settings.DEFAULT_SFX_VOLUME
        self.muted: bool = False
        self.fullscreen: bool = False
        # Ephemeral developer cheat toggle (always OFF on fresh launch, never written to save.json)
        self.god_mode: bool = False

        self.load()

    def _reset_progression_fields(self) -> None:
        self.unlocked = [True, False, False, False, False]
        self.cleared = [False, False, False, False, False]
        self.boss_unlocked = False
        self.has_jareds_mask = False

    def load(self) -> None:
        """Load save.json safely; fall back to fresh defaults on missing/corrupt data."""
        self._reset_progression_fields()
        self.music_volume = settings.DEFAULT_MUSIC_VOLUME
        self.sfx_volume = settings.DEFAULT_SFX_VOLUME
        self.muted = False
        self.fullscreen = False

        if not os.path.isfile(self.save_path):
            return

        try:
            with open(self.save_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return

            raw_unlocked = data.get("unlocked")
            if isinstance(raw_unlocked, list) and len(raw_unlocked) == 5:
                self.unlocked = [bool(x) for x in raw_unlocked]
            self.unlocked[0] = True  # Level 1 is never locked

            self.boss_unlocked = bool(data.get("boss_unlocked", False))
            self.has_jareds_mask = bool(
                data.get("jared_mask_unlocked", data.get("has_jareds_mask", False))
            )

            raw_cleared = data.get("cleared")
            if isinstance(raw_cleared, list) and len(raw_cleared) == 5:
                self.cleared = [bool(x) for x in raw_cleared]
            else:
                self.cleared = [self.unlocked[i + 1] for i in range(4)] + [self.boss_unlocked]

            self.music_volume = max(
                0.0, min(1.0, float(data.get("music_volume", settings.DEFAULT_MUSIC_VOLUME)))
            )
            self.sfx_volume = max(
                0.0, min(1.0, float(data.get("sfx_volume", settings.DEFAULT_SFX_VOLUME)))
            )
            self.muted = bool(data.get("muted", False))
            self.fullscreen = bool(data.get("fullscreen", False))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            self._reset_progression_fields()
            self.music_volume = settings.DEFAULT_MUSIC_VOLUME
            self.sfx_volume = settings.DEFAULT_SFX_VOLUME
            self.muted = False
            self.fullscreen = False

    def save(self) -> None:
        """Persist progression & settings to save.json; ignore write errors safely."""
        payload = {
            "unlocked": list(self.unlocked),
            "cleared": list(self.cleared),
            "boss_unlocked": bool(self.boss_unlocked),
            "jared_mask_unlocked": bool(self.has_jareds_mask),
            "music_volume": round(float(self.music_volume), 2),
            "sfx_volume": round(float(self.sfx_volume), 2),
            "muted": bool(self.muted),
            "fullscreen": bool(self.fullscreen),
        }
        try:
            parent = os.path.dirname(os.path.abspath(self.save_path))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except OSError:
            pass

    def reset_progress(self) -> None:
        """Reset level/boss/mask unlocks back to Level 1 only while preserving settings."""
        self._reset_progression_fields()
        self.save()

    def unlock_all_levels(self) -> None:
        """Cheat action: immediately unlock Levels 1-5 and the Final Boss and persist."""
        self.unlocked = [True, True, True, True, True]
        self.boss_unlocked = True
        self.save()

    def restore_default_locks(self) -> None:
        """Cheat action: restore canonical default progression (Level 1 unlocked, 2-5 & Boss locked)."""
        self.unlocked = [True, False, False, False, False]
        self.cleared = [False, False, False, False, False]
        self.boss_unlocked = False
        self.save()

    def toggle_god_mode(self) -> bool:
        """Toggle ephemeral session-only invincibility (defaults OFF every launch)."""
        self.god_mode = not self.god_mode
        return self.god_mode

    def claim_jareds_mask(self) -> None:
        """Record that the player defeated Jaredian General and claimed Jared's Mask."""
        self.has_jareds_mask = True
        self.save()

    def finish_level(self, n: int) -> None:
        """Mark level n (1..5) cleared, unlock level n+1 (or Boss after Level 5), and save."""
        if 1 <= n <= 5:
            self.cleared[n - 1] = True
            if n < 5:
                self.unlocked[n] = True  # Index n corresponds to level n + 1
            else:
                self.boss_unlocked = True  # Boss unlocks strictly after Level 5
            self.save()

    def can_select(self, n: int) -> bool:
        """Return True if level n (1..5) is unlocked."""
        return 1 <= n <= 5 and self.unlocked[n - 1]

    def is_cleared(self, n: int) -> bool:
        """Return True if level n (1..5) has been cleared this session."""
        return 1 <= n <= 5 and self.cleared[n - 1]

    def highest_unlocked_level(self) -> int:
        """Return the highest unlocked level (1..5)."""
        for idx in range(4, -1, -1):
            if self.unlocked[idx]:
                return idx + 1
        return 1


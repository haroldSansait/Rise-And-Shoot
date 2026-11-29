"""
Smooth 2D scrolling camera with map-edge clamping, dt-driven follow lerp,
micro screen shake, and logical-to-world mouse conversion for Rise and Shoot.
"""

import random
import pygame

from core import settings


class Camera:
    """Clamped 2D scrolling camera for extended levels and the Boss Chamber."""

    def __init__(
        self,
        map_w: int,
        map_h: int,
        view_w: int = settings.LOGICAL_W,
        view_h: int = settings.LOGICAL_H - settings.HUD_HEIGHT,
    ) -> None:
        self.map_w = max(view_w, map_w)
        self.map_h = max(view_h, map_h)
        self.view_w = view_w
        self.view_h = view_h
        self.max_x = float(max(0, self.map_w - self.view_w))
        self.max_y = float(max(0, self.map_h - self.view_h))

        self.x = 0.0
        self.y = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0
        self._shake_ox = 0
        self._shake_oy = 0

    def snap_to(self, world_x: float, world_y: float) -> None:
        """Immediately center the camera on (world_x, world_y) within map bounds."""
        target_x = world_x - self.view_w * 0.5
        target_y = (world_y - settings.HUD_HEIGHT) - self.view_h * 0.5
        self.x = max(0.0, min(self.max_x, target_x))
        self.y = max(0.0, min(self.max_y, target_y))

    def trigger_shake(self, duration: float = 0.16, intensity: int = 5) -> None:
        """Trigger or extend micro screen shake."""
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def update(self, dt: float, target_x: float, target_y: float, smoothness: float = 8.5) -> None:
        """Smoothly follow (target_x, target_y) using dt lerp and update shake."""
        desired_x = max(0.0, min(self.max_x, target_x - self.view_w * 0.5))
        desired_y = max(0.0, min(self.max_y, (target_y - settings.HUD_HEIGHT) - self.view_h * 0.5))
        t = min(1.0, dt * smoothness)
        self.x += (desired_x - self.x) * t
        self.y += (desired_y - self.y) * t

        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0
                self._shake_ox = 0
                self._shake_oy = 0
            else:
                s = self.shake_intensity
                self._shake_ox = random.randint(-s, s)
                self._shake_oy = random.randint(-s, s)
        else:
            self._shake_ox = 0
            self._shake_oy = 0

    def get_offset(self) -> tuple[int, int]:
        """Return (offset_x, offset_y) to add to world coordinates when blitting."""
        return (-int(round(self.x)) + self._shake_ox, -int(round(self.y)) + self._shake_oy)

    def screen_to_world(self, logical_pos: tuple[int, int]) -> tuple[int, int]:
        """Convert 960x640 logical screen coordinates to world coordinates."""
        return (int(round(logical_pos[0] + self.x)), int(round(logical_pos[1] + self.y)))

    def get_view_rect(self) -> pygame.Rect:
        """Return the visible world rectangle (for quick tile culling)."""
        return pygame.Rect(
            int(self.x) - settings.TILE_SIZE,
            settings.HUD_HEIGHT + int(self.y) - settings.TILE_SIZE,
            self.view_w + settings.TILE_SIZE * 2,
            self.view_h + settings.TILE_SIZE * 2,
        )


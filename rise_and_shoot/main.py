"""
Rise and Shoot — Entry Point, ProgressionState, and Strict Main Game Loop.

Loop Order (Game Loop and State Machine.md):
    1. Clock & Delta Time (dt capped at 0.05s)
    2. Events (pygame.event.get() — one-time KEYDOWN, mouse & QUIT)
    3. Update(dt) (held keys, AI, bullets, traps, SpriteAnimator)
    4. Draw (world, entities, HUD, overlays)
    5. Flip (pygame.display.flip())
"""

import sys
import pygame

import settings
from assets import AssetManager
from boss import BossFight
from level import Level
from menu import LevelSelect, MainMenu
from screens import GameOverScreen, PauseScreen, VictoryScreen


class ProgressionState:
    """Encapsulates the canonical Level Lock Rule in memory for the session."""

    def __init__(self) -> None:
        self.unlocked = [True, False, False, False, False]
        self.cleared = [False, False, False, False, False]
        self.boss_unlocked = False

    def finish_level(self, n: int) -> None:
        """Mark level n (1..5) cleared and unlock level n+1 (or Boss after Level 5)."""
        if 1 <= n <= 5:
            self.cleared[n - 1] = True
            if n < 5:
                self.unlocked[n] = True  # Index n corresponds to level n + 1
            else:
                self.boss_unlocked = True  # Boss unlocks strictly after Level 5

    def can_select(self, n: int) -> bool:
        """Return True if level n (1..5) is unlocked."""
        return 1 <= n <= 5 and self.unlocked[n - 1]

    def is_cleared(self, n: int) -> bool:
        return 1 <= n <= 5 and self.cleared[n - 1]

    def highest_unlocked_level(self) -> int:
        """Return the highest unlocked level (1..5) for the Main Menu Start button."""
        for idx in range(4, -1, -1):
            if self.unlocked[idx]:
                return idx + 1
        return 1


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
    pygame.display.set_caption(settings.TITLE)
    clock = pygame.time.Clock()

    # Load ALL sprites, tiles, VFX, SFX, shadows, and fonts ONCE after set_mode()
    assets = AssetManager()
    progression = ProgressionState()

    # Screen instances
    main_menu = MainMenu(assets)
    level_select = LevelSelect(assets)
    pause_screen = PauseScreen(assets)
    game_over_screen = GameOverScreen(assets)
    victory_screen = VictoryScreen(assets)

    # Top-level state router
    state = "MAIN_MENU"
    paused_from = "PLAYING"
    current_level_num = 1
    active_level: Level | None = None
    active_boss: BossFight | None = None

    def start_level(level_num: int) -> None:
        nonlocal state, current_level_num, active_level, active_boss
        current_level_num = level_num
        active_level = Level(level_num, assets)
        active_boss = None
        state = "PLAYING"

    def start_boss() -> None:
        nonlocal state, active_level, active_boss
        active_level = None
        active_boss = BossFight(assets)
        state = "BOSS_FIGHT"

    running = True
    while running:
        # 1. Clock & Delta Time (capped at 50ms to prevent tunneling)
        dt = min(clock.tick(settings.FPS) / 1000.0, settings.MAX_DT)

        # 2. Events (one-time presses for menus, pause, confirm, mute, mouse, quit)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

            # Global quick mute toggle (M key)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_m and state != "PAUSED":
                assets.toggle_mute()
                continue

            if state == "MAIN_MENU":
                action = main_menu.handle_event(event)
                if action == "start":
                    start_level(progression.highest_unlocked_level())
                elif action == "level_select":
                    level_select.reset_feedback()
                    state = "LEVEL_SELECT"
                elif action == "quit":
                    running = False

            elif state == "LEVEL_SELECT":
                result = level_select.handle_event(event, progression)
                if result is not None:
                    action, payload = result
                    if action == "play_level" and payload is not None:
                        start_level(payload)
                    elif action == "play_boss":
                        start_boss()
                    elif action == "back":
                        state = "MAIN_MENU"

            elif state == "PLAYING":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    paused_from = state
                    pause_screen.reset()
                    assets.play_sfx("ui_select")
                    state = "PAUSED"
                elif active_level is not None:
                    active_level.handle_event(event)

            elif state == "BOSS_FIGHT":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    paused_from = state
                    pause_screen.reset()
                    assets.play_sfx("ui_select")
                    state = "PAUSED"
                elif active_boss is not None:
                    active_boss.handle_event(event)

            elif state == "PAUSED":
                action = pause_screen.handle_event(event)
                if action == "resume":
                    state = paused_from
                elif action == "restart":
                    if paused_from == "PLAYING":
                        start_level(current_level_num)
                    else:
                        start_boss()
                elif action == "main_menu":
                    state = "MAIN_MENU"

            elif state == "GAME_OVER":
                action = game_over_screen.handle_event(event)
                if action == "retry":
                    if paused_from == "BOSS_FIGHT" or active_boss is not None:
                        start_boss()
                    else:
                        start_level(current_level_num)
                elif action == "main_menu":
                    state = "MAIN_MENU"

            elif state == "VICTORY":
                action = victory_screen.handle_event(event)
                if action == "main_menu":
                    state = "MAIN_MENU"

        if not running:
            break

        # 3. Update(dt)
        keys = pygame.key.get_pressed()

        if state == "MAIN_MENU":
            main_menu.update(dt)

        elif state == "LEVEL_SELECT":
            level_select.update(dt)

        elif state == "PLAYING" and active_level is not None:
            outcome = active_level.update(dt, keys)
            if outcome == "cleared":
                progression.finish_level(current_level_num)
                if current_level_num < 5:
                    start_level(current_level_num + 1)
                else:
                    start_boss()
            elif outcome == "game_over":
                paused_from = "PLAYING"
                game_over_screen.reset()
                assets.play_sfx("game_over")
                state = "GAME_OVER"

        elif state == "BOSS_FIGHT" and active_boss is not None:
            outcome = active_boss.update(dt, keys)
            if outcome == "victory":
                victory_screen.reset()
                assets.play_sfx("victory")
                state = "VICTORY"
            elif outcome == "game_over":
                paused_from = "BOSS_FIGHT"
                game_over_screen.reset()
                assets.play_sfx("game_over")
                state = "GAME_OVER"

        elif state == "PAUSED":
            pause_screen.update(dt)

        elif state == "GAME_OVER":
            game_over_screen.update(dt)

        elif state == "VICTORY":
            victory_screen.update(dt)

        # 4. Draw
        if state == "MAIN_MENU":
            main_menu.draw(screen)

        elif state == "LEVEL_SELECT":
            level_select.draw(screen, progression)

        elif state == "PLAYING" and active_level is not None:
            active_level.draw(screen)

        elif state == "BOSS_FIGHT" and active_boss is not None:
            active_boss.draw(screen)

        elif state == "PAUSED":
            if paused_from == "PLAYING" and active_level is not None:
                active_level.draw(screen)
            elif paused_from == "BOSS_FIGHT" and active_boss is not None:
                active_boss.draw(screen)
            pause_screen.draw(screen)

        elif state == "GAME_OVER":
            if active_boss is not None:
                active_boss.draw(screen)
            elif active_level is not None:
                active_level.draw(screen)
            game_over_screen.draw(screen)

        elif state == "VICTORY":
            if active_boss is not None:
                active_boss.draw(screen)
            victory_screen.draw(screen)

        # 5. Flip
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()

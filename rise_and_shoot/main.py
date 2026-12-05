"""
Rise and Shoot — Thin Entry Point, Resizable/Fullscreen Logical Scaling,
and Top-Level State Router.

Loop Order (Game Loop and State Machine.md):
    1. Clock & Delta Time (dt capped at 0.05s)
    2. Events (pygame.event.get() — window resize, F11 fullscreen, logical mouse, keys, QUIT)
    3. Update(dt) (held keys, AI, bullets, traps, abilities, SpriteAnimator)
    4. Draw onto 960x640 logical canvas -> scale preserving 3:2 aspect ratio with letterboxing
    5. Flip (pygame.display.flip())
"""

import os
import sys
import pygame

# Ensure project root is importable regardless of current working directory
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from core import settings
from core.assets import AssetManager, get_base_dir
from core.progression import ProgressionState
from scenes.boss import BossFight
from scenes.credits_roll import ScrollingCredits
from scenes.ending_cutscene import EndingCutscene
from scenes.intro_cutscene import IntroCutscene
from scenes.level import Level
from scenes.lobby import Lobby
from scenes.menu import LevelSelect, MainMenu
from ui.screens import (
    CheatsPopup,
    ControlsScreen,
    CreditsScreen,
    GameOverScreen,
    PauseScreen,
    SettingsScreen,
    VictoryScreen,
)


# ---------------------------------------------------------------------------
# Logical 960x640 Viewport & Letterbox Mapping Helpers
# ---------------------------------------------------------------------------
def compute_viewport(win_w: int, win_h: int) -> pygame.Rect:
    """Compute centered 3:2 viewport inside any window/monitor size for crisp letterboxing."""
    scale = min(win_w / float(settings.LOGICAL_W), win_h / float(settings.LOGICAL_H))
    vw = max(1, int(round(settings.LOGICAL_W * scale)))
    vh = max(1, int(round(settings.LOGICAL_H * scale)))
    vx = (win_w - vw) // 2
    vy = (win_h - vh) // 2
    return pygame.Rect(vx, vy, vw, vh)


def window_to_logical(pos: tuple[int, int], viewport: pygame.Rect) -> tuple[int, int]:
    """Map actual window/fullscreen mouse coordinates back to the 960x640 logical canvas."""
    lx = int(round((pos[0] - viewport.x) * (settings.LOGICAL_W / float(max(1, viewport.w)))))
    ly = int(round((pos[1] - viewport.y) * (settings.LOGICAL_H / float(max(1, viewport.h)))))
    return (lx, ly)


# ---------------------------------------------------------------------------
# Main Application Loop & State Router
# ---------------------------------------------------------------------------
def main() -> None:
    pygame.init()

    # Resizable display window; every frame renders onto fixed 960x640 logical canvas
    windowed_size = (settings.LOGICAL_W, settings.LOGICAL_H)
    is_fullscreen = False
    display = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
    pygame.display.set_caption(settings.TITLE)
    try:
        icon_path = os.path.join(get_base_dir(), "assets", "app_icon.png")
        if os.path.isfile(icon_path):
            pygame.display.set_icon(pygame.image.load(icon_path).convert_alpha())
    except pygame.error:
        pass
    logical_surface = pygame.Surface((settings.LOGICAL_W, settings.LOGICAL_H)).convert()
    viewport = compute_viewport(*display.get_size())

    clock = pygame.time.Clock()

    # Load ALL sprites, tiles, weapons, VFX, SFX, shadows, and fonts ONCE after set_mode()
    assets = AssetManager()
    progression = ProgressionState()

    # Apply persisted audio & fullscreen settings from save.json
    assets.set_music_volume(progression.music_volume)
    assets.set_sfx_volume(progression.sfx_volume)
    assets.muted = progression.muted
    assets._apply_music_volume()

    # Scene & Overlay instances
    main_menu = MainMenu(assets)
    intro_cutscene = IntroCutscene(assets)
    lobby = Lobby(assets)
    level_select = LevelSelect(assets)
    ending_cutscene = EndingCutscene(assets)
    scrolling_credits = ScrollingCredits(assets)
    cheats_popup = CheatsPopup(assets)
    pause_screen = PauseScreen(assets)
    controls_screen = ControlsScreen(assets)
    settings_screen = SettingsScreen(assets)
    credits_screen = CreditsScreen(assets)
    game_over_screen = GameOverScreen(assets)
    victory_screen = VictoryScreen(assets)

    # Start Main Menu BGM smoothly
    assets.play_bgm("menu")

    # Top-level state router
    state = "MAIN_MENU"
    paused_from = "PLAYING"
    settings_return_state = "MAIN_MENU"
    controls_return_state = "MAIN_MENU"
    current_level_num = 1
    selected_character: str | None = None  # None until possessed in Lobby (defaults to Harold in direct Level Select)
    intro_played = False
    boss_elapsed_time = 0.0
    active_level: Level | None = None
    active_boss: BossFight | None = None

    def get_active_character() -> str:
        return selected_character if selected_character in settings.CHARACTER_CONFIGS else settings.DEFAULT_CHARACTER

    def toggle_fullscreen() -> None:
        nonlocal display, is_fullscreen, windowed_size, viewport
        if not is_fullscreen:
            windowed_size = display.get_size()
            try:
                display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                is_fullscreen = True
            except pygame.error:
                display = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
                is_fullscreen = False
        else:
            is_fullscreen = False
            display = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
        viewport = compute_viewport(*display.get_size())

    def sync_settings_to_save() -> None:
        if (
            progression.music_volume != assets.music_volume
            or progression.sfx_volume != assets.sfx_volume
            or progression.muted != assets.muted
            or progression.fullscreen != is_fullscreen
        ):
            progression.music_volume = assets.music_volume
            progression.sfx_volume = assets.sfx_volume
            progression.muted = assets.muted
            progression.fullscreen = is_fullscreen
            progression.save()

    if progression.fullscreen and not is_fullscreen:
        toggle_fullscreen()

    def enter_lobby(
        keep_possessed: str | None = None,
        show_vessel_indicator: bool = False,
        fade_in: bool = False,
        from_intro: bool = False,
    ) -> None:
        nonlocal state
        assets.set_bgm_duck(1.0)
        assets.set_low_hp_muffle(False, immediate=True)
        lobby.on_enter(
            keep_possessed=keep_possessed,
            show_vessel_indicator=show_vessel_indicator,
            fade_in=fade_in,
            from_intro=from_intro,
        )
        assets.play_bgm("menu")
        state = "LOBBY"

    def start_intro_cutscene() -> None:
        nonlocal state
        assets.set_bgm_duck(1.0)
        assets.set_low_hp_muffle(False, immediate=True)
        intro_cutscene.reset()
        assets.play_bgm("intro", fade_time=0.8)
        state = "INTRO_CUTSCENE"

    def start_level(level_num: int, carry_hp: float | None = None) -> None:
        nonlocal state, current_level_num, active_level, active_boss
        assets.set_bgm_duck(1.0)
        assets.set_low_hp_muffle(False, immediate=True)
        current_level_num = level_num
        active_level = Level(
            level_num,
            assets,
            char_id=get_active_character(),
            starting_hp=carry_hp,
            god_mode=progression.god_mode,
        )
        active_boss = None
        assets.play_bgm("level")
        state = "PLAYING"

    def start_boss(carry_hp: float | None = None) -> None:
        nonlocal state, active_level, active_boss, boss_elapsed_time
        assets.set_bgm_duck(1.0)
        assets.set_low_hp_muffle(False, immediate=True)
        active_level = None
        boss_elapsed_time = 0.0
        active_boss = BossFight(
            assets,
            char_id=get_active_character(),
            starting_hp=carry_hp,
            god_mode=progression.god_mode,
        )
        assets.play_bgm("boss", fade_time=1.8, restart=True)
        state = "BOSS_FIGHT"

    running = True
    while running:
        # 1. Clock & Delta Time (capped at 50ms to prevent tunneling)
        dt = min(clock.tick(settings.FPS) / 1000.0, settings.MAX_DT)

        # 2. Events (window resize, fullscreen toggle, mapped logical mouse, keys, quit)
        for raw_event in pygame.event.get():
            if raw_event.type == pygame.QUIT:
                running = False
                break

            if raw_event.type == pygame.VIDEORESIZE and not is_fullscreen:
                windowed_size = (max(480, raw_event.w), max(320, raw_event.h))
                display = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
                viewport = compute_viewport(*display.get_size())
                continue

            # Global Fullscreen Toggle: F11 or Alt+Enter
            if raw_event.type == pygame.KEYDOWN:
                if raw_event.key == pygame.K_F11 or (
                    raw_event.key == pygame.K_RETURN and (raw_event.mod & pygame.KMOD_ALT)
                ):
                    toggle_fullscreen()
                    sync_settings_to_save()
                    continue

                # Global quick mute toggle (M key)
                if raw_event.key == pygame.K_m and state != "PAUSED":
                    assets.toggle_mute()
                    sync_settings_to_save()
                    continue

            # Map window-space mouse coordinates cleanly to 960x640 logical space
            if raw_event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                mapped_dict = dict(raw_event.dict)
                mapped_dict["pos"] = window_to_logical(raw_event.pos, viewport)
                event = pygame.event.Event(raw_event.type, mapped_dict)
            else:
                event = raw_event

            # Intercept modal Cheats Popup input when open over Main Menu or Level Select
            if cheats_popup.is_open and state in ("MAIN_MENU", "LEVEL_SELECT"):
                c_act = cheats_popup.handle_event(event)
                if c_act == "unlock_all":
                    progression.unlock_all_levels()
                    cheats_popup.set_feedback("ALL LEVELS & BOSS UNLOCKED!", settings.COLOR_LIME)
                    assets.play_sfx("sfx_cheat_unlock")
                elif c_act == "restore_locks":
                    progression.restore_default_locks()
                    intro_played = False
                    selected_character = None
                    main_menu.set_character(settings.DEFAULT_CHARACTER)
                    cheats_popup.set_feedback("LEVEL LOCKS RESTORED (LV 1 ONLY)", settings.COLOR_AMBER)
                    assets.play_sfx("sfx_cheat_unlock")
                elif c_act == "warp_boss":
                    progression.unlock_all_levels()
                    cheats_popup.close()
                    start_boss()
                elif c_act == "toggle_god_mode":
                    gm = progression.toggle_god_mode()
                    cheats_popup.set_feedback(
                        "INVINCIBILITY: ON" if gm else "INVINCIBILITY: OFF",
                        settings.COLOR_VIOLET if gm else settings.COLOR_TEXT_DIM,
                    )
                continue

            if state == "MAIN_MENU":
                action = main_menu.handle_event(event)
                if action == "start":
                    if not intro_played or selected_character is None:
                        start_intro_cutscene()
                    else:
                        enter_lobby(keep_possessed=selected_character)
                elif action == "level_select":
                    level_select.reset_feedback()
                    state = "LEVEL_SELECT"
                elif action == "cheats":
                    cheats_popup.open()
                elif action == "controls":
                    controls_return_state = "MAIN_MENU"
                    controls_screen.reset()
                    state = "CONTROLS"
                elif action == "settings":
                    settings_return_state = "MAIN_MENU"
                    settings_screen.reset()
                    state = "SETTINGS"
                elif action == "credits":
                    credits_screen.reset()
                    state = "CREDITS"
                elif action == "quit":
                    running = False

            elif state == "INTRO_CUTSCENE":
                if intro_cutscene.handle_event(event) == "done":
                    intro_played = True
                    natural_finish = not intro_cutscene.was_skipped
                    enter_lobby(
                        keep_possessed=None,
                        show_vessel_indicator=True,
                        fade_in=True,
                        from_intro=natural_finish,
                    )

            elif state == "CONTROLS":
                action = controls_screen.handle_event(event)
                if action == "back":
                    state = controls_return_state

            elif state == "SETTINGS":
                action = settings_screen.handle_event(event)
                if action == "toggle_fullscreen":
                    toggle_fullscreen()
                elif action == "reset_progress":
                    progression.reset_progress()
                    intro_played = False
                    selected_character = None
                    main_menu.set_character(settings.DEFAULT_CHARACTER)
                elif action == "back":
                    state = settings_return_state
                sync_settings_to_save()

            elif state == "CREDITS":
                action = credits_screen.handle_event(event)
                if action == "back":
                    state = "MAIN_MENU"

            elif state == "CREDITS_ROLL":
                if scrolling_credits.handle_event(event) == "done":
                    assets.play_bgm("menu")
                    state = "MAIN_MENU"

            elif state == "LOBBY":
                result = lobby.handle_event(event)
                if result is not None and result[0] == "back":
                    if lobby.possessed_char is not None:
                        selected_character = lobby.possessed_char
                        main_menu.set_character(selected_character)
                    state = "MAIN_MENU"

            elif state == "LEVEL_SELECT":
                result = level_select.handle_event(event, progression)
                if result is not None:
                    action, payload = result
                    if action == "play_level" and payload is not None:
                        if payload == 1 and not intro_played and selected_character is None:
                            start_intro_cutscene()
                        else:
                            start_level(payload)
                    elif action == "play_boss":
                        start_boss()
                    elif action == "cheats":
                        cheats_popup.open()
                    elif action == "lobby":
                        enter_lobby(keep_possessed=selected_character, show_vessel_indicator=(selected_character is None))
                    elif action == "back":
                        state = "MAIN_MENU"

            elif state == "PLAYING":
                if active_level is not None and active_level.is_wasted:
                    w_act = active_level.handle_event(event)
                    if w_act == "restart":
                        start_level(current_level_num)
                    elif w_act == "main_menu":
                        assets.set_bgm_duck(1.0)
                        assets.set_low_hp_muffle(False, immediate=True)
                        assets.play_bgm("menu")
                        state = "MAIN_MENU"
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    paused_from = state
                    pause_screen.reset()
                    assets.play_sfx("ui_select")
                    state = "PAUSED"
                elif active_level is not None:
                    active_level.handle_event(event)

            elif state == "BOSS_FIGHT":
                if active_boss is not None and active_boss.is_wasted:
                    w_act = active_boss.handle_event(event)
                    if w_act == "restart":
                        start_boss()
                    elif w_act == "main_menu":
                        assets.set_bgm_duck(1.0)
                        assets.set_low_hp_muffle(False, immediate=True)
                        assets.play_bgm("menu")
                        state = "MAIN_MENU"
                elif (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and active_boss is not None
                    and active_boss.sub_state not in ("CUTSCENE", "PHASE_TRANSITION")
                ):
                    paused_from = state
                    pause_screen.reset()
                    assets.play_sfx("ui_select")
                    state = "PAUSED"
                elif active_boss is not None:
                    active_boss.handle_event(event)

            elif state == "PAUSED":
                prev_muted = assets.muted
                action = pause_screen.handle_event(event)
                if assets.muted != prev_muted:
                    sync_settings_to_save()
                if action == "resume":
                    state = paused_from
                elif action == "controls":
                    controls_return_state = "PAUSED"
                    controls_screen.reset()
                    state = "CONTROLS"
                elif action == "settings":
                    settings_return_state = "PAUSED"
                    settings_screen.reset()
                    state = "SETTINGS"
                elif action == "restart":
                    if paused_from == "PLAYING":
                        start_level(current_level_num)
                    else:
                        start_boss()
                elif action == "main_menu":
                    assets.set_low_hp_muffle(False, immediate=True)
                    assets.play_bgm("menu")
                    state = "MAIN_MENU"

            elif state == "GAME_OVER":
                action = game_over_screen.handle_event(event)
                if action == "retry":
                    if paused_from == "BOSS_FIGHT" or active_boss is not None:
                        start_boss()
                    else:
                        start_level(current_level_num)
                elif action == "main_menu":
                    assets.set_low_hp_muffle(False, immediate=True)
                    assets.play_bgm("menu")
                    state = "MAIN_MENU"

            elif state == "VICTORY":
                victory_screen.handle_event(event)

            elif state == "ENDING_CUTSCENE":
                if ending_cutscene.handle_event(event) == "done":
                    scrolling_credits.reset()
                    assets.play_bgm("ending", fade_time=0.8)
                    state = "CREDITS_ROLL"

        if not running:
            break

        # 3. Update(dt) with logical mouse coordinates & non-blocking BGM fade
        assets.update_music(dt)
        keys = pygame.key.get_pressed()
        logical_mouse = window_to_logical(pygame.mouse.get_pos(), viewport)

        if cheats_popup.is_open:
            cheats_popup.update(dt)

        if state == "MAIN_MENU":
            main_menu.update(dt)

        elif state == "INTRO_CUTSCENE":
            if intro_cutscene.update(dt) == "done":
                intro_played = True
                natural_finish = not intro_cutscene.was_skipped
                enter_lobby(
                    keep_possessed=None,
                    show_vessel_indicator=True,
                    fade_in=True,
                    from_intro=natural_finish,
                )

        elif state == "CONTROLS":
            if controls_return_state == "MAIN_MENU":
                main_menu.update(dt)
            controls_screen.update(dt)

        elif state == "SETTINGS":
            if settings_return_state == "MAIN_MENU":
                main_menu.update(dt)
            settings_screen.update(dt)

        elif state == "CREDITS":
            main_menu.update(dt)
            credits_screen.update(dt)

        elif state == "CREDITS_ROLL":
            if scrolling_credits.update(dt, keys) == "done":
                assets.play_bgm("menu")
                state = "MAIN_MENU"

        elif state == "LOBBY":
            result = lobby.update(dt, keys, mouse_pos=logical_mouse)
            if result is not None and result[0] == "enter_level_select" and result[1] is not None:
                selected_character = result[1]
                main_menu.set_character(selected_character)
                level_select.reset_feedback()
                state = "LEVEL_SELECT"

        elif state == "LEVEL_SELECT":
            level_select.update(dt)

        elif state == "PLAYING" and active_level is not None:
            outcome = active_level.update(dt, keys, mouse_pos=logical_mouse)
            if outcome == "cleared":
                progression.finish_level(current_level_num)
                remaining_hp = active_level.player.hp
                if current_level_num < 5:
                    start_level(current_level_num + 1, carry_hp=remaining_hp)
                else:
                    start_boss(carry_hp=remaining_hp)
            elif outcome == "game_over":
                assets.set_low_hp_muffle(False, immediate=True)
                paused_from = "PLAYING"
                game_over_screen.reset()
                assets.play_sfx("game_over")
                state = "GAME_OVER"

        elif state == "BOSS_FIGHT" and active_boss is not None:
            if active_boss.sub_state == "COMBAT":
                boss_elapsed_time += dt
            outcome = active_boss.update(dt, keys, mouse_pos=logical_mouse)
            if outcome == "victory":
                assets.set_low_hp_muffle(False, immediate=True)
                progression.claim_jareds_mask()
                victory_screen.reset(char_id=active_boss.char_id, run_seconds=boss_elapsed_time)
                assets.play_sfx("victory")
                assets.play_bgm("ending", fade_time=0.8)
                state = "VICTORY"
            elif outcome == "game_over":
                assets.set_low_hp_muffle(False, immediate=True)
                paused_from = "BOSS_FIGHT"
                game_over_screen.reset()
                assets.play_sfx("game_over")
                state = "GAME_OVER"

        elif state == "PAUSED":
            pause_screen.update(dt)

        elif state == "GAME_OVER":
            game_over_screen.update(dt)

        elif state == "VICTORY":
            if victory_screen.update(dt) == "ending":
                ending_cutscene.start(victory_screen.vessel_id)
                assets.play_bgm("ending", fade_time=0.8)
                state = "ENDING_CUTSCENE"

        elif state == "ENDING_CUTSCENE":
            if ending_cutscene.update(dt) == "done":
                scrolling_credits.reset()
                assets.play_bgm("ending", fade_time=0.8)
                state = "CREDITS_ROLL"

        # 4. Draw onto fixed 960x640 logical canvas
        if state == "MAIN_MENU":
            main_menu.draw(logical_surface)
            if cheats_popup.is_open:
                cheats_popup.draw(logical_surface, progression)

        elif state == "INTRO_CUTSCENE":
            intro_cutscene.draw(logical_surface)

        elif state == "CONTROLS":
            if controls_return_state == "PAUSED":
                if paused_from == "PLAYING" and active_level is not None:
                    active_level.draw(logical_surface)
                elif paused_from == "BOSS_FIGHT" and active_boss is not None:
                    active_boss.draw(logical_surface)
            else:
                main_menu.draw(logical_surface)
            controls_screen.draw(logical_surface)

        elif state == "SETTINGS":
            if settings_return_state == "PAUSED":
                if paused_from == "PLAYING" and active_level is not None:
                    active_level.draw(logical_surface)
                elif paused_from == "BOSS_FIGHT" and active_boss is not None:
                    active_boss.draw(logical_surface)
            else:
                main_menu.draw(logical_surface)
            settings_screen.draw(logical_surface, is_fullscreen=is_fullscreen)

        elif state == "CREDITS":
            main_menu.draw(logical_surface)
            credits_screen.draw(logical_surface)

        elif state == "CREDITS_ROLL":
            scrolling_credits.draw(logical_surface)

        elif state == "LOBBY":
            lobby.draw(logical_surface, has_jareds_mask=progression.has_jareds_mask)

        elif state == "LEVEL_SELECT":
            level_select.draw(logical_surface, progression, selected_char=get_active_character())
            if cheats_popup.is_open:
                cheats_popup.draw(logical_surface, progression)

        elif state == "PLAYING" and active_level is not None:
            active_level.draw(logical_surface)

        elif state == "BOSS_FIGHT" and active_boss is not None:
            active_boss.draw(logical_surface)

        elif state == "PAUSED":
            if paused_from == "PLAYING" and active_level is not None:
                active_level.draw(logical_surface)
            elif paused_from == "BOSS_FIGHT" and active_boss is not None:
                active_boss.draw(logical_surface)
            pause_screen.draw(logical_surface)

        elif state == "GAME_OVER":
            if active_boss is not None:
                active_boss.draw(logical_surface)
            elif active_level is not None:
                active_level.draw(logical_surface)
            game_over_screen.draw(logical_surface)

        elif state == "VICTORY":
            if active_boss is not None:
                active_boss.draw(logical_surface, suppress_banners=True)
            victory_screen.draw(logical_surface, has_jareds_mask=progression.has_jareds_mask)

        elif state == "ENDING_CUTSCENE":
            ending_cutscene.draw(logical_surface)

        # Crisp nearest-neighbor scale onto actual display window with dark 3:2 letterboxing
        display.fill(settings.COLOR_OUTLINE)
        if viewport.size == (settings.LOGICAL_W, settings.LOGICAL_H):
            display.blit(logical_surface, viewport.topleft)
        else:
            scaled = pygame.transform.scale(logical_surface, viewport.size)
            display.blit(scaled, viewport.topleft)

        # 5. Flip
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()

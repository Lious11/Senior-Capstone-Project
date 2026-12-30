"""Headless rendering smoke tests (SDL dummy video driver)."""
import random

import pygame
import pytest

from neon_serpent.core.board import Food, FoodKind
from neon_serpent.core.controller import GameController
from neon_serpent.core.geometry import Point
from neon_serpent.core.high_scores import HighScoreRepository
from neon_serpent.core.states import Action
from neon_serpent.ui.renderer import (
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    GameRenderer,
)


@pytest.fixture(scope="module", autouse=True)
def pygame_session():
    pygame.display.init()
    pygame.font.init()
    yield
    pygame.quit()


def _colors(surface):
    return {
        surface.get_at((x, y))[:3]
        for y in range(0, WINDOW_HEIGHT, 24)
        for x in range(0, WINDOW_WIDTH, 24)
    }


def test_menu_renders_a_rich_frame_without_a_display(tmp_path):
    renderer = GameRenderer()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    controller = GameController(
        HighScoreRepository(tmp_path / "scores.json"),
        rng=random.Random(1),
    )
    renderer.draw(surface, controller, 0.0)
    assert len(_colors(surface)) > 8
    assert controller.state.key == "menu"


def test_playing_paused_and_gameover_render_and_draw_does_not_mutate_state(
    tmp_path, fixed_strategy
):
    renderer = GameRenderer()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    controller = GameController(
        HighScoreRepository(tmp_path / "scores.json"),
        rng=random.Random(3),
        difficulties=[fixed_strategy(delay=0.5)],
    )
    controller.start_game()
    session = controller.session
    assert session is not None
    session.food = Food(Point(0, 0), FoodKind.APPLE)

    before = (session.snake.body, session.score, session.elapsed)
    renderer.draw(surface, controller, 0.3, [("FIRST BITE UNLOCKED", 2.0)])
    assert len(_colors(surface)) > 8
    assert (session.snake.body, session.score, session.elapsed) == before

    controller.handle_action(Action.PAUSE)
    renderer.draw(surface, controller, 0.4)
    assert len(_colors(surface)) > 8
    controller.handle_action(Action.PAUSE)

    for _ in range(20):
        if controller.state.key == "gameover":
            break
        controller.update(0.5)
    assert controller.state.key == "gameover"
    renderer.draw(surface, controller, 0.5)
    assert len(_colors(surface)) > 8


def test_game_app_loop_runs_one_frame_and_handles_quit(tmp_path):
    from neon_serpent.app import GameApp

    app = GameApp(scores_path=tmp_path / "app_scores.json")
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    app.run()
    assert app.controller.running is False

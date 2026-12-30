"""Generate documentation screenshots with pygame's dummy video driver."""
from __future__ import annotations

import os
import random
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pygame  # noqa: E402

from neon_serpent.core.board import Food, FoodKind  # noqa: E402
from neon_serpent.core.controller import GameController  # noqa: E402
from neon_serpent.core.geometry import Direction, Point  # noqa: E402
from neon_serpent.core.high_scores import HighScoreRepository  # noqa: E402
from neon_serpent.core.states import Action  # noqa: E402
from neon_serpent.ui.renderer import (  # noqa: E402
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    GameRenderer,
)


def _step(controller: GameController, *, eat: FoodKind | None = None,
          turn: Direction | None = None) -> None:
    """Advance exactly one logic tick with a chosen turn and optional food."""
    session = controller.session
    assert session is not None and not session.game_over
    if turn is not None:
        session.request_direction(turn)
    if eat is not None:
        session.food = Food(session.snake.next_head(), eat)
    else:
        session.food = Food(Point(0, 0), FoodKind.APPLE)
    delay = session.step_delay
    ticks = session.update(delay)
    assert ticks == 1, (ticks, delay, session.elapsed)


def _paint_gameplay(controller: GameController) -> None:
    """Eat five foods and then trace a small loop for a nicer screenshot."""
    for _ in range(5):
        _step(controller, eat=FoodKind.APPLE)
    _step(controller)                       # one more step right
    _step(controller, turn=Direction.UP)
    _step(controller)
    _step(controller, turn=Direction.LEFT)
    _step(controller)
    _step(controller)
    _step(controller)
    _step(controller, turn=Direction.DOWN, eat=FoodKind.GOLDEN)
    session = controller.session
    assert session is not None and not session.game_over
    assert session.score > 0


def main() -> int:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots"
    output.mkdir(parents=True, exist_ok=True)
    pygame.display.init()
    pygame.font.init()
    renderer = GameRenderer()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))

    with tempfile.TemporaryDirectory() as directory:
        demo_scores = HighScoreRepository(Path(directory) / "menu_scores.json")
        demo_scores.record("easy", 420)
        demo_scores.record("classic", 1280)
        demo_scores.record("hard", 640)
        menu_controller = GameController(demo_scores, rng=random.Random(11))
        renderer.draw(surface, menu_controller, 1.0)
        pygame.image.save(surface, str(output / "menu.png"))

        game_controller = GameController(
            HighScoreRepository(Path(directory) / "game_scores.json"),
            rng=random.Random(9),
            difficulties=None,
        )
        game_controller.start_game()
        _paint_gameplay(game_controller)
        game_controller.session.food = Food(Point(21, 5), FoodKind.GOLDEN)
        renderer.draw(surface, game_controller, 1.25)
        pygame.image.save(surface, str(output / "gameplay.png"))

        game_controller.handle_action(Action.PAUSE)
        renderer.draw(surface, game_controller, 1.25)
        pygame.image.save(surface, str(output / "paused.png"))

        game_controller.handle_action(Action.PAUSE)
        session = game_controller.session
        assert session is not None
        session.food = Food(Point(0, 0), FoodKind.APPLE)
        for _ in range(200):
            if game_controller.state.key == "gameover":
                break
            game_controller.update(session.step_delay)
        assert game_controller.state.key == "gameover", game_controller.state.key
        renderer.draw(surface, game_controller, 1.5)
        pygame.image.save(surface, str(output / "gameover.png"))

    pygame.quit()
    for path in sorted(output.glob("*.png")):
        print("saved", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

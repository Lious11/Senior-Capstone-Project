import random

from neon_serpent.core.board import Food, FoodKind
from neon_serpent.core.controller import GameController
from neon_serpent.core.events import AchievementUnlocked
from neon_serpent.core.geometry import Point
from neon_serpent.core.high_scores import HighScoreRepository
from neon_serpent.core.states import Action


def _repo(tmp_path):
    return HighScoreRepository(tmp_path / "scores.json")


def test_menu_cycles_through_builtin_difficulties(tmp_path):
    controller = GameController(_repo(tmp_path), rng=random.Random(1))
    assert controller.state.key == "menu"
    assert controller.selected_difficulty.key == "classic"

    controller.handle_action(Action.DOWN)
    assert controller.selected_difficulty.key == "hard"
    controller.handle_action(Action.DOWN)
    assert controller.selected_difficulty.key == "easy"
    controller.handle_action(Action.UP)
    assert controller.selected_difficulty.key == "hard"


def test_confirm_in_menu_starts_the_selected_difficulty(tmp_path):
    controller = GameController(_repo(tmp_path), rng=random.Random(1))
    controller.handle_action(Action.CONFIRM)
    assert controller.state.key == "playing"
    assert controller.session is not None
    assert controller.session.difficulty.key == "classic"
    assert controller.session.score == 0
    assert controller.session.snake.length == 4


def test_pause_freezes_the_session_and_resume_continues(tmp_path, fixed_strategy):
    controller = GameController(
        _repo(tmp_path),
        rng=random.Random(2),
        difficulties=[fixed_strategy(delay=0.5)],
    )
    controller.start_game()
    session = controller.session
    assert session is not None
    session.food = Food(Point(0, 0), FoodKind.APPLE)
    head = session.snake.head

    controller.handle_action(Action.PAUSE)
    assert controller.state.key == "paused"
    controller.update(5.0)
    assert session.snake.head == head
    assert session.elapsed == 0.0

    controller.handle_action(Action.PAUSE)
    assert controller.state.key == "playing"
    controller.update(0.5)
    assert session.snake.head == head + Point(1, 0)


def test_wall_collision_moves_to_gameover_and_records_a_new_best(tmp_path, fixed_strategy):
    strategy = fixed_strategy(delay=0.5)
    repository = _repo(tmp_path)
    controller = GameController(
        repository,
        rng=random.Random(3),
        difficulties=[strategy],
    )
    controller.start_game()
    session = controller.session
    assert session is not None
    session.food = Food(Point(0, 0), FoodKind.APPLE)
    session.score = 120

    for _ in range(20):
        if controller.state.key == "gameover":
            break
        controller.update(0.5)

    assert controller.state.key == "gameover"
    assert session.game_over is True
    assert session.game_over_cause == "wall"
    assert controller.last_run_new_record is True
    assert repository.best("test") == 120
    assert HighScoreRepository(repository.path).best("test") == 120


def test_confirm_after_gameover_restarts_with_the_same_strategy(tmp_path, fixed_strategy):
    strategy = fixed_strategy(delay=0.5)
    controller = GameController(_repo(tmp_path), rng=random.Random(3), difficulties=[strategy])
    controller.start_game()
    old_session = controller.session
    assert old_session is not None
    old_session.food = Food(Point(0, 0), FoodKind.APPLE)
    for _ in range(20):
        if controller.state.key == "gameover":
            break
        controller.update(0.5)
    assert controller.state.key == "gameover"

    controller.handle_action(Action.CONFIRM)
    assert controller.state.key == "playing"
    assert controller.session is not None
    assert controller.session is not old_session
    assert controller.session.difficulty is strategy
    assert controller.session.score == 0
    assert controller.last_run_new_record is False


def test_achievement_events_flow_through_controller_bus_and_reset_on_restart(
    tmp_path, fixed_strategy
):
    controller = GameController(
        _repo(tmp_path),
        rng=random.Random(4),
        difficulties=[fixed_strategy(delay=0.5)],
    )
    unlocked = []
    controller.bus.subscribe(AchievementUnlocked, unlocked.append)
    controller.start_game()
    session = controller.session
    assert session is not None
    from neon_serpent.core.board import FoodKind as Kind
    from neon_serpent.core.geometry import Direction

    session.food = Food(session.snake.head + Direction.RIGHT.delta, Kind.APPLE)
    session.update(0.5)
    assert [event.key for event in unlocked] == ["first_bite"]
    assert "first_bite" in controller.achievements.unlocked

    controller.restart()
    assert controller.achievements.unlocked == frozenset()


def test_menu_and_restart_actions_leave_playing_state(tmp_path, fixed_strategy):
    controller = GameController(
        _repo(tmp_path),
        rng=random.Random(4),
        difficulties=[fixed_strategy(delay=0.5)],
    )
    controller.start_game()
    assert controller.session is not None
    controller.handle_action(Action.MENU)
    assert controller.state.key == "menu"
    assert controller.session is None

    controller.handle_action(Action.CONFIRM)
    assert controller.state.key == "playing"
    first = controller.session
    controller.handle_action(Action.RESTART)
    assert controller.state.key == "playing"
    assert controller.session is not first

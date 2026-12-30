import random

import pytest

from neon_serpent.core.board import Board, Food, FoodKind
from neon_serpent.core.difficulty import HardStrategy
from neon_serpent.core.events import EventBus, FoodEaten, GameOverEvent
from neon_serpent.core.game_session import GameSession
from neon_serpent.core.geometry import Direction, Point
from neon_serpent.core.snake import Snake


def test_new_game_starts_with_a_four_cell_snake_and_free_food(fixed_strategy):
    session = GameSession.new_game(fixed_strategy(delay=0.5), rng=random.Random(1))
    assert session.snake.length == 4
    assert session.snake.head == Point(13, 9)
    assert session.snake.direction is Direction.RIGHT
    assert session.board.obstacles == frozenset()
    assert session.food is not None
    assert session.food.position not in session.snake.body
    assert session.score == 0
    assert session.foods_eaten == 0
    assert session.level == 1
    assert session.game_over is False
    assert session.step_delay == pytest.approx(0.5)


def test_hard_mode_places_obstacles_off_the_starting_snake():
    session = GameSession.new_game(HardStrategy(), rng=random.Random(7))
    assert len(session.board.obstacles) == HardStrategy().obstacle_count() == 8
    assert session.board.obstacles.isdisjoint(session.snake.body)
    assert session.food is not None
    assert session.food.position not in session.board.obstacles
    assert session.food.position not in session.snake.body


def test_update_accumulates_time_and_moves_on_a_tick(fixed_strategy):
    session = GameSession.new_game(fixed_strategy(delay=0.5), rng=random.Random(1))
    session.food = Food(Point(0, 0), FoodKind.APPLE)
    start = session.snake.head

    assert session.update(0.2) == 0
    assert session.snake.head == start
    assert session.elapsed == pytest.approx(0.2)

    assert session.update(0.3) == 1
    assert session.snake.head == start + Direction.RIGHT.delta
    assert session.elapsed == pytest.approx(0.0, abs=1e-6)


def test_large_update_can_run_multiple_ticks(fixed_strategy):
    session = GameSession.new_game(fixed_strategy(delay=0.25), rng=random.Random(1))
    session.food = Food(Point(0, 0), FoodKind.APPLE)
    start = session.snake.head

    assert session.update(0.55) == 2
    assert session.snake.head == start + Point(2, 0)
    assert session.elapsed == pytest.approx(0.05, abs=1e-6)


def test_eating_food_grows_the_snake_scores_and_publishes_an_event(fixed_strategy):
    bus = EventBus()
    events = []
    bus.subscribe(FoodEaten, events.append)
    session = GameSession.new_game(
        fixed_strategy(delay=0.5, apple=10, golden=40),
        rng=random.Random(5),
        bus=bus,
    )
    target = session.snake.head + Direction.RIGHT.delta
    session.food = Food(target, FoodKind.APPLE)

    assert session.update(0.5) == 1
    assert session.snake.head == target
    assert session.snake.length == 5
    assert session.score == 10
    assert session.foods_eaten == 1
    assert len(events) == 1
    event = events[0]
    assert event.kind is FoodKind.APPLE
    assert event.points == 10
    assert event.score == 10
    assert event.length == 5
    assert event.foods_eaten == 1
    assert session.food is not None
    assert session.food.position not in session.snake.body


def test_golden_food_uses_the_strategy_points(fixed_strategy):
    session = GameSession.new_game(
        fixed_strategy(delay=0.5, apple=10, golden=40),
        rng=random.Random(5),
    )
    session.food = Food(session.snake.head + Direction.RIGHT.delta, FoodKind.GOLDEN)
    session.update(0.5)
    assert session.score == 40
    assert session.foods_eaten == 1


def test_hitting_a_wall_ends_the_run_and_publishes_one_event(fixed_strategy):
    bus = EventBus()
    over = []
    bus.subscribe(GameOverEvent, over.append)
    snake = Snake([Point(4, 2), Point(3, 2), Point(2, 2)], Direction.RIGHT)
    session = GameSession(
        Board(6, 6), fixed_strategy(delay=0.5), random.Random(0), bus, snake
    )
    session.food = Food(Point(0, 5), FoodKind.APPLE)

    session.update(0.5)
    assert session.game_over is False
    assert session.snake.head == Point(5, 2)

    session.update(0.5)
    assert session.game_over is True
    assert session.won is False
    assert session.game_over_cause == "wall"
    assert len(over) == 1
    assert (over[0].difficulty_key, over[0].cause, over[0].won) == ("test", "wall", False)

    # Once over, further time cannot move the snake or emit a second event.
    head = session.snake.head
    assert session.update(10.0) == 0
    assert session.snake.head == head
    assert len(over) == 1


def test_hitting_an_obstacle_ends_the_run(fixed_strategy):
    snake = Snake([Point(2, 2), Point(1, 2)], Direction.RIGHT)
    board = Board(6, 6, frozenset({Point(3, 2)}))
    session = GameSession(board, fixed_strategy(delay=0.5), random.Random(0), EventBus(), snake)
    session.food = Food(Point(5, 5), FoodKind.APPLE)

    session.update(0.5)
    assert session.game_over is True
    assert session.game_over_cause == "obstacle"


def test_bit_own_tail_ends_the_run(fixed_strategy):
    # U-shaped snake: moving DOWN puts the head into a non-tail body cell.
    body = [
        Point(3, 3), Point(3, 2), Point(2, 2), Point(2, 3),
        Point(2, 4), Point(3, 4), Point(4, 4),
    ]
    snake = Snake(body, Direction.DOWN)
    session = GameSession(
        Board(8, 8), fixed_strategy(delay=0.5), random.Random(0), EventBus(), snake
    )
    session.food = Food(Point(0, 0), FoodKind.APPLE)

    session.update(0.5)
    assert session.game_over is True
    assert session.game_over_cause == "self"


def test_moving_into_the_vacated_tail_cell_is_allowed(fixed_strategy):
    body = [Point(1, 1), Point(0, 1), Point(0, 2), Point(1, 2), Point(2, 2), Point(2, 1)]
    snake = Snake(body, Direction.RIGHT)
    session = GameSession(
        Board(5, 5), fixed_strategy(delay=0.5), random.Random(0), EventBus(), snake
    )
    session.food = Food(Point(4, 4), FoodKind.APPLE)

    session.update(0.5)
    assert session.game_over is False
    assert session.snake.head == Point(2, 1)
    assert session.snake.length == 6


def test_filling_the_board_wins_the_run(fixed_strategy):
    # 3x3 board with one free cell at (2,0); the head moves into it (UP).
    body = [
        Point(2, 1), Point(2, 2), Point(1, 2), Point(1, 1),
        Point(1, 0), Point(0, 0), Point(0, 1), Point(0, 2),
    ]
    snake = Snake(body, Direction.UP)
    bus = EventBus()
    over = []
    bus.subscribe(GameOverEvent, over.append)
    session = GameSession(
        Board(3, 3), fixed_strategy(delay=0.5), random.Random(0), bus, snake
    )
    assert session.food is not None
    assert session.food.position == Point(2, 0)

    session.update(0.5)
    assert session.snake.length == 9
    assert session.game_over is True
    assert session.won is True
    assert session.game_over_cause == "board_full"
    assert over[-1].won is True
    assert over[-1].cause == "board_full"

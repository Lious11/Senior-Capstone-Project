import pytest

from neon_serpent.core.geometry import Direction, Point
from neon_serpent.core.snake import Snake


def make_snake(direction=Direction.RIGHT):
    return Snake([Point(2, 2), Point(1, 2), Point(0, 2)], direction)


def test_initial_properties():
    snake = make_snake()
    assert snake.head == Point(2, 2)
    assert snake.length == 3
    assert snake.direction is Direction.RIGHT
    assert snake.body == (Point(2, 2), Point(1, 2), Point(0, 2))


def test_advance_moves_head_and_removes_tail():
    snake = make_snake()
    new_head = snake.advance()
    assert new_head == Point(3, 2)
    assert snake.head == Point(3, 2)
    assert snake.body == (Point(3, 2), Point(2, 2), Point(1, 2))
    assert snake.length == 3


def test_growing_keeps_the_tail():
    snake = make_snake()
    snake.advance(grow=True)
    assert snake.length == 4
    assert snake.body[-1] == Point(0, 2)
    assert snake.head == Point(3, 2)


def test_turns_are_queued_and_used_in_order():
    snake = make_snake()
    assert snake.request_direction(Direction.UP) is True
    assert snake.request_direction(Direction.LEFT) is True
    assert snake.next_direction is Direction.UP
    assert snake.next_head() == Point(2, 1)

    snake.advance()
    assert snake.direction is Direction.UP
    assert snake.head == Point(2, 1)
    assert snake.next_direction is Direction.LEFT
    assert snake.next_head() == Point(1, 1)

    snake.advance()
    assert snake.direction is Direction.LEFT
    assert snake.head == Point(1, 1)


def test_reverse_and_same_direction_are_rejected():
    snake = make_snake()
    assert snake.request_direction(Direction.LEFT) is False
    assert snake.request_direction(Direction.RIGHT) is False
    assert snake.request_direction(Direction.UP) is True
    assert snake.request_direction(Direction.DOWN) is False
    assert snake.request_direction(Direction.UP) is False
    assert snake.next_direction is Direction.UP


def test_turn_queue_is_limited_to_two():
    snake = make_snake()
    assert snake.request_direction(Direction.UP) is True
    assert snake.request_direction(Direction.LEFT) is True
    assert snake.request_direction(Direction.DOWN) is False
    assert snake.next_direction is Direction.UP


def test_occupies_can_ignore_the_tail():
    snake = make_snake()
    assert snake.occupies(Point(0, 2)) is True
    assert snake.occupies(Point(0, 2), ignore_tail=True) is False
    assert snake.occupies(Point(1, 2), ignore_tail=True) is True
    assert snake.occupies(Point(9, 9)) is False


def test_invalid_bodies_are_rejected():
    with pytest.raises(ValueError):
        Snake([])
    with pytest.raises(ValueError):
        Snake([Point(1, 1), Point(1, 1)])


def test_direction_delta_and_opposite():
    assert Direction.UP.delta == Point(0, -1)
    assert Direction.RIGHT.delta == Point(1, 0)
    assert Direction.UP.opposite() is Direction.DOWN
    assert Direction.LEFT.opposite() is Direction.RIGHT

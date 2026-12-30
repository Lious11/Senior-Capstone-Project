"""Snake entity: ordered body cells, direction and safe turning."""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable

from .geometry import Direction, Point


class Snake:
    """A snake whose ``body[0]`` is the head and last element is the tail.

    Turns are queued so two quick key presses in one tick can both be honoured
    without allowing the snake to reverse into itself.
    """

    def __init__(self, body: Iterable[Point], direction: Direction = Direction.RIGHT) -> None:
        cells = tuple(body)
        if not cells:
            raise ValueError("Snake body must contain at least one cell")
        if len(set(cells)) != len(cells):
            raise ValueError("Snake body must not contain duplicate cells")
        self._body: deque[Point] = deque(cells)
        self._direction = direction
        self._turns: deque[Direction] = deque()

    @property
    def head(self) -> Point:
        return self._body[0]

    @property
    def body(self) -> tuple[Point, ...]:
        return tuple(self._body)

    @property
    def direction(self) -> Direction:
        return self._direction

    @property
    def length(self) -> int:
        return len(self._body)

    @property
    def next_direction(self) -> Direction:
        """The direction the next :meth:`advance` will actually use."""
        return self._turns[0] if self._turns else self._direction

    def request_direction(self, direction: Direction) -> bool:
        """Queue a turn. Reject reversals and same-direction requests."""
        last = self._turns[-1] if self._turns else self._direction
        if direction is last or direction is last.opposite():
            return False
        if len(self._turns) >= 2:
            return False
        self._turns.append(direction)
        return True

    def next_head(self) -> Point:
        """Return where the head would be after one move, without moving."""
        return self.head + self.next_direction.delta

    def advance(self, grow: bool = False) -> Point:
        """Move one cell; when ``grow`` is true the tail is not removed."""
        if self._turns:
            self._direction = self._turns.popleft()
        new_head = self.head + self._direction.delta
        self._body.appendleft(new_head)
        if not grow:
            self._body.pop()
        return new_head

    def occupies(self, point: Point, *, ignore_tail: bool = False) -> bool:
        """Whether any body cell occupies ``point``.

        ``ignore_tail=True`` models the fact that the tail moves away during a
        non-growing step, so moving into the current tail cell is legal.
        """
        cells = list(self._body)
        if ignore_tail and len(cells) > 1:
            cells = cells[:-1]
        return point in cells

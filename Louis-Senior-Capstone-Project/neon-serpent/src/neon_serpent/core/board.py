"""Playfield and food value objects."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .geometry import Point
from .snake import Snake


class FoodKind(Enum):
    APPLE = "apple"
    GOLDEN = "golden"


@dataclass(frozen=True, slots=True)
class Food:
    position: Point
    kind: FoodKind = FoodKind.APPLE


@dataclass(frozen=True)
class Board:
    """A rectangular grid with optional blocked obstacle cells."""

    width: int
    height: int
    obstacles: frozenset[Point] = frozenset()

    def __post_init__(self) -> None:
        if self.width < 3 or self.height < 3:
            raise ValueError("Board must be at least 3x3")
        for point in self.obstacles:
            if not self.contains(point):
                raise ValueError(f"Obstacle outside board: {point}")

    def contains(self, point: Point) -> bool:
        return 0 <= point.x < self.width and 0 <= point.y < self.height

    def is_blocked(self, point: Point) -> bool:
        return not self.contains(point) or point in self.obstacles

    def free_cells(self, snake: Snake) -> list[Point]:
        """All cells not occupied by the snake or by obstacles, in row order."""
        occupied = set(snake.body) | set(self.obstacles)
        return [
            Point(x, y)
            for y in range(self.height)
            for x in range(self.width)
            if Point(x, y) not in occupied
        ]

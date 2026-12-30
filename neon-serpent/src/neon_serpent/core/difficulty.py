"""Strategy pattern: interchangeable difficulty / scoring algorithms."""
from __future__ import annotations

from abc import ABC, abstractmethod

from .board import FoodKind


class DifficultyStrategy(ABC):
    """Abstract Strategy for one complete rule set of the game.

    A strategy decides how fast the snake moves after a number of foods, how
    many points each food kind is worth, how many obstacles are placed and
    how often golden food appears.
    """

    key: str
    name: str
    tagline: str

    @abstractmethod
    def step_delay(self, foods_eaten: int) -> float:
        """Seconds between game ticks after ``foods_eaten`` foods."""
        raise NotImplementedError

    @abstractmethod
    def points_for(self, kind: FoodKind) -> int:
        """Score awarded for eating one food of ``kind``."""
        raise NotImplementedError

    def obstacle_count(self) -> int:
        """Number of obstacle cells placed at the start of a run."""
        return 0

    def bonus_chance(self) -> float:
        """Probability that the next spawned food is golden."""
        return 0.18


class EasyStrategy(DifficultyStrategy):
    """Gentle linear speed-up, no obstacles, generous bonus food."""

    key = "easy"
    name = "EASY"
    tagline = "Slow start, gentle speed-up, no obstacles."

    def step_delay(self, foods_eaten: int) -> float:
        return max(0.120, 0.180 - 0.003 * foods_eaten)

    def points_for(self, kind: FoodKind) -> int:
        return 25 if kind is FoodKind.GOLDEN else 10

    def bonus_chance(self) -> float:
        return 0.25


class ClassicStrategy(DifficultyStrategy):
    """The familiar Snake rhythm: one wall, growing speed, no obstacles."""

    key = "classic"
    name = "CLASSIC"
    tagline = "Familiar Snake rhythm with a steady speed-up."

    def step_delay(self, foods_eaten: int) -> float:
        return max(0.060, 0.130 * (0.965 ** foods_eaten))

    def points_for(self, kind: FoodKind) -> int:
        return 50 if kind is FoodKind.GOLDEN else 10


class HardStrategy(DifficultyStrategy):
    """Fast exponential speed-up, obstacles and higher stakes scoring."""

    key = "hard"
    name = "HARD"
    tagline = "Fast, obstacle field, high-risk high-reward scoring."

    def step_delay(self, foods_eaten: int) -> float:
        return max(0.050, 0.095 * (0.94 ** foods_eaten))

    def points_for(self, kind: FoodKind) -> int:
        return 75 if kind is FoodKind.GOLDEN else 15

    def obstacle_count(self) -> int:
        return 8

    def bonus_chance(self) -> float:
        return 0.12


def default_difficulties() -> tuple[DifficultyStrategy, ...]:
    """Return the built-in strategy family in menu order."""
    return (EasyStrategy(), ClassicStrategy(), HardStrategy())

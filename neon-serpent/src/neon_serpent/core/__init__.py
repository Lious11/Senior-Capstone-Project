"""Pure game logic - no pygame dependency in this package."""

from .board import Board, Food, FoodKind
from .difficulty import (
    ClassicStrategy,
    DifficultyStrategy,
    EasyStrategy,
    HardStrategy,
    default_difficulties,
)
from .events import (
    AchievementTracker,
    AchievementUnlocked,
    EventBus,
    FoodEaten,
    GameOverEvent,
)
from .game_session import GameSession
from .geometry import Direction, Point
from .high_scores import HighScoreRepository
from .snake import Snake

__all__ = [
    "AchievementTracker",
    "AchievementUnlocked",
    "Board",
    "ClassicStrategy",
    "DifficultyStrategy",
    "Direction",
    "EasyStrategy",
    "EventBus",
    "Food",
    "FoodEaten",
    "FoodKind",
    "GameOverEvent",
    "GameSession",
    "HardStrategy",
    "HighScoreRepository",
    "Point",
    "Snake",
    "default_difficulties",
]

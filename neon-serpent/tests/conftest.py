"""Shared pytest configuration and the tiny test strategy."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pytest

from neon_serpent.core.board import FoodKind
from neon_serpent.core.difficulty import DifficultyStrategy


class FixedStrategy(DifficultyStrategy):
    """A deterministic strategy used only by tests."""

    key = "test"
    name = "TEST"
    tagline = "Deterministic test rules."

    def __init__(self, delay=0.5, apple=10, golden=40, obstacles=0, chance=0.0):
        self.delay = delay
        self.apple = apple
        self.golden = golden
        self.obstacles = obstacles
        self.chance = chance

    def step_delay(self, foods_eaten):
        return self.delay

    def points_for(self, kind):
        return self.golden if kind is FoodKind.GOLDEN else self.apple

    def obstacle_count(self):
        return self.obstacles

    def bonus_chance(self):
        return self.chance


@pytest.fixture
def fixed_strategy():
    """Factory fixture: ``fixed_strategy(delay=0.5, ...)`` -> FixedStrategy."""
    return FixedStrategy

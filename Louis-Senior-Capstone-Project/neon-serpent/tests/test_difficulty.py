import pytest

from neon_serpent.core.board import FoodKind
from neon_serpent.core.difficulty import (
    ClassicStrategy,
    DifficultyStrategy,
    EasyStrategy,
    HardStrategy,
    default_difficulties,
)


def test_strategy_interface_is_abstract():
    with pytest.raises(TypeError):
        DifficultyStrategy()


def test_default_family_contains_three_modes():
    strategies = default_difficulties()
    assert [strategy.key for strategy in strategies] == ["easy", "classic", "hard"]
    assert all(isinstance(strategy, DifficultyStrategy) for strategy in strategies)


def test_easy_uses_a_linear_speed_curve_with_a_floor():
    strategy = EasyStrategy()
    assert strategy.step_delay(0) == pytest.approx(0.18)
    assert strategy.step_delay(10) == pytest.approx(0.15)
    assert strategy.step_delay(100) == pytest.approx(0.12)
    assert strategy.obstacle_count() == 0
    assert strategy.points_for(FoodKind.APPLE) == 10
    assert strategy.points_for(FoodKind.GOLDEN) == 25


def test_classic_uses_an_exponential_speed_curve_with_a_floor():
    strategy = ClassicStrategy()
    assert strategy.step_delay(0) == pytest.approx(0.13)
    assert strategy.step_delay(10) == pytest.approx(0.13 * 0.965 ** 10)
    assert strategy.step_delay(100) == pytest.approx(0.06)
    assert strategy.obstacle_count() == 0
    assert strategy.points_for(FoodKind.APPLE) == 10
    assert strategy.points_for(FoodKind.GOLDEN) == 50


def test_hard_adds_obstacles_and_uses_higher_stakes():
    strategy = HardStrategy()
    assert strategy.step_delay(0) == pytest.approx(0.095)
    assert strategy.step_delay(10) == pytest.approx(0.095 * 0.94 ** 10)
    assert strategy.step_delay(100) == pytest.approx(0.05)
    assert strategy.obstacle_count() == 8
    assert strategy.points_for(FoodKind.APPLE) == 15
    assert strategy.points_for(FoodKind.GOLDEN) == 75


def test_every_strategy_stays_positive_and_never_slows_down():
    for strategy in default_difficulties():
        delays = [strategy.step_delay(n) for n in range(80)]
        assert all(delay > 0 for delay in delays)
        assert all(later <= earlier for earlier, later in zip(delays, delays[1:]))

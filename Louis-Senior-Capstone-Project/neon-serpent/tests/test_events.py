from neon_serpent.core.board import FoodKind
from neon_serpent.core.events import (
    AchievementTracker,
    AchievementUnlocked,
    EventBus,
    FoodEaten,
    GameOverEvent,
)


def test_event_bus_delivers_only_matching_events_in_subscription_order():
    bus = EventBus()
    seen = []
    bus.subscribe(FoodEaten, lambda event: seen.append("first"))
    bus.subscribe(FoodEaten, lambda event: seen.append("second"))
    bus.subscribe(GameOverEvent, lambda event: seen.append("over"))

    bus.publish(FoodEaten(FoodKind.APPLE, 10, 10, 5, 1))
    bus.publish(GameOverEvent("classic", 10, 1, 5, "wall"))

    assert seen == ["first", "second", "over"]


def test_achievement_tracker_unlocks_each_achievement_once():
    bus = EventBus()
    tracker = AchievementTracker(bus)
    unlocked = []
    bus.subscribe(AchievementUnlocked, unlocked.append)

    bus.publish(FoodEaten(FoodKind.APPLE, 10, 10, 5, 1))
    assert [event.key for event in unlocked] == ["first_bite"]

    bus.publish(FoodEaten(FoodKind.APPLE, 10, 20, 6, 2))
    assert len(unlocked) == 1

    bus.publish(FoodEaten(FoodKind.GOLDEN, 50, 100, 10, 5))
    assert {event.key for event in unlocked} == {
        "first_bite",
        "snack_attack",
        "long_serpent",
        "century_club",
    }
    assert tracker.unlocked == frozenset(event.key for event in unlocked)


def test_reset_allows_achievements_to_be_earned_again():
    bus = EventBus()
    tracker = AchievementTracker(bus)
    unlocked = []
    bus.subscribe(AchievementUnlocked, unlocked.append)
    event = FoodEaten(FoodKind.APPLE, 10, 10, 5, 1)

    bus.publish(event)
    assert len(unlocked) == 1
    tracker.reset()
    assert tracker.unlocked == frozenset()
    bus.publish(event)
    assert len(unlocked) == 2
    assert unlocked[-1].name == "FIRST BITE"

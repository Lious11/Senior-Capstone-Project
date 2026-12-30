"""Observer pattern: domain events, an event bus and achievement tracking."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .board import FoodKind


@dataclass(frozen=True, slots=True)
class FoodEaten:
    kind: FoodKind
    points: int
    score: int
    length: int
    foods_eaten: int


@dataclass(frozen=True, slots=True)
class GameOverEvent:
    difficulty_key: str
    score: int
    foods_eaten: int
    length: int
    cause: str
    won: bool = False


@dataclass(frozen=True, slots=True)
class AchievementUnlocked:
    key: str
    name: str
    description: str


class EventBus:
    """Synchronous publish/subscribe bus.

    Handlers are looked up by the event class. Iterating over a snapshot lets
    a handler publish another event or subscribe during delivery safely.
    """

    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable[[Any], None]]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Callable[[Any], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: Any) -> None:
        for handler in tuple(self._handlers.get(type(event), ())):
            handler(event)


class AchievementTracker:
    """Observer that turns :class:`FoodEaten` events into achievement events."""

    _RULES = (
        ("first_bite", "FIRST BITE", "Eat your first data cell.", lambda event: event.foods_eaten >= 1),
        ("snack_attack", "SNACK ATTACK", "Eat five data cells in a single run.", lambda event: event.foods_eaten >= 5),
        ("long_serpent", "LONG SERPENT", "Grow to ten segments.", lambda event: event.length >= 10),
        ("century_club", "CENTURY CLUB", "Reach a score of 100 in one run.", lambda event: event.score >= 100),
    )

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._unlocked: set[str] = set()
        bus.subscribe(FoodEaten, self._on_food_eaten)

    @property
    def unlocked(self) -> frozenset[str]:
        return frozenset(self._unlocked)

    def reset(self) -> None:
        """Clear achievements when a new run starts."""
        self._unlocked.clear()

    def _on_food_eaten(self, event: FoodEaten) -> None:
        for key, name, description, rule in self._RULES:
            if key not in self._unlocked and rule(event):
                self._unlocked.add(key)
                self._bus.publish(AchievementUnlocked(key, name, description))

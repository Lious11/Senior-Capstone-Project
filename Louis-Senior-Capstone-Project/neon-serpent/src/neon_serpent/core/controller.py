"""Application controller: the Context for the State pattern."""
from __future__ import annotations

import random
from collections.abc import Iterable

from .difficulty import DifficultyStrategy, default_difficulties
from .events import AchievementTracker, EventBus, GameOverEvent
from .game_session import GameSession
from .high_scores import HighScoreRepository
from .states import (
    Action,
    GameOverState,
    GameState,
    MenuState,
    PlayingState,
)


class GameController:
    """Owns the current state, selected strategy and the active session.

    It contains no pygame code, so the complete menu -> playing -> paused ->
    game-over lifecycle can be tested with plain Python.
    """

    def __init__(
        self,
        high_scores: HighScoreRepository | None = None,
        *,
        rng: random.Random | None = None,
        bus: EventBus | None = None,
        difficulties: Iterable[DifficultyStrategy] | None = None,
    ) -> None:
        self.high_scores = high_scores if high_scores is not None else HighScoreRepository()
        self.rng = rng if rng is not None else random.Random()
        self.bus = bus if bus is not None else EventBus()
        self.achievements = AchievementTracker(self.bus)
        self.bus.subscribe(GameOverEvent, self._record_high_score)

        self.difficulties = tuple(difficulties) if difficulties is not None else default_difficulties()
        if not self.difficulties:
            raise ValueError("At least one difficulty strategy is required")
        self._selected_index = next(
            (i for i, strategy in enumerate(self.difficulties) if strategy.key == "classic"),
            0,
        )
        self.session: GameSession | None = None
        self.state: GameState = MenuState()
        self.running = True
        self.last_run_new_record = False

    @property
    def selected_difficulty(self) -> DifficultyStrategy:
        return self.difficulties[self._selected_index]

    def best_for(self, strategy: DifficultyStrategy) -> int:
        return self.high_scores.best(strategy.key)

    def select_difficulty(self, step: int) -> None:
        self._selected_index = (self._selected_index + step) % len(self.difficulties)

    def set_state(self, state: GameState) -> None:
        self.state = state

    def handle_action(self, action: Action) -> None:
        self.state.handle_action(self, action)

    def update(self, dt: float) -> None:
        if dt > 0:
            self.state.update(self, dt)

    def start_game(self, strategy: DifficultyStrategy | None = None) -> None:
        chosen = strategy if strategy is not None else self.selected_difficulty
        if chosen in self.difficulties:
            self._selected_index = self.difficulties.index(chosen)
        self.last_run_new_record = False
        self.achievements.reset()
        self.session = GameSession.new_game(chosen, rng=self.rng, bus=self.bus)
        self.set_state(PlayingState())

    def restart(self) -> None:
        strategy = self.session.difficulty if self.session is not None else self.selected_difficulty
        self.start_game(strategy)

    def go_to_menu(self) -> None:
        self.session = None
        self.last_run_new_record = False
        self.set_state(MenuState())

    def _record_high_score(self, event: GameOverEvent) -> None:
        self.last_run_new_record = self.high_scores.record(event.difficulty_key, event.score)

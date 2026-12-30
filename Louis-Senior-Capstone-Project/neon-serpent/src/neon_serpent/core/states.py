"""State pattern: menu, playing, paused and game-over behaviours."""
from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING

from .geometry import Direction

if TYPE_CHECKING:
    from .controller import GameController


class Action(Enum):
    """Input actions after keyboard keys have been translated."""

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    CONFIRM = "confirm"
    PAUSE = "pause"
    RESTART = "restart"
    MENU = "menu"
    QUIT = "quit"


_DIRECTION_BY_ACTION = {
    Action.UP: Direction.UP,
    Action.DOWN: Direction.DOWN,
    Action.LEFT: Direction.LEFT,
    Action.RIGHT: Direction.RIGHT,
}


class GameState(ABC):
    """Abstract State. Concrete states decide what an action means."""

    key: str = "state"

    @abstractmethod
    def handle_action(self, game: "GameController", action: Action) -> None:
        raise NotImplementedError

    def update(self, game: "GameController", dt: float) -> None:
        """Advance time while this state is active (default: frozen)."""


class MenuState(GameState):
    key = "menu"

    def handle_action(self, game: "GameController", action: Action) -> None:
        if action is Action.UP:
            game.select_difficulty(-1)
        elif action is Action.DOWN:
            game.select_difficulty(1)
        elif action is Action.CONFIRM:
            game.start_game()
        elif action in (Action.QUIT, Action.PAUSE):
            game.running = False


class PlayingState(GameState):
    key = "playing"

    def handle_action(self, game: "GameController", action: Action) -> None:
        if action in _DIRECTION_BY_ACTION:
            if game.session is not None:
                game.session.request_direction(_DIRECTION_BY_ACTION[action])
        elif action is Action.PAUSE:
            game.set_state(PausedState())
        elif action is Action.RESTART:
            game.restart()
        elif action is Action.MENU:
            game.go_to_menu()

    def update(self, game: "GameController", dt: float) -> None:
        session = game.session
        if session is None:
            return
        session.update(dt)
        if session.game_over:
            game.set_state(GameOverState())


class PausedState(GameState):
    key = "paused"

    def handle_action(self, game: "GameController", action: Action) -> None:
        if action in (Action.PAUSE, Action.CONFIRM):
            game.set_state(PlayingState())
        elif action is Action.RESTART:
            game.restart()
        elif action is Action.MENU:
            game.go_to_menu()
        elif action is Action.QUIT:
            game.running = False


class GameOverState(GameState):
    key = "gameover"

    def handle_action(self, game: "GameController", action: Action) -> None:
        if action in (Action.CONFIRM, Action.RESTART):
            game.restart()
        elif action in (Action.MENU, Action.PAUSE):
            game.go_to_menu()
        elif action is Action.QUIT:
            game.running = False

"""One playable Snake run: model, timing, collision rules and events."""
from __future__ import annotations

import random

from .board import Board, Food, FoodKind
from .difficulty import DifficultyStrategy
from .events import EventBus, FoodEaten, GameOverEvent
from .geometry import Direction, Point
from .snake import Snake

DEFAULT_WIDTH = 26
DEFAULT_HEIGHT = 18
START_LENGTH = 4


class GameSession:
    """The rules engine for a single run.

    The session owns the snake, food, score and tick accumulator.  Timed
    behaviour is injected: a ``DifficultyStrategy`` decides delay, scoring,
    obstacles and bonus-food probability, while an ``EventBus`` receives
    domain events for observers.
    """

    def __init__(
        self,
        board: Board,
        difficulty: DifficultyStrategy,
        rng: random.Random,
        bus: EventBus,
        snake: Snake | None = None,
    ) -> None:
        self.board = board
        self.difficulty = difficulty
        self._rng = rng
        self._bus = bus
        self.snake = snake if snake is not None else self._default_snake(board)
        if any(not board.contains(point) or point in board.obstacles for point in self.snake.body):
            raise ValueError("Snake must start on free board cells")
        self.score = 0
        self.foods_eaten = 0
        self.elapsed = 0.0
        self.game_over = False
        self.won = False
        self.game_over_cause: str | None = None
        self.food: Food | None = None
        self._spawn_food()

    @staticmethod
    def _default_snake(board: Board) -> Snake:
        if board.width < START_LENGTH + 2:
            raise ValueError("Board is too narrow for the default snake")
        head = Point(board.width // 2, board.height // 2)
        return Snake([head + Point(-i, 0) for i in range(START_LENGTH)], Direction.RIGHT)

    @classmethod
    def new_game(
        cls,
        difficulty: DifficultyStrategy,
        *,
        rng: random.Random | None = None,
        bus: EventBus | None = None,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
    ) -> "GameSession":
        """Build a fresh board, snake, obstacles and first food."""
        rng = rng if rng is not None else random.Random()
        bus = bus if bus is not None else EventBus()
        if width < START_LENGTH + 4 or height < 6:
            raise ValueError("Board is too small for a new game")

        center_x = width // 2
        center_y = height // 2
        snake = Snake(
            [Point(center_x - i, center_y) for i in range(START_LENGTH)],
            Direction.RIGHT,
        )

        # Keep the spawn lane and an area around the snake free of obstacles.
        reserved = set(snake.body)
        for x in range(center_x - START_LENGTH, center_x + 6):
            for y in range(center_y - 2, center_y + 3):
                reserved.add(Point(x, y))
        candidates = [
            Point(x, y)
            for y in range(1, height - 1)
            for x in range(1, width - 1)
            if Point(x, y) not in reserved
        ]
        obstacle_count = min(max(0, difficulty.obstacle_count()), len(candidates))
        obstacles = frozenset(rng.sample(candidates, obstacle_count))
        board = Board(width, height, obstacles)
        return cls(board, difficulty, rng, bus, snake)

    @property
    def step_delay(self) -> float:
        return self.difficulty.step_delay(self.foods_eaten)

    @property
    def level(self) -> int:
        return 1 + self.foods_eaten // 5

    def request_direction(self, direction: Direction) -> bool:
        return False if self.game_over else self.snake.request_direction(direction)

    def _spawn_food(self) -> None:
        free = self.board.free_cells(self.snake)
        if not free:
            self._finish("board_full", won=True)
            return
        chance = self.difficulty.bonus_chance()
        kind = FoodKind.GOLDEN if self._rng.random() < chance else FoodKind.APPLE
        self.food = Food(self._rng.choice(free), kind)

    def _finish(self, cause: str, *, won: bool = False) -> None:
        if self.game_over:
            return
        self.game_over = True
        self.won = won
        self.game_over_cause = cause
        self._bus.publish(GameOverEvent(
            difficulty_key=self.difficulty.key,
            score=self.score,
            foods_eaten=self.foods_eaten,
            length=self.snake.length,
            cause=cause,
            won=won,
        ))

    def _tick(self) -> None:
        next_head = self.snake.next_head()
        will_grow = self.food is not None and next_head == self.food.position

        if not self.board.contains(next_head):
            self._finish("wall")
            return
        if next_head in self.board.obstacles:
            self._finish("obstacle")
            return
        if self.snake.occupies(next_head, ignore_tail=not will_grow):
            self._finish("self")
            return

        self.snake.advance(grow=will_grow)
        if not will_grow:
            return

        eaten = self.food
        assert eaten is not None
        points = self.difficulty.points_for(eaten.kind)
        self.score += points
        self.foods_eaten += 1
        self.food = None
        self._bus.publish(FoodEaten(
            kind=eaten.kind,
            points=points,
            score=self.score,
            length=self.snake.length,
            foods_eaten=self.foods_eaten,
        ))
        self._spawn_food()

    def update(self, dt: float) -> int:
        """Advance by ``dt`` seconds; return how many logic ticks ran."""
        if self.game_over or dt <= 0:
            return 0
        self.elapsed += dt
        ticks = 0
        while not self.game_over and self.elapsed + 1e-9 >= self.step_delay:
            delay = self.step_delay
            self.elapsed -= delay
            self._tick()
            ticks += 1
        return ticks

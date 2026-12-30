# Neon Serpent — design patterns and SOLID

Neon Serpent is structured around three explicit GoF behavioral patterns:
**State**, **Strategy** and **Observer**. Each one removes a real axis of
change from the game: state-specific input rules, difficulty-specific
algorithms and event-specific reactions.

All paths below are relative to `neon-serpent/`.

## 1. State — turn the game phases into objects

### Role mapping

| State-pattern role | Class | Responsibility |
| --- | --- | --- |
| Context | `core.controller.GameController` | Holds the current `state`, delegates `handle_action()` and `update()` to it |
| Abstract State | `core.states.GameState` | Declares `handle_action(game, action)` and an optional `update(game, dt)` hook |
| Concrete State | `MenuState` | Up/Down selects a difficulty, Enter starts, Q/Esc quits |
| Concrete State | `PlayingState` | Sends direction actions to the session; P/Esc pauses; R restarts; M returns to menu |
| Concrete State | `PausedState` | Swallows time. P/Esc/Enter resume, R restarts, M returns to menu, Q quits |
| Concrete State | `GameOverState` | Enter/R play again, M/Esc return to menu, Q quits |

The controller contains no `if state == "playing"` chains. Adding a new phase
is a new `GameState` subclass plus the transition that enters it.

### State diagram

```mermaid
stateDiagram-v2
    [*] --> MenuState

    MenuState --> PlayingState : ENTER / start_game()
    PlayingState --> PausedState : P / ESC
    PausedState --> PlayingState : P / ESC / ENTER
    PlayingState --> GameOverState : wall / self / obstacle / board full
    GameOverState --> PlayingState : ENTER or R / restart()
    PlayingState --> MenuState : M
    PausedState --> MenuState : M
    GameOverState --> MenuState : M or ESC
    MenuState --> [*] : Q or ESC
    PausedState --> [*] : Q
    GameOverState --> [*] : Q
```

### Class view

```mermaid
classDiagram
    class GameController {
        -GameState state
        -tuple difficulties
        -int _selected_index
        +GameSession session
        +EventBus bus
        +HighScoreRepository high_scores
        +handle_action(action)
        +update(dt)
        +set_state(state)
        +start_game(strategy)
        +restart()
        +go_to_menu()
    }
    class GameState {
        <<abstract>>
        +str key
        +handle_action(game, action)
        +update(game, dt)
    }
    class MenuState
    class PlayingState
    class PausedState
    class GameOverState

    GameController o-- GameState
    GameState <|-- MenuState
    GameState <|-- PlayingState
    GameState <|-- PausedState
    GameState <|-- GameOverState
    GameController --> GameSession
    GameController --> EventBus
    GameController --> HighScoreRepository
```

**Evidence:** `tests/test_controller_states.py` drives a real `GameController`
through menu → playing → paused → game over → restart. It checks that
`PausedState` freezes the session (`session.elapsed == 0`, head unchanged)
even when `update(5.0)` is called, and that `GameOverState` restarts with the
same strategy object.

## 2. Strategy — three interchangeable difficulty algorithms

### Role mapping

| Strategy-pattern role | Class | Responsibility |
| --- | --- | --- |
| Strategy (abstract) | `core.difficulty.DifficultyStrategy` | Declares `step_delay(foods_eaten)`, `points_for(kind)`, `obstacle_count()` and `bonus_chance()` |
| Concrete Strategy | `EasyStrategy` | Linear speed-up, no obstacles, generous golden-food chance |
| Concrete Strategy | `ClassicStrategy` | Familiar exponential speed-up, no obstacles |
| Concrete Strategy | `HardStrategy` | Faster exponential speed-up, 8 obstacles, higher points, rare golden food |
| Context | `core.game_session.GameSession` | Calls the injected strategy for tick delay, scoring, obstacle count and spawn chance |
| Client / chooser | `GameController` + menu | Stores a strategy family; Up/Down chooses one, Enter injects it into a new session |

### Class view

```mermaid
classDiagram
    class DifficultyStrategy {
        <<abstract>>
        +str key
        +str name
        +str tagline
        +step_delay(foods_eaten) float
        +points_for(kind) int
        +obstacle_count() int
        +bonus_chance() float
    }
    class EasyStrategy
    class ClassicStrategy
    class HardStrategy
    class GameSession {
        +Snake snake
        +Board board
        +Food food
        +DifficultyStrategy difficulty
        +int score
        +int foods_eaten
        +float elapsed
        +step_delay float
        +level int
        +request_direction(direction)
        +update(dt) int
    }
    class EventBus
    class Snake
    class Board

    DifficultyStrategy <|-- EasyStrategy
    DifficultyStrategy <|-- ClassicStrategy
    DifficultyStrategy <|-- HardStrategy
    GameSession o-- DifficultyStrategy
    GameSession o-- EventBus
    GameSession *-- Snake
    GameSession o-- Board
```

### What varies between strategies

| Mode | `step_delay(n)` | Apple | Golden | Obstacles | Golden chance |
| --- | --- | --- | --- | --- | --- |
| Easy | `max(0.120, 0.180 - 0.003n)` | 10 | 25 | 0 | 25% |
| Classic | `max(0.060, 0.130 × 0.965^n)` | 10 | 50 | 0 | 18% |
| Hard | `max(0.050, 0.095 × 0.94^n)` | 15 | 75 | 8 | 12% |

The menu reads the same polymorphic objects it later injects: display names,
taglines, obstacle counts and current best scores (keyed by `strategy.key`).
There is no separate enum switch for mode rules.

**Evidence:** `tests/test_difficulty.py` verifies the formulas, floors and
mode-specific values. `tests/test_game_session.py` and
`tests/test_controller_states.py` replace the production family with a
deterministic `FixedStrategy` subclass from `tests/conftest.py`, proving that
`GameSession` and `GameController` accept any `DifficultyStrategy` subtype
(Liskov substitution) and are not coupled to the concrete classes.

## 3. Observer — publish facts, let observers react

### Participants

| Observer-pattern role | Type | Reaction |
| --- | --- | --- |
| Subject / event source | `GameSession` | Publishes `FoodEaten` after eating and `GameOverEvent` when a run ends |
| Event bus (mediator) | `core.events.EventBus` | Maps event class → subscriber list; delivers synchronously |
| Concrete Observer | `AchievementTracker` | Listens to `FoodEaten`; publishes `AchievementUnlocked` for each newly earned achievement |
| Concrete Observer | `GameController._record_high_score` | Listens to `GameOverEvent`; writes a new best score through `HighScoreRepository` |
| Concrete Observer | `GameApp._on_achievement` | Listens to `AchievementUnlocked`; queues a toast for the renderer |

The session does not import `HighScoreRepository`, achievements or renderer
code. Adding a reaction means subscribing to the bus; the `GameSession` class
does not change.

### Sequence

```mermaid
sequenceDiagram
    participant Session as GameSession
    participant Bus as EventBus
    participant Tracker as AchievementTracker
    participant Controller as GameController
    participant App as GameApp
    participant Scores as HighScoreRepository

    Session->>Bus: publish(FoodEaten)
    Bus->>Tracker: _on_food_eaten(event)
    Tracker->>Bus: publish(AchievementUnlocked)
    Bus->>App: _on_achievement(event)
    App->>App: append toast

    Session->>Bus: publish(GameOverEvent)
    Bus->>Controller: _record_high_score(event)
    Controller->>Scores: record(difficulty_key, score)
```

Events are frozen dataclasses: `FoodEaten(kind, points, score, length,
foods_eaten)`, `GameOverEvent(difficulty_key, score, foods_eaten, length,
cause, won)` and `AchievementUnlocked(key, name, description)`.

**Evidence:** `tests/test_events.py` checks that the bus dispatches only the
subscribed event type, preserves subscription order and unlocks every
achievement once; it also checks that resetting allows re-earning.
`tests/test_controller_states.py` verifies that a real `FoodEaten` from the
session reaches the controller's bus and an achievement subscriber.

## 4. SOLID evidence

| Principle | How Neon Serpent applies it | Where to look |
| --- | --- | --- |
| **S**ingle responsibility | Snake moves and grows; Board stores geometry and obstacles; GameSession owns one run's rules; a DifficultyStrategy owns a mode's maths; HighScoreRepository persists data; State classes own input meaning; GameRenderer only draws. | `src/neon_serpent/core/*.py`, `ui/renderer.py` |
| **O**pen/closed | Add a mode by subclassing `DifficultyStrategy` and appending it to `default_difficulties()`; add a reaction with `bus.subscribe(...)`; add a phase with a `GameState` subclass. None requires editing `GameSession`, the event bus or the renderer's drawing logic. | `difficulty.py`, `events.py`, `states.py`, `tests/test_difficulty.py` |
| **L**iskov substitution | `GameSession`/`GameController` accept any `DifficultyStrategy`; the deterministic `FixedStrategy` test double is used everywhere production strategies are used. All `GameState` subclasses are driven through the same `handle_action` / `update` interface. | `tests/conftest.py::FixedStrategy`, `tests/test_game_session.py`, `tests/test_controller_states.py` |
| **I**nterface segregation | `DifficultyStrategy` exposes only four small operations (two abstract, two optional defaults). Event subscribers receive only the event class they subscribe to, not a giant “game event” object with unused fields. | `core/difficulty.py`, `core/events.py` |
| **D**ependency inversion | `GameSession` depends on the `DifficultyStrategy` abstraction and `EventBus`, not on concrete modes or JSON storage. `GameController` receives a `HighScoreRepository`, random generator, bus and strategy tuple from outside, so tests inject deterministic collaborators. Pygame is confined to `app.py`/`ui/`, leaving the core independently testable. | `game_session.py`, `controller.py`, `tests/test_controller_states.py` |

## 5. Extending the game

### Add a new mode

```python
# in src/neon_serpent/core/difficulty.py
class InsaneStrategy(DifficultyStrategy):
    key = "insane"
    name = "INSANE"
    tagline = "Maximum speed, fourteen obstacles, no mercy."

    def step_delay(self, foods_eaten: int) -> float:
        return max(0.040, 0.080 * (0.92 ** foods_eaten))

    def points_for(self, kind: FoodKind) -> int:
        return 100 if kind is FoodKind.GOLDEN else 20

    def obstacle_count(self) -> int:
        return 14

    def bonus_chance(self) -> float:
        return 0.10
```

Append `InsaneStrategy()` to `default_difficulties()`. It automatically
appears as a menu card, gets its own `best` key (`"insane"`) in
`HighScoreRepository`, and is injected into `GameSession` when chosen. No
`GameSession`, `GameController`, state or renderer algorithm changes.

### React to an existing event

```python
bus.subscribe(FoodEaten, lambda event: print(event.score))
bus.subscribe(GameOverEvent, my_analytics_handler)
```

### Add an achievement

Add one tuple `(key, display_name, description, predicate)` to
`AchievementTracker._RULES` in `core/events.py`. The tracker publishes the new
`AchievementUnlocked` event; the app's toast observer displays it.

## 6. Test map

| Test file | What it protects |
| --- | --- |
| `tests/test_snake.py` | Turn queue, reversal rejection, growth, tail-vacating rule |
| `tests/test_difficulty.py` | Curves, floors, points and mode values; all strategies share one contract |
| `tests/test_events.py` | Observer bus dispatch and achievement state transitions |
| `tests/test_game_session.py` | Tick accumulation, food, growth, golden points, wall/obstacle/self collision, win condition |
| `tests/test_controller_states.py` | State transitions, pause freeze/resume, restart, game over, high-score observer, achievement routing |
| `tests/test_high_scores.py` | JSON persistence, independent keys, corrupt-file tolerance |
| `tests/test_renderer_smoke.py` | Every screen renders headlessly; drawing does not mutate state; real app handles QUIT |

The suite runs with `pytest -q` (43 tests) without opening a visible window.

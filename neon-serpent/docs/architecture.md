# Neon Serpent — architecture

Neon Serpent separates a pygame-free game core from a thin pygame application
shell. The core is deterministic when given a seed and a `DifficultyStrategy`;
the renderer is a read-only view.

For the design-pattern roles and SOLID evidence, see
[`design-patterns.md`](design-patterns.md).

## 1. Module dependencies

```mermaid
flowchart TB
    subgraph Presentation
        app[app.py<br/>pygame window + event loop<br/>key -> Action mapping]
        renderer[ui/renderer.py<br/>read-only drawing]
        theme[ui/theme.py<br/>palette]
    end
    subgraph Application
        controller[core/controller.py<br/>GameController: State Context]
        states[core/states.py<br/>Menu / Playing / Paused / GameOver]
    end
    subgraph Domain
        session[core/game_session.py<br/>one run: timer, rules, score]
        snake[core/snake.py]
        board[core/board.py]
        difficulty[core/difficulty.py<br/>DifficultyStrategy family]
        events[core/events.py<br/>EventBus + events + achievements]
        scores[core/high_scores.py<br/>JSON persistence]
        geometry[core/geometry.py]
    end

    app --> controller
    app --> renderer
    renderer --> controller
    renderer --> theme
    controller --> states
    controller --> session
    controller --> difficulty
    controller --> events
    controller --> scores
    session --> snake
    session --> board
    session --> events
    session --> difficulty
    snake --> geometry
    board --> geometry
```

No file in `core/` imports pygame. The only pygame-aware modules are
`app.py` and `ui/`.

## 2. Runtime flow

### A frame

```mermaid
sequenceDiagram
    participant App as GameApp (pygame)
    participant C as GameController
    participant S as Current GameState
    participant G as GameSession
    participant Bus as EventBus
    participant V as GameRenderer

    App->>C: handle_action(Action.UP)
    C->>S: handle_action(C, UP)
    S->>G: request_direction(Direction.UP)
    Note over App,G: clock.tick(60) gives dt to update(dt)
    App->>C: update(dt)
    C->>S: update(C, dt)
    S->>G: update(dt)
    alt elapsed >= strategy.step_delay
        G->>G: _tick: move snake / collide / eat
        G->>Bus: publish(FoodEaten or GameOverEvent)
        Bus->>C: record high score (observer)
    end
    S-->>C: set_state(GameOverState) when session.game_over
    App->>V: draw(screen, controller, time, toasts)
    V-->>App: pixels only; no state mutation
```

Pygame key codes are mapped to semantic `Action` values in
`app.py::KEY_TO_ACTION`; states never inspect raw keyboard keys.

### A logic tick

`GameSession.update(dt)` adds `dt` to `elapsed` and runs `_tick()` while
`elapsed >= difficulty.step_delay(foods_eaten)`. The tick:

1. Computes `next_head = snake.next_head()` using the next queued turn.
2. Decides `will_grow` by comparing it with the current food position.
3. Ends the run with `wall`, `obstacle` or `self` before moving if blocked.
4. Calls `snake.advance(grow=will_grow)` and, when food was eaten, scores it
   with `difficulty.points_for(kind)`, publishes `FoodEaten` and spawns a new
   food.

The tail cell is ignored for self-collision on a non-growing move because
the tail leaves that cell at the same tick. If no free cell remains for the
next food after growth, the run ends as a `board_full` win.

## 3. Game states

`GameController.state` is one of four `GameState` objects:

| State | Meaning | Time flow |
| --- | --- | --- |
| `MenuState` | Choose mode, start, quit | No gameplay time |
| `PlayingState` | Steering and the main loop | Calls `session.update(dt)` and moves to game over when done |
| `PausedState` | Frozen mid-run | `update` is a no-op, so elapsed time stays unchanged |
| `GameOverState` | Result, new best, replay or menu | No gameplay time |

The controller owns the state; states call back on the controller for
transitions (`start_game`, `restart`, `go_to_menu`, `set_state`). See
[`design-patterns.md`](design-patterns.md#1-state--turn-the-game-phases-into-objects).

## 4. Data model

### Value objects

| Type | Fields | Notes |
| --- | --- | --- |
| `Point(x, y)` | immutable grid coordinate | supports `+` with another `Point` |
| `Direction` | `UP`, `RIGHT`, `DOWN`, `LEFT` | `.delta` → `Point`; `.opposite()` |
| `Food(position, kind)` | `kind` is `FoodKind.APPLE` or `GOLDEN` | frozen dataclass |
| `FoodKind` | `APPLE`, `GOLDEN` | point value comes from the strategy |

### Core objects

```mermaid
classDiagram
    class GameSession {
        +Board board
        +DifficultyStrategy difficulty
        +Snake snake
        +Food food
        +int score
        +int foods_eaten
        +float elapsed
        +bool game_over
        +bool won
        +str game_over_cause
        +step_delay float
        +level int
        +request_direction(direction) bool
        +update(dt) int
    }
    class Snake {
        +tuple body
        +Point head
        +Direction direction
        +Direction next_direction
        +int length
        +request_direction(direction) bool
        +next_head() Point
        +advance(grow) Point
        +occupies(point, ignore_tail) bool
    }
    class Board {
        +int width
        +int height
        +frozenset obstacles
        +contains(point) bool
        +is_blocked(point) bool
        +free_cells(snake) list
    }
    class HighScoreRepository {
        +Path path
        +best(difficulty_key) int
        +record(difficulty_key, score) bool
        +scores dict
    }
    class EventBus {
        +subscribe(event_type, handler)
        +publish(event)
    }
    class GameController {
        +GameState state
        +GameSession session
        +EventBus bus
        +HighScoreRepository high_scores
        +tuple difficulties
        +DifficultyStrategy selected_difficulty
        +handle_action(action)
        +update(dt)
        +start_game(strategy)
        +restart()
        +go_to_menu()
    }

    GameSession *-- Snake
    GameSession o-- Board
    GameSession o-- EventBus
    GameController --> GameSession
    GameController --> EventBus
    GameController --> HighScoreRepository
```

`Snake.body` is head-first and the last element is the tail. The snake keeps
a queue of up to two requested turns; a turn equal to, or the opposite of,
the last effective direction is rejected. `advance(grow=True)` keeps the
tail, `advance(grow=False)` removes it.

## 5. Persistence

`HighScoreRepository` stores `{difficulty_key: best_score}` as JSON at
`~/.neon_serpent/scores.json` by default. `GameApp` accepts
`--scores PATH` to use another file. Writes go to a temporary sibling then
`Path.replace`, and a missing, unreadable or corrupt file is treated as an
empty score table rather than crashing the game.

## 6. Module responsibilities

| Module | Responsibility |
| --- | --- |
| `core/geometry.py` | immutable `Point`/`Direction` |
| `core/snake.py` | body, growth, queued turns, occupied cells |
| `core/board.py` | bounds, obstacles, free cells, `Food`/`FoodKind` |
| `core/difficulty.py` | Strategy family and menu order |
| `core/events.py` | event dataclasses, `EventBus`, `AchievementTracker` |
| `core/game_session.py` | one run: timer, move/collision, score, event publication |
| `core/high_scores.py` | JSON best-score persistence |
| `core/states.py` | State objects and `Action` enum |
| `core/controller.py` | state context, menu selection, wiring, high-score observer |
| `ui/theme.py` | palette |
| `ui/renderer.py` | pure drawing of menu, board, HUD, overlays and toasts |
| `app.py` | pygame window, event loop, key-to-action map, toast observer |
| `scripts/smoke_game.py` | headless lifecycle smoke check |
| `scripts/capture_screenshots.py` | deterministic screenshot generation |

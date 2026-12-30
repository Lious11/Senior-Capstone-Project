# Neon Serpent

**Fengyu Liu (Louis)** · Student ID 202384014080 · Senior Capstone Project

Neon Serpent is a modern, single-player take on the classic Snake game. It
runs on Windows, macOS and Linux with Python and pygame, keeps a separate
best score for every mode, and is built around three explicit GoF design
patterns: **State**, **Strategy** and **Observer**.

The game is intentionally small enough to demonstrate clean object-oriented
design, but complete enough to play: animated menu, three difficulty modes,
normal and golden food, obstacles, pause, restart, game-over screen,
achievements, persistent high scores and an automated test suite.

## Screenshots

| Menu | Gameplay |
| --- | --- |
| ![Mode selection menu](docs/screenshots/menu.png) | ![Classic game in progress](docs/screenshots/gameplay.png) |
| **Paused** | **Game over** |
| ![Paused overlay](docs/screenshots/paused.png) | ![Game-over overlay](docs/screenshots/gameover.png) |

The screenshots are generated from the real renderer by
`scripts/capture_screenshots.py`; they are not mock-ups.

## Quick start

Requirements: Python **3.10 or newer** (pip is included).

```bash
cd neon-serpent

# Optional but recommended: an isolated environment
python -m venv .venv
# Windows (cmd/PowerShell): .venv\Scripts\python
# macOS/Linux:              .venv/bin/python

# Use the interpreter you just created (examples below use "python"):
python -m pip install -e ".[dev]"

# Start the game
neon-serpent
# or
python -m neon_serpent
```

On Windows PowerShell the commands look like this without activating the
virtual environment:

```powershell
cd neon-serpent
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m neon_serpent
```

Runtime dependency: `pygame>=2.5`. The test/development extra installs
`pytest>=8.0`. The game opens one local window and makes no network
connections.

## Controls

| Key | Action |
| --- | --- |
| Arrow keys or `W` `A` `S` `D` | Steer the snake (reverse movement is ignored) |
| `Enter` / `Space` | Confirm: start a run from the menu or play again after game over |
| `P` or `Esc` | Pause while playing; resume while paused |
| `R` | Restart the current run immediately |
| `M` | Return to the mode-selection menu |
| `Q` | Quit from the menu, pause screen or game-over screen |

You can also close the window at any time. From the menu, `Esc`/`P` also quit.

## How to play

* The snake moves one grid cell per tick and automatically speeds up after
  food is eaten, depending on the selected mode.
* A **pink data cell** is normal food. A **golden star** is bonus food; its
  chance and points depend on the mode.
* Eating food grows the snake by one segment and adds the mode's points to the
  score. Hitting a wall, an obstacle, or your own body ends the run.
* The current tail cell may be entered on a non-growing move because the tail
  leaves that cell at the same moment.
* If the snake fills the whole board, the run ends in a **BOARD CLEARED**
  victory.
* Best scores are stored separately for `easy`, `classic` and `hard` in
  `~/.neon_serpent/scores.json` (override with `neon-serpent --scores PATH`).
* Achievements unlock toasts during a run: **FIRST BITE**, **SNACK ATTACK**,
  **LONG SERPENT** and **CENTURY CLUB**.

### Difficulty strategies

| Mode | Delay at start | Delay after `n` foods | Apple | Golden | Obstacles | Golden chance |
| --- | --- | --- | --- | --- | --- | --- |
| Easy | 0.180 s | `max(0.120, 0.180 - 0.003n)` | 10 | 25 | 0 | 25% |
| Classic | 0.130 s | `max(0.060, 0.130 × 0.965^n)` | 10 | 50 | 0 | 18% |
| Hard | 0.095 s | `max(0.050, 0.095 × 0.94^n)` | 15 | 75 | 8 | 12% |

Each row is a real class implementing the same `DifficultyStrategy` interface
(see [`docs/design-patterns.md`](docs/design-patterns.md)).

## Design patterns in 30 seconds

| Pattern | Role in Neon Serpent | Key types |
| --- | --- | --- |
| **State** (behavioral) | Menu, Playing, Paused and GameOver each own the actions and timing rules of their state. The controller delegates to the current state instead of using large conditionals. | `GameState`, `MenuState`, `PlayingState`, `PausedState`, `GameOverState`, `GameController` |
| **Strategy** (behavioral) | One interchangeable rule object per mode controls tick speed, scoring, obstacle count and golden-food probability. | `DifficultyStrategy`, `EasyStrategy`, `ClassicStrategy`, `HardStrategy`, `GameSession` |
| **Observer** (behavioral) | Domain events decouple game rules from achievements, high-score recording and UI notifications. | `EventBus`, `FoodEaten`, `GameOverEvent`, `AchievementUnlocked`, `AchievementTracker` |

[`docs/design-patterns.md`](docs/design-patterns.md) has the role tables,
Mermaid class/sequence diagrams, a SOLID mapping, extension instructions and
the tests that back every claim. [`docs/architecture.md`](docs/architecture.md)
explains the module boundaries, game loop and data model.

## Architecture at a glance

```
pygame events ──► GameApp ──► GameController (State context)
                                   │
                                   ├── GameState: Menu / Playing / Paused / GameOver
                                   ├── GameSession ──► DifficultyStrategy
                                   │        │
                                   │        └──────► EventBus ──► AchievementTracker
                                   │                              GameController (high scores)
                                   │                              GameApp (toasts)
                                   └── HighScoreRepository (JSON)

GameRenderer reads the controller/session and draws; it never changes game
state. The complete core is pygame-free and tested with deterministic values.
```

## Project structure

```
neon-serpent/
├── README.md
├── pyproject.toml
├── .gitignore
├── docs/
│   ├── architecture.md
│   ├── design-patterns.md
│   └── screenshots/             menu, gameplay, paused, gameover PNGs
├── scripts/
│   ├── capture_screenshots.py   regenerate docs screenshots headlessly
│   └── smoke_game.py            menu -> game over -> restart smoke check
├── src/neon_serpent/
│   ├── app.py                   pygame window, event loop, key mapping
│   ├── ui/
│   │   ├── renderer.py          read-only drawing of every state
│   │   └── theme.py             colour palette
│   └── core/                    pure game logic; no pygame imports
│       ├── controller.py        State Context + dependency wiring
│       ├── states.py            State pattern
│       ├── difficulty.py        Strategy pattern
│       ├── events.py            Observer pattern (EventBus, achievements)
│       ├── game_session.py      rules, timing, collisions, scoring
│       ├── snake.py             body, queued turns, growth
│       ├── board.py             board, obstacles, food
│       ├── geometry.py          Point and Direction
│       └── high_scores.py       JSON high-score persistence
└── tests/                       43 pytest tests (core + headless rendering)
```

## Development and verification

```bash
cd neon-serpent
python -m pip install -e ".[dev]"
pytest -q                           # 43 tests: rules, states, events, persistence, rendering
python scripts/smoke_game.py        # headless menu -> game over -> restart
python scripts/capture_screenshots.py
```

The test suite is intentionally independent of the window: the core tests
inject a deterministic `FixedStrategy`, seeded `random.Random` and a temporary
JSON high-score file. Rendering smoke tests use SDL's `dummy` video driver, so
they also run on a computer without a display. CI runs the same checks on
Python 3.10, 3.11 and 3.12.

## Why these design choices

* **The core is not coupled to pygame.** `core/` contains plain Python and can
  be reasoned about and tested without a window; the renderer is a read-only
  view.
* **Difficulty is a family of algorithms.** Choosing a strategy once per run
  avoids `if mode == "hard"` branches in the session, menu and scoring code.
* **States own their behaviour.** Pause really freezes time because
  `PausedState.update` does nothing, rather than each caller remembering to
  check a boolean.
* **Events invert the dependency.** `GameSession` does not know about JSON
  high scores, achievement names or UI toasts. It just publishes facts; new
  observers can be added without modifying it.

## Educational scope

This is an offline desktop game created for a Senior Capstone Project. It
does not collect data, open network connections, or include advertisements.

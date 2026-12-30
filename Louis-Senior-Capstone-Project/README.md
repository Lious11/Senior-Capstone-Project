# Senior Capstone Project — Neon Serpent

**Fengyu Liu (Louis)** · Student ID 202384014080

Neon Serpent is a modern, design-pattern-driven Snake game written in Python
with pygame. It was built as a Senior Capstone Project and is complete enough
to play: a neon mode-select menu, three difficulty strategies, normal and
golden food, obstacles, pause, restart, achievements, persistent high scores
and a full automated test suite.

![Neon Serpent title screen](neon-serpent/docs/screenshots/menu.png)

## Project documentation

* [Project README and quick start](neon-serpent/README.md)
* [Design patterns and SOLID evidence](neon-serpent/docs/design-patterns.md) —
  State, Strategy and Observer with UML, role tables and tests
* [Architecture](neon-serpent/docs/architecture.md) — module layers, game
  loop, state machine and data model
* [Screenshots](neon-serpent/docs/screenshots) — menu, gameplay, paused and
  game over

## Quick start

```powershell
cd neon-serpent
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m neon_serpent
```

macOS / Linux:

```bash
cd neon-serpent
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m neon_serpent
```

Requires Python 3.10+ and pygame 2.5+. See the
[project README](neon-serpent/README.md) for controls, rules, scoring,
screenshots and development commands.

## Student information

See [`Louis 202384014080.md`](<Louis 202384014080.md>).

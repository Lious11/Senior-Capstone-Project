"""Headless smoke test: menu -> play -> wall collision -> game over -> restart."""
from __future__ import annotations

import random
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from neon_serpent.core.controller import GameController  # noqa: E402
from neon_serpent.core.high_scores import HighScoreRepository  # noqa: E402
from neon_serpent.core.states import Action  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        scores = HighScoreRepository(Path(directory) / "scores.json")
        controller = GameController(scores, rng=random.Random(7))

        assert controller.state.key == "menu"
        controller.handle_action(Action.CONFIRM)
        assert controller.state.key == "playing"
        assert controller.session is not None
        print(
            f"started: difficulty={controller.session.difficulty.key} "
            f"head={controller.session.snake.head} delay={controller.session.step_delay:.3f}s"
        )

        for _ in range(400):
            if controller.state.key == "gameover":
                break
            controller.update(0.05)

        assert controller.state.key == "gameover", "snake should eventually hit the wall"
        assert controller.session is not None
        print(
            f"game over: cause={controller.session.game_over_cause} "
            f"score={controller.session.score} best={scores.best('classic')}"
        )

        controller.handle_action(Action.CONFIRM)
        assert controller.state.key == "playing"
        assert controller.session is not None and controller.session.score == 0
        print("[ok] menu -> play -> game over -> restart works without a window")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

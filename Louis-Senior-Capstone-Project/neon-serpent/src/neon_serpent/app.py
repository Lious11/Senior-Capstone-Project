"""Pygame application shell for Neon Serpent."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from . import __version__
from .core.controller import GameController
from .core.events import AchievementUnlocked
from .core.high_scores import HighScoreRepository
from .core.states import Action
from .ui.renderer import GameRenderer, WINDOW_HEIGHT, WINDOW_WIDTH

KEY_TO_ACTION = {
    pygame.K_UP: Action.UP,
    pygame.K_w: Action.UP,
    pygame.K_DOWN: Action.DOWN,
    pygame.K_s: Action.DOWN,
    pygame.K_LEFT: Action.LEFT,
    pygame.K_a: Action.LEFT,
    pygame.K_RIGHT: Action.RIGHT,
    pygame.K_d: Action.RIGHT,
    pygame.K_RETURN: Action.CONFIRM,
    pygame.K_KP_ENTER: Action.CONFIRM,
    pygame.K_SPACE: Action.CONFIRM,
    pygame.K_p: Action.PAUSE,
    pygame.K_ESCAPE: Action.PAUSE,
    pygame.K_r: Action.RESTART,
    pygame.K_m: Action.MENU,
    pygame.K_q: Action.QUIT,
}


class GameApp:
    """Owns the pygame window, event loop and renderer."""

    def __init__(self, scores_path: str | Path | None = None) -> None:
        pygame.display.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Neon Serpent")
        self.clock = pygame.time.Clock()
        self.controller = GameController(HighScoreRepository(scores_path))
        self.renderer = GameRenderer()
        self.toasts: list[tuple[str, float]] = []
        self.controller.bus.subscribe(AchievementUnlocked, self._on_achievement)

    def _on_achievement(self, event: AchievementUnlocked) -> None:
        expires_at = pygame.time.get_ticks() / 1000.0 + 2.8
        self.toasts.append((f"{event.name} UNLOCKED", expires_at))

    def run(self) -> None:
        while self.controller.running:
            dt = min(self.clock.tick(60) / 1000.0, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.controller.running = False
                elif event.type == pygame.KEYDOWN:
                    action = KEY_TO_ACTION.get(event.key)
                    if action is not None:
                        self.controller.handle_action(action)
            self.controller.update(dt)
            now = pygame.time.get_ticks() / 1000.0
            self.toasts = [toast for toast in self.toasts if toast[1] > now]
            self.renderer.draw(self.screen, self.controller, now, self.toasts)
            pygame.display.flip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="neon-serpent",
        description="Neon Serpent - a modern Snake game built around design patterns.",
    )
    parser.add_argument(
        "--scores",
        default=None,
        help="optional path for the high-score JSON file (default: ~/.neon_serpent/scores.json)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    app = GameApp(scores_path=args.scores)
    try:
        app.run()
    finally:
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

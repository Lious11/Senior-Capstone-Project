"""Pygame renderer for Neon Serpent.

The renderer is intentionally read-only: it draws whatever state the
controller is in and never changes game data. All sizes are pixels.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import pygame

from ..core.board import Food, FoodKind
from ..core.controller import GameController
from ..core.game_session import DEFAULT_HEIGHT, DEFAULT_WIDTH, GameSession
from ..core.geometry import Point
from . import theme

WINDOW_WIDTH = 1120
WINDOW_HEIGHT = 760

CELL_SIZE = 30
BOARD_X = 48
BOARD_Y = 110
BOARD_WIDTH = DEFAULT_WIDTH * CELL_SIZE
BOARD_HEIGHT = DEFAULT_HEIGHT * CELL_SIZE

SIDEBAR_X = 860
SIDEBAR_WIDTH = 212

_FOOTER_Y = 706
_SNAKE_TAIL = (12, 87, 89)
_SNAKE_HEAD = (104, 255, 194)
_SNAKE_EYE = (235, 255, 246)


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] * (1.0 - t) + b[i] * t) for i in range(3))  # type: ignore[return-value]


class GameRenderer:
    """Draws menu, board, HUD and overlays from a ``GameController``."""

    def __init__(self) -> None:
        pygame.font.init()
        self._fonts: dict[str, pygame.font.Font] = {
            "display": self._font(96, bold=True),
            "brand": self._font(36, bold=True),
            "overlay": self._font(58, bold=True),
            "heading": self._font(30, bold=True),
            "subheading": self._font(22, bold=True),
            "body": self._font(18),
            "small": self._font(15),
            "tiny": self._font(12, bold=True),
            "score": self._font(48, bold=True),
            "stat": self._font(25, bold=True),
            "big_score": self._font(72, bold=True),
        }
        self._background = self._build_background()

    @staticmethod
    def _font(size: int, *, bold: bool = False) -> pygame.font.Font:
        return pygame.font.SysFont("bahnschrift,segoeui,arial", size, bold=bold)

    # ------------------------------------------------------------------ helpers
    def _build_background(self) -> pygame.Surface:
        background = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        for y in range(WINDOW_HEIGHT):
            t = y / max(1, WINDOW_HEIGHT - 1)
            pygame.draw.line(background, _mix(theme.BG_TOP, theme.BG_BOTTOM, t),
                             (0, y), (WINDOW_WIDTH, y))
        for y in range(24, WINDOW_HEIGHT, 36):
            for x in range(24, WINDOW_WIDTH, 36):
                pygame.draw.circle(background, theme.BG_DOT, (x, y), 1)
        return background

    def _text(
        self,
        surface: pygame.Surface,
        value: object,
        font: str,
        color: tuple[int, int, int],
        pos: tuple[float, float],
        anchor: str = "topleft",
    ) -> pygame.Rect:
        image = self._fonts[font].render(str(value), True, color)
        rect = image.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
        surface.blit(image, rect)
        return rect

    def _wrap(self, text: str, font: str, max_width: int) -> list[str]:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if self._fonts[font].size(candidate)[0] <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    def _panel(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        *,
        fill: tuple[int, int, int],
        border: tuple[int, int, int] | None = None,
        radius: int = 18,
        width: int = 1,
        shadow: bool = False,
    ) -> None:
        if shadow:
            shadow_surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(shadow_surface, (0, 0, 0, 90), shadow_surface.get_rect(),
                             border_radius=radius)
            surface.blit(shadow_surface, (rect.x, rect.y + 6))
        pygame.draw.rect(surface, fill, rect, border_radius=radius)
        if border is not None:
            pygame.draw.rect(surface, border, rect, width=width, border_radius=radius)

    @staticmethod
    def _accent(session: GameSession) -> tuple[int, int, int]:
        return theme.DIFFICULTY_ACCENTS.get(session.difficulty.key, theme.CYAN)

    # ------------------------------------------------------------------ public API
    def draw(
        self,
        surface: pygame.Surface,
        controller: GameController,
        time_s: float = 0.0,
        toasts: Sequence[tuple[str, float]] = (),
    ) -> None:
        """Draw the complete current frame."""
        surface.blit(self._background, (0, 0))
        if controller.state.key == "menu" or controller.session is None:
            self._draw_menu(surface, controller)
        else:
            session = controller.session
            self._draw_game(surface, controller, session, time_s)
            if controller.state.key == "paused":
                self._draw_paused(surface, controller, session)
            elif controller.state.key == "gameover":
                self._draw_game_over(surface, controller, session)
        if toasts:
            self._draw_toasts(surface, toasts, time_s)

    # ------------------------------------------------------------------ menu
    def _draw_menu(self, surface: pygame.Surface, controller: GameController) -> None:
        center_x = WINDOW_WIDTH // 2
        self._text(surface, "SENIOR CAPSTONE PROJECT", "tiny", theme.DIM, (48, 30), "topleft")
        self._text(surface, "PYTHON  ·  PYGAME", "tiny", theme.DIM,
                   (WINDOW_WIDTH - 48, 30), "topright")

        self._draw_title(surface, center_x, 92)
        self._text(surface, "CLASSIC SNAKE. REIMAGINED IN NEON.", "subheading",
                   theme.MUTED, (center_x, 248), "midtop")

        strategies = list(controller.difficulties)
        count = len(strategies)
        gap = 26
        available = WINDOW_WIDTH - 2 * 82
        card_width = min(300, (available - gap * (count - 1)) // count)
        card_height = 230
        total_width = count * card_width + gap * (count - 1)
        start_x = (WINDOW_WIDTH - total_width) // 2
        top = 308

        for index, strategy in enumerate(strategies):
            selected = strategy is controller.selected_difficulty
            accent = theme.DIFFICULTY_ACCENTS.get(strategy.key, theme.CYAN)
            left = start_x + index * (card_width + gap)
            rect = pygame.Rect(left, top, card_width, card_height)
            self._panel(
                surface,
                rect,
                fill=theme.PANEL_ALT if selected else theme.PANEL,
                border=accent if selected else theme.BORDER,
                radius=22,
                width=3 if selected else 1,
                shadow=True,
            )
            if selected:
                pygame.draw.line(surface, accent, (left + 34, top + 15),
                                 (left + card_width - 34, top + 15), 3)
            center = left + card_width // 2
            self._text(surface, strategy.name, "heading", accent, (center, top + 30), "midtop")
            lines = self._wrap(strategy.tagline, "body", card_width - 44)
            text_y = top + 86
            for line in lines:
                self._text(surface, line, "body", theme.TEXT, (center, text_y), "midtop")
                text_y += 25

            pygame.draw.line(surface, theme.BORDER, (left + 28, top + 168),
                             (left + card_width - 28, top + 168), 1)
            best = controller.best_for(strategy)
            self._text(surface, "BEST", "tiny", theme.MUTED, (left + 48, top + 182), "midtop")
            self._text(surface, f"{best:04d}", "subheading", theme.GOLD,
                       (left + 48, top + 198), "midtop")
            self._text(surface, "OBSTACLES", "tiny", theme.MUTED,
                       (left + card_width - 48, top + 182), "midtop")
            self._text(surface, strategy.obstacle_count(), "subheading", theme.TEXT,
                       (left + card_width - 48, top + 198), "midtop")

        self._text(
            surface,
            "UP / DOWN  CHOOSE MODE      ENTER  START RUN      Q  QUIT",
            "subheading",
            theme.TEXT,
            (center_x, 588),
            "midtop",
        )
        self._draw_footer(surface)

    def _draw_title(self, surface: pygame.Surface, center_x: int, y: int) -> None:
        parts = (("NEON", theme.MINT), (" ", theme.MINT), ("SERPENT", theme.CYAN))
        font = self._fonts["display"]
        total = sum(font.size(text)[0] for text, _ in parts)
        x = center_x - total // 2
        for text, _ in parts:
            shadow = font.render(text, True, (7, 48, 54))
            surface.blit(shadow, (x, y + 6))
            x += font.size(text)[0]
        x = center_x - total // 2
        for text, color in parts:
            image = font.render(text, True, color)
            surface.blit(image, (x, y))
            x += image.get_width()

    def _draw_footer(self, surface: pygame.Surface) -> None:
        self._text(
            surface,
            "ARROWS / WASD  steer     P / ESC  pause     R  restart     M  menu",
            "small",
            theme.MUTED,
            (WINDOW_WIDTH // 2, _FOOTER_Y),
            "midtop",
        )

    # ------------------------------------------------------------------ game screen
    def _draw_game(
        self,
        surface: pygame.Surface,
        controller: GameController,
        session: GameSession,
        time_s: float,
    ) -> None:
        self._text(surface, "NEON SERPENT", "brand", theme.MINT, (BOARD_X, 30), "topleft")
        self._text(surface, "SENIOR CAPSTONE PROJECT", "tiny", theme.DIM,
                   (WINDOW_WIDTH - 48, 33), "topright")
        pygame.draw.line(surface, theme.BORDER, (BOARD_X, 88),
                         (WINDOW_WIDTH - 48, 88), 1)

        self._draw_board(surface, session, time_s)
        self._draw_sidebar(surface, controller, session)
        self._draw_footer(surface)

    def _draw_board(self, surface: pygame.Surface, session: GameSession, time_s: float) -> None:
        accent = self._accent(session)
        rect = pygame.Rect(BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT)
        self._panel(surface, rect, fill=theme.BOARD_BG,
                    border=_mix(accent, theme.BOARD_BG, 0.55), radius=16, width=2)

        # Subtle grid inside the rounded board.
        for column in range(1, DEFAULT_WIDTH):
            x = BOARD_X + column * CELL_SIZE
            pygame.draw.line(surface, theme.GRID, (x, BOARD_Y + 8),
                             (x, BOARD_Y + BOARD_HEIGHT - 8), 1)
        for row in range(1, DEFAULT_HEIGHT):
            y = BOARD_Y + row * CELL_SIZE
            pygame.draw.line(surface, theme.GRID, (BOARD_X + 8, y),
                             (BOARD_X + BOARD_WIDTH - 8, y), 1)

        for obstacle in session.board.obstacles:
            cell = pygame.Rect(
                BOARD_X + obstacle.x * CELL_SIZE,
                BOARD_Y + obstacle.y * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE,
            ).inflate(-8, -8)
            pygame.draw.rect(surface, (51, 25, 54), cell, border_radius=7)
            pygame.draw.rect(surface, (157, 58, 100), cell, width=1, border_radius=7)
            cx, cy = cell.center
            pygame.draw.polygon(surface, (112, 44, 82),
                                [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)])

        if session.food is not None:
            self._draw_food(surface, session.food, time_s)
        self._draw_snake(surface, session)

    def _draw_food(self, surface: pygame.Surface, food: Food, time_s: float) -> None:
        cx = BOARD_X + food.position.x * CELL_SIZE + CELL_SIZE / 2
        cy = BOARD_Y + food.position.y * CELL_SIZE + CELL_SIZE / 2
        pulse = 1.0 + 0.08 * math.sin(time_s * 5.0)
        if food.kind is FoodKind.GOLDEN:
            pygame.draw.circle(surface, (68, 54, 25), (int(cx), int(cy)), int(16 * pulse))
            pygame.draw.polygon(
                surface,
                theme.GOLD,
                _star_points(cx, cy, 13.5 * pulse, 6.2 * pulse),
            )
            pygame.draw.circle(surface, (255, 240, 172), (int(cx), int(cy)), 2)
        else:
            pygame.draw.circle(surface, (80, 28, 51), (int(cx), int(cy)), int(15 * pulse))
            pygame.draw.circle(surface, theme.PINK, (int(cx), int(cy)), int(10 * pulse))
            pygame.draw.circle(surface, (255, 201, 213), (int(cx - 3), int(cy - 4)), 3)

    def _draw_snake(self, surface: pygame.Surface, session: GameSession) -> None:
        body = list(session.snake.body)
        last = max(1, len(body) - 1)
        for index in range(len(body) - 1, -1, -1):
            point = body[index]
            t = 1.0 - index / last
            rect = pygame.Rect(
                BOARD_X + point.x * CELL_SIZE,
                BOARD_Y + point.y * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE,
            )
            if index == 0:
                rect = rect.inflate(-2, -2)
                radius = 10
            else:
                rect = rect.inflate(-4, -4)
                radius = 8
            pygame.draw.rect(surface, _mix(_SNAKE_TAIL, _SNAKE_HEAD, t), rect, border_radius=radius)

        head = body[0]
        center_x = BOARD_X + head.x * CELL_SIZE + CELL_SIZE / 2
        center_y = BOARD_Y + head.y * CELL_SIZE + CELL_SIZE / 2
        delta = session.snake.direction.delta
        perp_x, perp_y = -delta.y, delta.x
        for sign in (-1, 1):
            ex = center_x + delta.x * 5 + sign * perp_x * 5
            ey = center_y + delta.y * 5 + sign * perp_y * 5
            pygame.draw.circle(surface, _SNAKE_EYE, (int(ex), int(ey)), 3)
            pygame.draw.circle(
                surface,
                (4, 32, 30),
                (int(ex + delta.x * 1.2), int(ey + delta.y * 1.2)),
                1,
            )

    def _draw_sidebar(
        self,
        surface: pygame.Surface,
        controller: GameController,
        session: GameSession,
    ) -> None:
        accent = self._accent(session)
        x, w = SIDEBAR_X, SIDEBAR_WIDTH

        # Score card.
        score_rect = pygame.Rect(x, BOARD_Y, w, 168)
        self._panel(surface, score_rect, fill=theme.PANEL, border=theme.BORDER,
                    radius=18, shadow=True)
        self._text(surface, "SCORE", "tiny", theme.MUTED, (x + 20, BOARD_Y + 16), "topleft")
        self._text(surface, str(session.score).zfill(4), "score", theme.TEXT,
                   (x + 18, BOARD_Y + 32), "topleft")
        pygame.draw.line(surface, theme.BORDER, (x + 20, BOARD_Y + 98),
                         (x + w - 20, BOARD_Y + 98), 1)
        self._text(surface, "BEST", "tiny", theme.MUTED, (x + 20, BOARD_Y + 110), "topleft")
        self._text(surface, f"{controller.best_for(session.difficulty):04d}", "stat",
                   theme.GOLD, (x + 20, BOARD_Y + 127), "topleft")
        self._text(surface, "LEVEL", "tiny", theme.MUTED, (x + 124, BOARD_Y + 110), "topleft")
        self._text(surface, session.level, "stat", accent, (x + 124, BOARD_Y + 127), "topleft")

        # Mode card.
        mode_top = BOARD_Y + 180
        mode_rect = pygame.Rect(x, mode_top, w, 164)
        self._panel(surface, mode_rect, fill=theme.PANEL, border=theme.BORDER,
                    radius=18, shadow=True)
        self._text(surface, "MODE", "tiny", theme.MUTED, (x + 20, mode_top + 16), "topleft")
        self._text(surface, session.difficulty.name, "heading", accent,
                   (x + 20, mode_top + 34), "topleft")
        tagline_y = mode_top + 76
        for line in self._wrap(session.difficulty.tagline, "small", w - 40):
            self._text(surface, line, "small", theme.TEXT, (x + 20, tagline_y), "topleft")
            tagline_y += 20
        self._text(surface, f"LENGTH {session.snake.length:02d}", "tiny", theme.MUTED,
                   (x + 20, mode_top + 142), "topleft")

        # Controls card.
        controls_top = BOARD_Y + 356
        controls_rect = pygame.Rect(x, controls_top, w, 184)
        self._panel(surface, controls_rect, fill=theme.PANEL, border=theme.BORDER,
                    radius=18, shadow=True)
        self._text(surface, "CONTROLS", "tiny", theme.MUTED,
                   (x + 20, controls_top + 16), "topleft")
        rows = (
            ("WASD/ARROWS", "Steer"),
            ("P / ESC", "Pause"),
            ("ENTER", "Confirm"),
            ("R", "Restart"),
            ("M", "Menu"),
        )
        row_y = controls_top + 42
        for key, action in rows:
            self._text(surface, key, "small", theme.TEXT, (x + 20, row_y), "topleft")
            self._text(surface, action, "small", theme.MUTED, (x + 134, row_y), "topleft")
            row_y += 26

    # ------------------------------------------------------------------ overlays
    def _overlay(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
        overlay.fill((4, 9, 22, 225))
        surface.blit(overlay, (BOARD_X, BOARD_Y))

    def _draw_paused(
        self,
        surface: pygame.Surface,
        controller: GameController,
        session: GameSession,
    ) -> None:
        self._overlay(surface)
        cx = BOARD_X + BOARD_WIDTH // 2
        self._text(surface, "PAUSED", "overlay", theme.CYAN, (cx, BOARD_Y + 170), "midtop")
        self._text(surface, "Take a breath. The serpent will wait.", "body",
                   theme.TEXT, (cx, BOARD_Y + 262), "midtop")
        self._text(surface, "P / ESC   RESUME       R   RESTART       M   MENU",
                   "subheading", theme.MUTED, (cx, BOARD_Y + 365), "midtop")

    def _draw_game_over(
        self,
        surface: pygame.Surface,
        controller: GameController,
        session: GameSession,
    ) -> None:
        self._overlay(surface)
        cx = BOARD_X + BOARD_WIDTH // 2
        if session.won:
            headline, color = "BOARD CLEARED", theme.GOLD
            cause_text = "Every cell is yours. Perfect run."
        else:
            headline, color = "GAME OVER", theme.PINK
            cause_text = {
                "wall": "Crashed into the wall.",
                "self": "Bit your own tail.",
                "obstacle": "Hit an obstacle.",
            }.get(session.game_over_cause, "Run over.")
        self._text(surface, headline, "overlay", color, (cx, BOARD_Y + 108), "midtop")
        self._text(surface, cause_text, "subheading", theme.TEXT,
                   (cx, BOARD_Y + 188), "midtop")
        self._text(surface, "FINAL SCORE", "tiny", theme.MUTED,
                   (cx, BOARD_Y + 238), "midtop")
        self._text(surface, session.score, "big_score", theme.TEXT,
                   (cx, BOARD_Y + 258), "midtop")
        if controller.last_run_new_record:
            self._text(surface, "NEW HIGH SCORE!", "heading", theme.GOLD,
                       (cx, BOARD_Y + 350), "midtop")
        else:
            self._text(surface, f"BEST  {controller.best_for(session.difficulty)}",
                       "subheading", theme.GOLD, (cx, BOARD_Y + 354), "midtop")
        self._text(surface, "ENTER   PLAY AGAIN       M   MENU",
                   "subheading", theme.MUTED, (cx, BOARD_Y + 455), "midtop")

    def _draw_toasts(
        self,
        surface: pygame.Surface,
        toasts: Sequence[tuple[str, float]],
        now: float,
    ) -> None:
        center_x = BOARD_X + BOARD_WIDTH // 2
        y = BOARD_Y + 18
        for text, expires_at in toasts:
            if expires_at <= now:
                continue
            image = self._fonts["subheading"].render(text, True, theme.GOLD)
            pill = pygame.Rect(0, 0, image.get_width() + 44, image.get_height() + 18)
            pill.midtop = (center_x, y)
            self._panel(surface, pill, fill=theme.PANEL_ALT, border=theme.GOLD,
                        radius=14, width=1)
            surface.blit(image, image.get_rect(center=pill.center))
            y += pill.height + 8


def _star_points(
    cx: float,
    cy: float,
    outer: float,
    inner: float,
    points: int = 5,
    rotation: float = -math.pi / 2,
) -> list[tuple[int, int]]:
    result: list[tuple[int, int]] = []
    for index in range(points * 2):
        radius = outer if index % 2 == 0 else inner
        angle = rotation + index * math.pi / points
        result.append((int(cx + math.cos(angle) * radius), int(cy + math.sin(angle) * radius)))
    return result

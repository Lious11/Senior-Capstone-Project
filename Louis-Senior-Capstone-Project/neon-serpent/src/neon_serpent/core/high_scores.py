"""Small JSON-backed high-score repository (one best score per difficulty)."""
from __future__ import annotations

import json
from pathlib import Path


class HighScoreRepository:
    """Persist the best score for each difficulty key in a JSON file."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else Path.home() / ".neon_serpent" / "scores.json"
        self._scores: dict[str, int] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(raw, dict):
            return
        for key, value in raw.items():
            if isinstance(key, str) and isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                self._scores[key] = value

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self._scores, indent=2, sort_keys=True), encoding="utf-8")
        tmp.replace(self.path)

    def best(self, difficulty_key: str) -> int:
        return self._scores.get(difficulty_key, 0)

    def record(self, difficulty_key: str, score: int) -> bool:
        """Store ``score`` when it beats the old best; return whether it did."""
        if score <= self.best(difficulty_key):
            return False
        self._scores[difficulty_key] = score
        try:
            self._save()
        except OSError:
            pass  # a read-only home directory must not crash a game
        return True

    @property
    def scores(self) -> dict[str, int]:
        return dict(self._scores)

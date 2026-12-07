"""Saves statistics, the leaderboard and settings as JSON files."""

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from hangman.config import (
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_DIFFICULTY,
    DIFFICULTIES,
    LEADERBOARD_SIZE,
    MAX_NAME_LENGTH,
)

logger = logging.getLogger(__name__)


@dataclass
class Stats:
    """Results of all finished games.

    Attributes:
        played: Number of finished games.
        wins: Number of games won.
        current_streak: Wins in a row up to now.
        best_streak: Most wins in a row so far.
    """

    played: int = 0
    wins: int = 0
    current_streak: int = 0
    best_streak: int = 0

    @property
    def win_rate(self) -> float:
        """Share of games won, from 0 to 1."""
        return self.wins / self.played if self.played else 0.0

    def record(self, won: bool) -> None:
        """Add the result of one finished game."""
        self.played += 1
        if won:
            self.wins += 1
            self.current_streak += 1
            self.best_streak = max(self.best_streak, self.current_streak)
        else:
            self.current_streak = 0


@dataclass(frozen=True)
class LeaderboardEntry:
    """One leaderboard score.

    Attributes:
        name: The player's name.
        score: The points earned.
        difficulty: Key of the difficulty level played.
    """

    name: str
    score: int
    difficulty: str


@dataclass
class Settings:
    """The player's preferences.

    Attributes:
        player_name: Name for the leaderboard, empty until the player sets it.
        difficulty: Key of the default difficulty level.
        category: Key of the default word category.
    """

    player_name: str = ""
    difficulty: str = DEFAULT_DIFFICULTY
    category: str = DEFAULT_CATEGORY


class Storage:
    """Reads and writes the player's files in one folder.

    Missing or damaged files count as empty, and a failed save is logged, so a
    file problem never stops the game.
    """

    def __init__(self, directory: Path) -> None:
        """Use the given folder, which is created on the first save."""
        self._stats_file = directory / "stats.json"
        self._leaderboard_file = directory / "leaderboard.json"
        self._settings_file = directory / "settings.json"

    def load_stats(self) -> Stats:
        """Return the saved statistics."""
        data = _read_json(self._stats_file)
        try:
            stats = Stats(**data) if data is not None else Stats()
        except TypeError:
            return Stats()
        return stats if all(map(_is_count, asdict(stats).values())) else Stats()

    def save_stats(self, stats: Stats) -> None:
        """Save the statistics."""
        _write_json(self._stats_file, asdict(stats))

    def load_leaderboard(self) -> list[LeaderboardEntry]:
        """Return the saved scores, highest first."""
        data = _read_json(self._leaderboard_file)
        if not isinstance(data, list):
            return []
        entries = [entry for item in data if (entry := _parse_entry(item))]
        return _top_scores(entries)

    def is_high_score(self, score: int) -> bool:
        """Return whether the score would enter the leaderboard."""
        entries = self.load_leaderboard()
        return score > 0 and (
            len(entries) < LEADERBOARD_SIZE or score > entries[-1].score
        )

    def add_score(self, entry: LeaderboardEntry) -> None:
        """Add a score and keep only the highest ones."""
        entries = _top_scores([*self.load_leaderboard(), entry])
        _write_json(self._leaderboard_file, [asdict(item) for item in entries])

    def load_settings(self) -> Settings:
        """Return the saved settings, with defaults for invalid values."""
        data = _read_json(self._settings_file)
        settings = Settings()
        if not isinstance(data, dict):
            return settings
        name = data.get("player_name")
        if isinstance(name, str):
            settings.player_name = name[:MAX_NAME_LENGTH]
        if data.get("difficulty") in list(DIFFICULTIES):
            settings.difficulty = data["difficulty"]
        if data.get("category") in list(CATEGORIES):
            settings.category = data["category"]
        return settings

    def save_settings(self, settings: Settings) -> None:
        """Save the settings."""
        _write_json(self._settings_file, asdict(settings))


def _read_json(path: Path) -> Any:
    """Return the file's content, or None if it is missing or damaged."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        logger.warning("Could not read %s: %s", path, error)
        return None


def _write_json(path: Path, data: object) -> None:
    """Write the file in one step, so an interruption cannot damage it."""
    temporary = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temporary.replace(path)
    except OSError as error:
        logger.warning("Could not save %s: %s", path, error)


def _is_count(value: object) -> bool:
    """Return whether the value is a whole number of 0 or more."""
    return isinstance(value, int) and value >= 0


def _parse_entry(item: object) -> LeaderboardEntry | None:
    """Return a leaderboard entry from saved data, or None if it is invalid."""
    match item:
        case {"name": str(name), "score": int(score), "difficulty": str(difficulty)}:
            if difficulty in DIFFICULTIES:
                return LeaderboardEntry(name[:MAX_NAME_LENGTH], score, difficulty)
    return None


def _top_scores(entries: list[LeaderboardEntry]) -> list[LeaderboardEntry]:
    """Return the highest scores in order; earlier entries win ties."""
    ranked = sorted(entries, key=lambda entry: entry.score, reverse=True)
    return ranked[:LEADERBOARD_SIZE]

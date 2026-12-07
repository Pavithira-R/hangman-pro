"""Constants and settings shared across the game."""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_MISTAKES = 6
MAX_HINTS = 2

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WORDS_FILE = DATA_DIR / "words.txt"


@dataclass(frozen=True)
class Difficulty:
    """Rules for one difficulty level.

    Attributes:
        name: Name shown to the player.
        min_length: Shortest word allowed.
        max_length: Longest word allowed, or None for no limit.
        max_mistakes: Number of wrong guesses that loses the game.
    """

    name: str
    min_length: int
    max_length: int | None
    max_mistakes: int


DIFFICULTIES = {
    "easy": Difficulty("Easy", 4, 6, 8),
    "medium": Difficulty("Medium", 6, 8, DEFAULT_MAX_MISTAKES),
    "hard": Difficulty("Hard", 9, None, 5),
}
DEFAULT_DIFFICULTY = DIFFICULTIES["medium"]

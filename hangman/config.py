"""Constants and settings shared across the game."""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_MISTAKES = 6
MAX_HINTS = 2

BASE_POINTS = 100
POINTS_PER_LETTER = 10
POINTS_PER_LIFE = 20
HINT_COST = 30

LEADERBOARD_SIZE = 10
MAX_NAME_LENGTH = 20

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WORDS_FILE = DATA_DIR / "words.txt"
USER_DATA_DIR = DATA_DIR
LOG_FILE_NAME = "hangman.log"

CATEGORIES = {
    "general": WORDS_FILE,
    "animals": DATA_DIR / "categories" / "animals.txt",
    "countries": DATA_DIR / "categories" / "countries.txt",
    "technology": DATA_DIR / "categories" / "technology.txt",
    "programming": DATA_DIR / "categories" / "programming.txt",
}
DEFAULT_CATEGORY = "general"


@dataclass(frozen=True)
class Difficulty:
    """Rules for one difficulty level.

    Attributes:
        name: Name shown to the player.
        min_length: Shortest word allowed.
        max_length: Longest word allowed, or None for no limit.
        max_mistakes: Number of wrong guesses that loses the game.
        score_multiplier: Factor applied to the points for the word.
    """

    name: str
    min_length: int
    max_length: int | None
    max_mistakes: int
    score_multiplier: float


DIFFICULTIES = {
    "easy": Difficulty("Easy", 4, 6, 8, 1.0),
    "medium": Difficulty("Medium", 6, 8, DEFAULT_MAX_MISTAKES, 1.5),
    "hard": Difficulty("Hard", 9, None, 5, 2.0),
}
DEFAULT_DIFFICULTY = "medium"

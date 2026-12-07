"""Word loading, filtering and selection."""

import random
from collections.abc import Sequence
from pathlib import Path

from hangman.config import WORDS_FILE, Difficulty

_VOWELS = frozenset("AEIOUY")


class WordListError(Exception):
    """Raised when no usable words are available."""


def load_words(path: Path = WORDS_FILE) -> list[str]:
    """Load a word list with one word per line.

    Words are converted to uppercase and duplicates are dropped. Entries with
    other characters, or without a vowel (abbreviations such as "html"), are
    skipped.

    Args:
        path: The word list file.

    Returns:
        The usable words, in file order.

    Raises:
        WordListError: If the file cannot be read or has no usable words.
    """
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise WordListError(f"Could not read the word list: {path}") from error

    cleaned = (line.strip().upper() for line in lines)
    words = list(dict.fromkeys(word for word in cleaned if _is_usable(word)))
    if not words:
        raise WordListError(f"The word list has no usable words: {path}")
    return words


def filter_by_difficulty(words: Sequence[str], difficulty: Difficulty) -> list[str]:
    """Return the words whose length suits the difficulty."""
    return [
        word
        for word in words
        if len(word) >= difficulty.min_length
        and (difficulty.max_length is None or len(word) <= difficulty.max_length)
    ]


def choose_word(words: Sequence[str], difficulty: Difficulty) -> str:
    """Pick a random word for the difficulty.

    Args:
        words: The words to choose from.
        difficulty: The level that sets the word length.

    Returns:
        The chosen word.

    Raises:
        WordListError: If no word has a suitable length.
    """
    candidates = filter_by_difficulty(words, difficulty)
    if not candidates:
        raise WordListError(f"No words available for {difficulty.name} difficulty.")
    return random.choice(candidates)


def _is_usable(word: str) -> bool:
    """Return whether the word has only A-Z letters and at least one vowel."""
    return word.isascii() and word.isalpha() and not _VOWELS.isdisjoint(word)

"""Tests for word loading and selection."""

from pathlib import Path

import pytest

from hangman.config import CATEGORIES, DIFFICULTIES
from hangman.words import WordListError, choose_word, filter_by_difficulty, load_words

WORDS = ["CAT", "FROG", "PYTHON", "GIRAFFE", "ELEPHANT", "CROCODILE"]


def test_load_words_cleans_the_list(tmp_path: Path) -> None:
    """Only unique alphabetic words with a vowel are kept, in uppercase."""
    path = tmp_path / "words.txt"
    path.write_text(
        "  apple \n\nit's\nabc1\ncafé\nhtml\nApple\nrhythm\n", encoding="utf-8"
    )
    assert load_words(path) == ["APPLE", "RHYTHM"]


def test_missing_file(tmp_path: Path) -> None:
    """A missing file gives a clear error."""
    with pytest.raises(WordListError, match="Could not read"):
        load_words(tmp_path / "missing.txt")


def test_file_without_usable_words(tmp_path: Path) -> None:
    """A file without usable words gives a clear error."""
    path = tmp_path / "words.txt"
    path.write_text("123\n", encoding="utf-8")
    with pytest.raises(WordListError, match="no usable words"):
        load_words(path)


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        ("easy", ["FROG", "PYTHON"]),
        ("medium", ["PYTHON", "GIRAFFE", "ELEPHANT"]),
        ("hard", ["CROCODILE"]),
    ],
)
def test_filter_by_difficulty(level: str, expected: list[str]) -> None:
    """Each level keeps only words in its length range."""
    assert filter_by_difficulty(WORDS, DIFFICULTIES[level]) == expected


def test_choose_word_respects_difficulty() -> None:
    """The chosen word suits the level."""
    assert choose_word(WORDS, DIFFICULTIES["hard"]) == "CROCODILE"


def test_choose_word_without_candidates() -> None:
    """A level without any suitable words gives a clear error."""
    with pytest.raises(WordListError, match="Hard"):
        choose_word(["CAT"], DIFFICULTIES["hard"])


@pytest.mark.parametrize("level", DIFFICULTIES)
@pytest.mark.parametrize("category", CATEGORIES)
def test_every_category_supports_every_level(category: str, level: str) -> None:
    """Each included word list has enough words for each level."""
    words = load_words(CATEGORIES[category])
    assert len(filter_by_difficulty(words, DIFFICULTIES[level])) >= 20

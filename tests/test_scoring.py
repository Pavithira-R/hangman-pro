"""Tests for score calculation."""

import pytest

from hangman.config import DIFFICULTIES
from hangman.engine import Game
from hangman.scoring import calculate_score


def won_game(max_mistakes: int = 6, wrong: str = "", hints_used: int = 0) -> Game:
    """Return a won game with the word PYTHON."""
    return Game(
        "PYTHON",
        max_mistakes=max_mistakes,
        correct=set("PYTHON"),
        wrong=set(wrong),
        hints_used=hints_used,
    )


@pytest.mark.parametrize(
    ("level", "expected"), [("easy", 320), ("medium", 360), ("hard", 420)]
)
def test_perfect_win_on_each_level(level: str, expected: int) -> None:
    """A win without mistakes matches the formula."""
    difficulty = DIFFICULTIES[level]
    game = won_game(max_mistakes=difficulty.max_mistakes)
    assert calculate_score(game, difficulty) == expected


def test_mistakes_lower_the_score() -> None:
    """Each lost life costs 20 points."""
    assert calculate_score(won_game(wrong="AB"), DIFFICULTIES["medium"]) == 320


def test_hints_lower_the_score() -> None:
    """Each hint costs 30 points."""
    assert calculate_score(won_game(hints_used=2), DIFFICULTIES["medium"]) == 300


def test_score_is_never_negative() -> None:
    """Many hints cannot push the score below 0."""
    assert calculate_score(won_game(hints_used=50), DIFFICULTIES["medium"]) == 0


@pytest.mark.parametrize("wrong", ["", "ABCDEF"])
def test_unfinished_or_lost_game_scores_zero(wrong: str) -> None:
    """Only a win earns points."""
    game = Game("PYTHON", wrong=set(wrong))
    assert calculate_score(game, DIFFICULTIES["medium"]) == 0

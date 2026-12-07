"""Tests for the gallows art."""

import pytest

from hangman.art import GALLOWS, gallows


def test_seven_distinct_stages() -> None:
    """There is one drawing for each of 0 to 6 mistakes."""
    assert len(set(GALLOWS)) == 7


@pytest.mark.parametrize("mistakes", range(7))
def test_six_lives_use_every_stage(mistakes: int) -> None:
    """With 6 lives, each mistake shows the next drawing."""
    assert gallows(mistakes, 6) == GALLOWS[mistakes]


@pytest.mark.parametrize(
    ("max_mistakes", "stages"),
    [(8, [0, 1, 2, 2, 3, 4, 4, 5, 6]), (5, [0, 1, 2, 4, 5, 6])],
)
def test_other_lives_are_scaled(max_mistakes: int, stages: list[int]) -> None:
    """The full figure appears only when the game is lost."""
    shown = [gallows(m, max_mistakes) for m in range(max_mistakes + 1)]
    assert shown == [GALLOWS[stage] for stage in stages]

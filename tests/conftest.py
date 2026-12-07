"""Shared test fixtures."""

import pytest

from hangman.engine import Game


@pytest.fixture
def game() -> Game:
    """Return a new game with a fixed word."""
    return Game("PYTHON")

"""Score calculation."""

from hangman.config import (
    BASE_POINTS,
    HINT_COST,
    POINTS_PER_LETTER,
    POINTS_PER_LIFE,
    Difficulty,
)
from hangman.engine import Game, Status


def calculate_score(game: Game, difficulty: Difficulty) -> int:
    """Return the points earned in a game.

    Args:
        game: The game to score.
        difficulty: The level the game was played on.

    Returns:
        The points for a win, never below 0. A game that is not won scores 0.
    """
    if game.status is not Status.WON:
        return 0
    word_points = BASE_POINTS + POINTS_PER_LETTER * len(set(game.secret))
    score = (
        word_points * difficulty.score_multiplier
        + POINTS_PER_LIFE * game.lives_left
        - HINT_COST * game.hints_used
    )
    return max(0, round(score))

"""Application startup."""

from hangman import ui
from hangman.config import CATEGORIES, Difficulty
from hangman.engine import Game
from hangman.words import WordListError, choose_word, load_words


def main() -> int:
    """Run the game.

    Returns:
        The process exit code: 0 on success, 1 if no words are available.
    """
    try:
        ui.run(_new_game)
    except WordListError as error:
        ui.show_error(str(error))
        return 1
    except (KeyboardInterrupt, EOFError):
        ui.show_goodbye()
    return 0


def _new_game(difficulty: Difficulty, category: str) -> Game:
    """Create a game with a random word from the category."""
    secret = choose_word(load_words(CATEGORIES[category]), difficulty)
    return Game(secret, max_mistakes=difficulty.max_mistakes)

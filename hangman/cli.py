"""Application startup."""

from hangman import ui
from hangman.config import DEFAULT_DIFFICULTY
from hangman.engine import Game
from hangman.words import WordListError, choose_word, load_words


def main() -> int:
    """Run the game.

    Returns:
        The process exit code: 0 on success, 1 if no words are available.
    """
    difficulty = DEFAULT_DIFFICULTY
    try:
        words = load_words()
        ui.run(
            lambda: Game(
                choose_word(words, difficulty), max_mistakes=difficulty.max_mistakes
            )
        )
    except WordListError as error:
        ui.show_error(str(error))
        return 1
    except (KeyboardInterrupt, EOFError):
        ui.show_goodbye()
    return 0

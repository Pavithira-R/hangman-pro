"""Command-line options and application startup."""

import argparse
from collections.abc import Sequence

from hangman import __version__, ui
from hangman.config import CATEGORIES, DIFFICULTIES, USER_DATA_DIR, Difficulty
from hangman.engine import Game
from hangman.storage import Storage
from hangman.words import WordListError, choose_word, load_words


def main(argv: Sequence[str] | None = None) -> int:
    """Run the game.

    Args:
        argv: Command-line arguments, or None to use those of the process.

    Returns:
        The process exit code: 0 on success, 1 if no words are available.
    """
    args = _parse_args(argv)
    storage = Storage(USER_DATA_DIR)
    start = None
    if args.difficulty or args.category:
        settings = storage.load_settings()
        start = (
            args.difficulty or settings.difficulty,
            args.category or settings.category,
        )
    try:
        ui.run(_new_game, storage, start)
    except WordListError as error:
        ui.show_error(str(error))
        return 1
    except (KeyboardInterrupt, EOFError):
        ui.show_goodbye()
    return 0


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="hangman.py",
        description="Play Hangman in the terminal.",
        epilog="With --difficulty or --category, a game starts right away.",
    )
    parser.add_argument("--difficulty", type=str.lower, choices=list(DIFFICULTIES))
    parser.add_argument("--category", type=str.lower, choices=list(CATEGORIES))
    parser.add_argument(
        "--version", action="version", version=f"Hangman Pro {__version__}"
    )
    return parser.parse_args(argv)


def _new_game(difficulty: Difficulty, category: str) -> Game:
    """Create a game with a random word from the category."""
    secret = choose_word(load_words(CATEGORIES[category]), difficulty)
    return Game(secret, max_mistakes=difficulty.max_mistakes)

"""Command-line options and application startup."""

import argparse
import logging
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from hangman import __version__, ui
from hangman.config import (
    CATEGORIES,
    DIFFICULTIES,
    LOG_FILE_NAME,
    USER_DATA_DIR,
    Difficulty,
)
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
    with _log_to_file(USER_DATA_DIR / LOG_FILE_NAME):
        return _run(args)


def _run(args: argparse.Namespace) -> int:
    """Run the game with the parsed arguments and return the exit code."""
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


@contextmanager
def _log_to_file(path: Path) -> Iterator[None]:
    """Send the game's log messages to a file, or drop them if it cannot open."""
    handler: logging.Handler
    try:
        handler = logging.FileHandler(path, encoding="utf-8")
    except OSError:
        handler = logging.NullHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logger = logging.getLogger("hangman")
    logger.addHandler(handler)
    try:
        yield
    finally:
        logger.removeHandler(handler)
        handler.close()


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

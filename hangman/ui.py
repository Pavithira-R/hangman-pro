"""Terminal interface: shows the game and reads the player's input."""

from rich.console import Console

from hangman.art import gallows
from hangman.engine import Game, GuessResult, Status

console = Console(highlight=False)


def play_game(game: Game) -> None:
    """Run one game until it is won or lost.

    Args:
        game: The game to play.
    """
    message = "Guess the word, one letter at a time."
    while game.status is Status.IN_PROGRESS:
        _show_board(game, message)
        letter = console.input("\nYour guess: ").strip()
        message = _feedback(game.guess(letter), letter.upper())
    _show_result(game)


def show_error(message: str) -> None:
    """Show an error message."""
    console.print(f"Error: {message}", markup=False)


def show_goodbye() -> None:
    """Show a message when the player leaves early."""
    console.print("\nThanks for playing. Goodbye!")


def _feedback(result: GuessResult, letter: str) -> str:
    """Return the message for a guess."""
    match result:
        case GuessResult.CORRECT:
            return f"Yes! {letter} is in the word."
        case GuessResult.WRONG:
            return f"Sorry, {letter} is not in the word."
        case GuessResult.ALREADY_GUESSED:
            return f"You already guessed {letter}. No life lost."
        case GuessResult.INVALID:
            return "Please enter a single letter from A to Z."


def _show_board(game: Game, message: str) -> None:
    """Show the gallows, word, guessed letters and lives left."""
    guessed = " ".join(sorted(game.correct | game.wrong)) or "-"
    console.clear()
    console.print("HANGMAN PRO")
    console.print(gallows(game.mistakes, game.max_mistakes))
    console.print(f"\nWord:       {game.masked_word()}")
    console.print(f"Guessed:    {guessed}")
    console.print(f"Lives left: {game.lives_left}")
    console.print(f"\n{message}")


def _show_result(game: Game) -> None:
    """Show the final board with a victory or defeat message."""
    won = game.status is Status.WON
    _show_board(game, "YOU WIN!" if won else "GAME OVER")
    console.print(f"The word was {game.secret}.")

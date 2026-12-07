"""Terminal interface: shows the game and reads the player's input."""

from collections.abc import Callable

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from hangman.art import gallows
from hangman.engine import Game, GuessResult, Status

PANEL_WIDTH = 64
MENU_OPTIONS = {"1": "Play", "q": "Quit"}

console = Console(highlight=False)


def run(new_game: Callable[[], Game]) -> None:
    """Show the main menu until the player quits.

    Args:
        new_game: Creates a game with a new secret word.
    """
    while _choose_menu_option() != "q":
        _play_until_done(new_game)
    show_goodbye()


def play_game(game: Game) -> None:
    """Run one game until it is won or lost.

    Args:
        game: The game to play.
    """
    message = Text("Guess the word, one letter at a time.")
    while game.status is Status.IN_PROGRESS:
        _show_board(game, message)
        letter = console.input("\n[bold]Your guess:[/bold] ").strip()
        message = _feedback(game.guess(letter), letter.upper())
    _show_result(game)


def show_error(message: str) -> None:
    """Show an error message."""
    console.print(Text(f"Error: {message}", style="bold red"))


def show_goodbye() -> None:
    """Show a message when the player leaves."""
    console.print("\n[cyan]Thanks for playing. Goodbye![/cyan]")


def _choose_menu_option() -> str:
    """Show the main menu and return the key of the chosen option."""
    menu = Table.grid(padding=(0, 2))
    for key, label in MENU_OPTIONS.items():
        menu.add_row(Text(key.upper(), style="bold cyan"), label)
    console.clear()
    console.print(
        Panel(
            menu,
            title="[bold cyan]HANGMAN PRO[/bold cyan]",
            subtitle="Guess the word before the drawing is complete",
            border_style="cyan",
            padding=(1, 4),
            width=PANEL_WIDTH,
        )
    )
    return Prompt.ask(
        "\nChoose an option",
        console=console,
        choices=list(MENU_OPTIONS),
        case_sensitive=False,
    )


def _play_until_done(new_game: Callable[[], Game]) -> None:
    """Play games until the player chooses to stop."""
    while True:
        play_game(new_game())
        if not Confirm.ask("\nPlay again?", console=console, default=True):
            return


def _feedback(result: GuessResult, letter: str) -> Text:
    """Return the colored message for a guess."""
    match result:
        case GuessResult.CORRECT:
            return Text(f"Yes! {letter} is in the word.", style="green")
        case GuessResult.WRONG:
            return Text(f"Sorry, {letter} is not in the word.", style="red")
        case GuessResult.ALREADY_GUESSED:
            return Text(f"You already guessed {letter}. No life lost.", style="yellow")
        case GuessResult.INVALID:
            return Text("Please enter a single letter from A to Z.", style="yellow")


def _show_board(game: Game, message: Text, color: str = "cyan") -> None:
    """Show the gallows and game details, with a message below.

    Args:
        game: The game to show.
        message: The text under the board.
        color: The border and title color.
    """
    details = Table.grid(padding=(0, 2))
    details.add_row("Word", Text(game.masked_word(), style="bold"))
    details.add_row()
    details.add_row("Guessed", _guessed_letters(game))
    details.add_row()
    details.add_row("Lives", _lives(game))

    board = Table.grid(padding=(0, 4))
    board.add_row(
        Text(gallows(game.mistakes, game.max_mistakes).strip("\n"), no_wrap=True),
        details,
    )
    console.clear()
    console.print(
        Panel(
            board,
            title=f"[bold {color}]HANGMAN PRO[/bold {color}]",
            border_style=color,
            padding=(1, 2),
            width=PANEL_WIDTH,
        )
    )
    console.print(message)


def _guessed_letters(game: Game) -> Text:
    """Return the guessed letters, green if correct and red if wrong."""
    letters = sorted(game.correct | game.wrong)
    if not letters:
        return Text("none yet", style="dim")
    return Text(" ").join(
        Text(letter, style="green" if letter in game.correct else "red")
        for letter in letters
    )


def _lives(game: Game) -> Text:
    """Return the lives left, in red when only one remains."""
    style = "bold red" if game.lives_left <= 1 else "green"
    return Text(f"{game.lives_left} of {game.max_mistakes}", style=style)


def _show_result(game: Game) -> None:
    """Show the final board with a victory or defeat message."""
    if game.status is Status.WON:
        color, headline = "green", "YOU WIN!"
    else:
        color, headline = "red", "GAME OVER"
    message = Text.assemble(
        (headline, f"bold {color}"), "  The word was ", (game.secret, "bold"), "."
    )
    _show_board(game, message, color)

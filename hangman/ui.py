"""Terminal interface: shows the game and reads the player's input."""

from collections.abc import Callable, Mapping

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from hangman.art import gallows
from hangman.config import (
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_DIFFICULTY,
    DIFFICULTIES,
    HINT_COST,
    Difficulty,
)
from hangman.engine import Game, GuessResult, Status
from hangman.scoring import calculate_score

NewGame = Callable[[Difficulty, str], Game]

PANEL_WIDTH = 64
MENU_OPTIONS = {"1": "Play", "q": "Quit"}
HINT_KEY = "?"

console = Console(highlight=False)


def run(new_game: NewGame) -> None:
    """Show the main menu until the player quits.

    Args:
        new_game: Creates a game for a difficulty and category.
    """
    while _choose("HANGMAN PRO", MENU_OPTIONS, default="1") != "q":
        _play_until_done(new_game)
    show_goodbye()


def play_game(game: Game, difficulty: Difficulty) -> None:
    """Run one game until it is won or lost.

    Args:
        game: The game to play.
        difficulty: The level used for scoring.
    """
    message = Text("Guess the word, one letter at a time.")
    while game.status is Status.IN_PROGRESS:
        _show_board(game, message)
        entry = console.input(
            f"\n[bold]Your guess[/bold] ({HINT_KEY} for a hint): "
        ).strip()
        if entry == HINT_KEY:
            message = _take_hint(game)
        else:
            message = _feedback(game.guess(entry), entry.upper())
    _show_result(game, calculate_score(game, difficulty))


def show_error(message: str) -> None:
    """Show an error message."""
    console.print(Text(f"Error: {message}", style="bold red"))


def show_goodbye() -> None:
    """Show a message when the player leaves."""
    console.print("\n[cyan]Thanks for playing. Goodbye![/cyan]")


def _choose(title: str, options: Mapping[str, str], default: str) -> str:
    """Show a menu and return the key of the chosen option.

    Args:
        title: The menu title.
        options: The label for each key the player can enter.
        default: The key used when the player only presses Enter.

    Returns:
        The chosen key.
    """
    menu = Table.grid(padding=(0, 2))
    for key, label in options.items():
        menu.add_row(Text(key.upper(), style="bold cyan"), label)
    console.clear()
    console.print(
        Panel(
            menu,
            title=f"[bold cyan]{title}[/bold cyan]",
            border_style="cyan",
            padding=(1, 4),
            width=PANEL_WIDTH,
        )
    )
    return Prompt.ask(
        "\nChoose an option",
        console=console,
        choices=list(options),
        default=default,
        case_sensitive=False,
    )


def _play_until_done(new_game: NewGame) -> None:
    """Ask for the game options, then play until the player chooses to stop."""
    difficulty = _choose_difficulty()
    category = _choose_category()
    while True:
        play_game(new_game(difficulty, category), difficulty)
        if not Confirm.ask("\nPlay again?", console=console, default=True):
            return


def _choose_difficulty() -> Difficulty:
    """Ask the player for a difficulty level."""
    labels = {key: _describe(level) for key, level in DIFFICULTIES.items()}
    return DIFFICULTIES[_choose_numbered("DIFFICULTY", labels, DEFAULT_DIFFICULTY)]


def _choose_category() -> str:
    """Ask the player for a word category."""
    labels = {name: name.capitalize() for name in CATEGORIES}
    return _choose_numbered("CATEGORY", labels, DEFAULT_CATEGORY)


def _choose_numbered(title: str, labels: Mapping[str, str], default: str) -> str:
    """Show options numbered from 1 and return the name of the chosen one."""
    names = {str(number): name for number, name in enumerate(labels, start=1)}
    options = {number: labels[name] for number, name in names.items()}
    default_number = next(n for n, name in names.items() if name == default)
    return names[_choose(title, options, default_number)]


def _describe(level: Difficulty) -> str:
    """Return a difficulty's name and rules as one line."""
    length = (
        f"{level.min_length}+"
        if level.max_length is None
        else f"{level.min_length}-{level.max_length}"
    )
    return f"{level.name:<8}{length} letters, {level.max_mistakes} lives"


def _take_hint(game: Game) -> Text:
    """Use a hint if one is allowed and return the message to show."""
    if game.can_use_hint:
        letter = game.use_hint()
        return Text(f"Hint: {letter} is in the word. -{HINT_COST} points.", "magenta")
    if game.hints_left > 0:
        return Text("No hint for the last letter. You can do it!", "yellow")
    return Text("You have no hints left.", "yellow")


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
    details.add_row("Hints", f"{game.hints_left} of {game.max_hints}")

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


def _show_result(game: Game, score: int) -> None:
    """Show the final board with a victory or defeat message and the score."""
    if game.status is Status.WON:
        color, headline = "green", "YOU WIN!"
    else:
        color, headline = "red", "GAME OVER"
    message = Text.assemble(
        (headline, f"bold {color}"), "  The word was ", (game.secret, "bold"), "."
    )
    message.append(f"\nScore: {score} points")
    _show_board(game, message, color)

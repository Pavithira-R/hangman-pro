"""Terminal interface: shows the game and reads the player's input."""

from collections.abc import Callable, Mapping

from rich.console import Console, RenderableType
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from hangman.art import gallows
from hangman.config import (
    CATEGORIES,
    DIFFICULTIES,
    HINT_COST,
    MAX_NAME_LENGTH,
    Difficulty,
)
from hangman.engine import Game, GuessResult, Status
from hangman.scoring import calculate_score
from hangman.storage import LeaderboardEntry, Settings, Storage

NewGame = Callable[[Difficulty, str], Game]

PANEL_WIDTH = 64
DEFAULT_NAME = "Player"
MENU_OPTIONS = {
    "1": "Play",
    "2": "Statistics",
    "3": "Leaderboard",
    "4": "Settings",
    "q": "Quit",
}
HINT_KEY = "?"

console = Console(highlight=False)


def run(
    new_game: NewGame, storage: Storage, start: tuple[str, str] | None = None
) -> None:
    """Show the main menu until the player quits.

    Args:
        new_game: Creates a game for a difficulty and category.
        storage: Where results and settings are saved.
        start: Difficulty and category keys of a game to play before the menu.
    """
    if start:
        _play_until_done(new_game, storage, *start)
    while True:
        match _choose("HANGMAN PRO", MENU_OPTIONS, default="1"):
            case "1":
                settings = storage.load_settings()
                difficulty = _choose_difficulty(settings.difficulty)
                category = _choose_category(settings.category)
                _play_until_done(new_game, storage, difficulty, category)
            case "2":
                _show_statistics(storage)
            case "3":
                _show_leaderboard(storage)
            case "4":
                _edit_settings(storage)
            case _:
                show_goodbye()
                return


def play_game(game: Game, difficulty: Difficulty) -> int:
    """Run one game until it is won or lost.

    Args:
        game: The game to play.
        difficulty: The level used for scoring.

    Returns:
        The score.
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
    score = calculate_score(game, difficulty)
    _show_result(game, score)
    return score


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
        menu.add_row(Text(key.upper(), style="bold cyan"), Text(label))
    _show_screen(title, menu)
    return Prompt.ask(
        "\nChoose an option",
        console=console,
        choices=list(options),
        default=default,
        case_sensitive=False,
    )


def _show_screen(title: str, content: RenderableType) -> None:
    """Clear the terminal and show the content in a titled panel."""
    console.clear()
    console.print(
        Panel(
            content,
            title=f"[bold cyan]{title}[/bold cyan]",
            border_style="cyan",
            padding=(1, 4),
            width=PANEL_WIDTH,
        )
    )


def _play_until_done(
    new_game: NewGame, storage: Storage, difficulty: str, category: str
) -> None:
    """Play and save games until the player chooses to stop."""
    level = DIFFICULTIES[difficulty]
    while True:
        game = new_game(level, category)
        score = play_game(game, level)
        _save_result(storage, game, score, difficulty)
        if not Confirm.ask("\nPlay again?", console=console, default=True):
            return


def _save_result(storage: Storage, game: Game, score: int, difficulty: str) -> None:
    """Update the statistics, and the leaderboard if the score is high enough."""
    stats = storage.load_stats()
    stats.record(won=game.status is Status.WON)
    storage.save_stats(stats)

    if not storage.is_high_score(score):
        return
    console.print("[bold yellow]You made the leaderboard![/bold yellow]")
    settings = storage.load_settings()
    if not settings.player_name:
        settings.player_name = _ask_name(DEFAULT_NAME)
        storage.save_settings(settings)
    storage.add_score(LeaderboardEntry(settings.player_name, score, difficulty))


def _show_statistics(storage: Storage) -> None:
    """Show the player's results."""
    stats = storage.load_stats()
    table = Table.grid(padding=(0, 4))
    table.add_row("Games played", str(stats.played))
    table.add_row("Wins", str(stats.wins))
    table.add_row("Win rate", f"{stats.win_rate:.0%}")
    table.add_row("Current streak", str(stats.current_streak))
    table.add_row("Best streak", str(stats.best_streak))
    _show_screen("STATISTICS", table)
    _wait_for_enter()


def _show_leaderboard(storage: Storage) -> None:
    """Show the highest scores."""
    entries = storage.load_leaderboard()
    if entries:
        table = Table("#", "Name", "Score", "Level", box=None, padding=(0, 2))
        for rank, entry in enumerate(entries, start=1):
            level = DIFFICULTIES[entry.difficulty].name
            table.add_row(str(rank), Text(entry.name), str(entry.score), level)
        _show_screen("LEADERBOARD", table)
    else:
        _show_screen("LEADERBOARD", "No scores yet. Win a game to be the first!")
    _wait_for_enter()


def _edit_settings(storage: Storage) -> None:
    """Let the player change and save settings until they go back."""
    settings = storage.load_settings()
    while (choice := _choose("SETTINGS", _settings_menu(settings), default="b")) != "b":
        match choice:
            case "1":
                settings.player_name = _ask_name(settings.player_name or DEFAULT_NAME)
            case "2":
                settings.difficulty = _choose_difficulty(settings.difficulty)
            case "3":
                settings.category = _choose_category(settings.category)
        storage.save_settings(settings)


def _settings_menu(settings: Settings) -> dict[str, str]:
    """Return the settings menu options with their current values."""
    return {
        "1": f"Name:       {settings.player_name or 'not set'}",
        "2": f"Difficulty: {DIFFICULTIES[settings.difficulty].name}",
        "3": f"Category:   {settings.category.capitalize()}",
        "b": "Back",
    }


def _ask_name(default: str) -> str:
    """Ask for the player's name, using the default if it is left empty."""
    console.print(Text(f"\nYour name (Enter for {default}): "), end="")
    return console.input().strip()[:MAX_NAME_LENGTH].strip() or default


def _wait_for_enter() -> None:
    """Wait until the player presses Enter."""
    console.input("\nPress Enter to go back ")


def _choose_difficulty(default: str) -> str:
    """Ask for a difficulty level and return its key."""
    labels = {key: _describe(level) for key, level in DIFFICULTIES.items()}
    return _choose_numbered("DIFFICULTY", labels, default)


def _choose_category(default: str) -> str:
    """Ask for a word category and return its key."""
    labels = {name: name.capitalize() for name in CATEGORIES}
    return _choose_numbered("CATEGORY", labels, default)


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

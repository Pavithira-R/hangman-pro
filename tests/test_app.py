"""Tests that play the game through the terminal interface."""

from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

from hangman import cli
from hangman.config import Difficulty
from hangman.storage import LeaderboardEntry, Settings, Stats, Storage
from hangman.words import WordListError

TypeInputs = Callable[[Iterable[str]], None]


@pytest.fixture(autouse=True)
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Storage:
    """Save to a temporary folder, with the player name already set."""
    monkeypatch.setattr(cli, "USER_DATA_DIR", tmp_path)
    storage = Storage(tmp_path)
    storage.save_settings(Settings(player_name="Sam"))
    return storage


@pytest.fixture
def type_inputs(monkeypatch: pytest.MonkeyPatch) -> TypeInputs:
    """Fix the secret word as PYTHON and return a function that sets the input.

    Input ends with Ctrl+C when the given entries run out.
    """

    def set_inputs(entries: Iterable[str]) -> None:
        remaining = iter(entries)

        def fake_input(*_: object) -> str:
            try:
                return next(remaining)
            except StopIteration:
                raise KeyboardInterrupt from None

        monkeypatch.setattr("builtins.input", fake_input)

    monkeypatch.setattr(cli, "choose_word", lambda *_: "PYTHON")
    return set_inputs


def test_win(type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]) -> None:
    """A full game can be won, with feedback for each kind of input."""
    type_inputs(["1", "", "", "p", "P", "z", "12", "[/x]", " y ", *"thon", "n", "q"])
    assert cli.main([]) == 0
    output = capsys.readouterr().out
    assert "Yes! P is in the word." in output
    assert "You already guessed P." in output
    assert "Sorry, Z is not in the word." in output
    assert "Please enter a single letter" in output
    assert "YOU WIN!" in output


def test_loss_reveals_word(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """Six wrong guesses lose the game and reveal the word."""
    type_inputs(["1", "", "", *"abcdef", "n", "q"])
    assert cli.main([]) == 0
    output = capsys.readouterr().out
    assert "GAME OVER" in output
    assert "The word was PYTHON." in output


def test_play_again(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pressing Enter after a game starts a new one."""
    type_inputs(["1", "", "", *"python", "", *"abcdef", "n", "q"])
    assert cli.main([]) == 0
    output = capsys.readouterr().out
    assert output.index("YOU WIN!") < output.index("GAME OVER")


def test_menu_rejects_unknown_option_and_accepts_uppercase(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """The menu asks again after a bad choice and ignores letter case."""
    type_inputs(["x", "Q"])
    assert cli.main([]) == 0
    output = capsys.readouterr().out
    assert "Please select one of the available options" in output
    assert output.count("Goodbye!") == 1


@pytest.mark.parametrize("entries", [[], ["1", "", "", "p"], ["1", "", "", *"python"]])
def test_ctrl_c_exits_cleanly(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str], entries: list[str]
) -> None:
    """Ctrl+C in the menu, a game or the play-again prompt says goodbye."""
    type_inputs(entries)
    assert cli.main([]) == 0
    assert "Goodbye!" in capsys.readouterr().out


def test_hints_and_score(
    type_inputs: TypeInputs,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Two hints are allowed, each lowering the score."""
    monkeypatch.setattr("hangman.engine.random.choice", lambda letters: letters[0])
    type_inputs(["1", "", "", "?", "?", "?", *"opty", "n", "q"])
    assert cli.main([]) == 0
    output = capsys.readouterr().out
    assert "Hint: H is in the word. -30 points." in output
    assert "Hint: N is in the word. -30 points." in output
    assert "You have no hints left." in output
    assert "Score: 300 points" in output


def test_no_hint_for_last_letter(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """The last letter must be guessed."""
    type_inputs(["1", "", "", *"pytho", "?"])
    assert cli.main([]) == 0
    assert "No hint for the last letter." in capsys.readouterr().out


def test_chosen_difficulty_and_category_are_used(
    type_inputs: TypeInputs,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The game uses the player's choices, also when playing again."""
    used = []

    def record(words: list[str], difficulty: Difficulty) -> str:
        used.append(("TIGER" in words and "TABLE" not in words, difficulty.name))
        return "CROCODILE"

    type_inputs(["1", "3", "2", *"abfghk", "y"])
    monkeypatch.setattr(cli, "choose_word", record)
    assert cli.main([]) == 0
    assert used == [(True, "Hard"), (True, "Hard")]
    assert "5 of 5" in capsys.readouterr().out


def test_word_list_error(
    type_inputs: TypeInputs,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A word list problem shows a message and exits with code 1."""

    def fail(*_: object) -> list[str]:
        raise WordListError("no words")

    type_inputs(["1", "", ""])
    monkeypatch.setattr(cli, "load_words", fail)
    assert cli.main([]) == 1
    assert "Error: no words" in capsys.readouterr().out


def test_results_are_saved_and_shown(
    type_inputs: TypeInputs, storage: Storage, capsys: pytest.CaptureFixture[str]
) -> None:
    """A win and a loss appear in the statistics and leaderboard."""
    type_inputs(["1", "", "", *"python", "y", *"abcdef", "n", "2", "", "3", "", "q"])
    assert cli.main([]) == 0
    assert storage.load_stats() == Stats(played=2, wins=1, best_streak=1)
    assert storage.load_leaderboard() == [LeaderboardEntry("Sam", 360, "medium")]
    output = capsys.readouterr().out
    assert output.count("You made the leaderboard!") == 1
    assert "50%" in output
    assert "Sam" in output


def test_first_high_score_asks_for_name(
    type_inputs: TypeInputs, storage: Storage
) -> None:
    """The name is asked once and remembered, even with unusual characters."""
    storage.save_settings(Settings())
    type_inputs(["1", "", "", *"python", " [/b] ", "y", *"python", "n", "3", "", "4"])
    assert cli.main([]) == 0
    assert [entry.name for entry in storage.load_leaderboard()] == ["[/b]", "[/b]"]


def test_empty_leaderboard(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """The leaderboard explains itself before the first win."""
    type_inputs(["3", "", "q"])
    assert cli.main([]) == 0
    assert "No scores yet." in capsys.readouterr().out


def test_settings_are_saved(type_inputs: TypeInputs, storage: Storage) -> None:
    """Changed settings are kept, and long names are shortened."""
    type_inputs(["4", "1", "A" * 30, "2", "3", "3", "2", "1", "", "b", "q"])
    assert cli.main([]) == 0
    assert storage.load_settings() == Settings("A" * 20, "hard", "animals")


@pytest.mark.parametrize(
    ("args", "lives"), [(["--difficulty", "EASY"], 8), (["--category", "animals"], 5)]
)
def test_options_start_a_game(
    type_inputs: TypeInputs,
    storage: Storage,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    lives: int,
) -> None:
    """A game starts without menus, using saved settings for missing options."""
    storage.save_settings(Settings("Sam", difficulty="hard"))
    type_inputs([])
    assert cli.main(args) == 0
    output = capsys.readouterr().out
    assert f"{lives} of {lives}" in output
    assert "Statistics" not in output


def test_unknown_option_value_is_rejected(capsys: pytest.CaptureFixture[str]) -> None:
    """A bad value explains the valid choices."""
    with pytest.raises(SystemExit):
        cli.main(["--difficulty", "extreme"])
    assert "medium" in capsys.readouterr().err


def test_problems_are_logged_to_file(
    type_inputs: TypeInputs, tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    """A damaged save file is noted in the log and not on the screen."""
    (tmp_path / "stats.json").write_text("{broken", encoding="utf-8")
    type_inputs(["2", "", "q"])
    assert cli.main([]) == 0
    assert "Could not read" in (tmp_path / "hangman.log").read_text(encoding="utf-8")
    output = capfd.readouterr()
    assert "Could not read" not in output.out + output.err


def test_game_runs_without_log_file(
    type_inputs: TypeInputs, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The game still works if the log file cannot be opened."""
    monkeypatch.setattr(cli, "USER_DATA_DIR", tmp_path / "missing")
    type_inputs(["q"])
    assert cli.main([]) == 0

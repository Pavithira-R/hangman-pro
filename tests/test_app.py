"""Tests that play the game through the terminal interface."""

from collections.abc import Callable, Iterable

import pytest

from hangman import cli
from hangman.config import Difficulty
from hangman.words import WordListError

TypeInputs = Callable[[Iterable[str]], None]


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
    assert cli.main() == 0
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
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert "GAME OVER" in output
    assert "The word was PYTHON." in output


def test_play_again(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pressing Enter after a game starts a new one."""
    type_inputs(["1", "", "", *"python", "", *"abcdef", "n", "q"])
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert output.index("YOU WIN!") < output.index("GAME OVER")


def test_menu_rejects_unknown_option_and_accepts_uppercase(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """The menu asks again after a bad choice and ignores letter case."""
    type_inputs(["x", "Q"])
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert "Please select one of the available options" in output
    assert output.count("Goodbye!") == 1


@pytest.mark.parametrize("entries", [[], ["1", "", "", "p"], ["1", "", "", *"python"]])
def test_ctrl_c_exits_cleanly(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str], entries: list[str]
) -> None:
    """Ctrl+C in the menu, a game or the play-again prompt says goodbye."""
    type_inputs(entries)
    assert cli.main() == 0
    assert "Goodbye!" in capsys.readouterr().out


def test_hints_and_score(
    type_inputs: TypeInputs,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Two hints are allowed, each lowering the score."""
    monkeypatch.setattr("hangman.engine.random.choice", lambda letters: letters[0])
    type_inputs(["1", "", "", "?", "?", "?", *"opty", "n", "q"])
    assert cli.main() == 0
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
    assert cli.main() == 0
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
    assert cli.main() == 0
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
    assert cli.main() == 1
    assert "Error: no words" in capsys.readouterr().out

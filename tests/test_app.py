"""Tests that play the game through the terminal interface."""

from collections.abc import Callable, Iterable

import pytest

from hangman import cli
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
    type_inputs(["p", "P", "z", "12", "[/x]", " y ", "t", "h", "o", "n"])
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
    type_inputs("abcdef")
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert "GAME OVER" in output
    assert "The word was PYTHON." in output


def test_ctrl_c_exits_cleanly(
    type_inputs: TypeInputs, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ctrl+C says goodbye instead of crashing."""
    type_inputs([])
    assert cli.main() == 0
    assert "Goodbye!" in capsys.readouterr().out


def test_word_list_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A word list problem shows a message and exits with code 1."""

    def fail() -> list[str]:
        raise WordListError("no words")

    monkeypatch.setattr(cli, "load_words", fail)
    assert cli.main() == 1
    assert "Error: no words" in capsys.readouterr().out

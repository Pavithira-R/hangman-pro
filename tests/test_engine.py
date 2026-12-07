"""Tests for the game engine."""

import pytest

from hangman.engine import Game, GuessResult, HintUnavailableError, Status


def guess_all(game: Game, letters: str) -> None:
    """Guess each letter in turn."""
    for letter in letters:
        game.guess(letter)


def test_new_game_starts_hidden_with_six_lives(game: Game) -> None:
    """A new game hides every letter and follows the default rules."""
    assert game.masked_word() == "_ _ _ _ _ _"
    assert game.lives_left == 6
    assert game.status is Status.IN_PROGRESS


def test_correct_letter(game: Game) -> None:
    """A correct letter is recorded and costs nothing."""
    assert game.guess("P") is GuessResult.CORRECT
    assert game.correct == {"P"}
    assert game.mistakes == 0


def test_wrong_letter(game: Game) -> None:
    """A wrong letter costs one life."""
    assert game.guess("Z") is GuessResult.WRONG
    assert game.wrong == {"Z"}
    assert game.mistakes == 1
    assert game.lives_left == 5


@pytest.mark.parametrize("letter", ["P", "Z"])
def test_repeated_letter_has_no_penalty(game: Game, letter: str) -> None:
    """Repeating a correct or wrong letter, in any case, changes nothing."""
    game.guess(letter)
    before = (set(game.correct), set(game.wrong))
    assert game.guess(letter) is GuessResult.ALREADY_GUESSED
    assert game.guess(letter.lower()) is GuessResult.ALREADY_GUESSED
    assert (game.correct, game.wrong) == before


def test_lowercase_input_and_secret() -> None:
    """Letter case never matters."""
    game = Game("python")
    assert game.guess("p") is GuessResult.CORRECT
    assert game.correct == {"P"}


@pytest.mark.parametrize("text", ["", " ", "1", "!", "ab", "é"])
def test_invalid_input(game: Game, text: str) -> None:
    """Anything except a single A-Z letter is rejected without penalty."""
    assert game.guess(text) is GuessResult.INVALID
    assert not game.correct
    assert not game.wrong


def test_masked_word(game: Game) -> None:
    """Only guessed letters are shown."""
    guess_all(game, "PHN")
    assert game.masked_word() == "P _ _ H _ N"


def test_repeated_letters_in_word_are_revealed_together() -> None:
    """One guess reveals every copy of the letter."""
    game = Game("BANANA")
    game.guess("A")
    assert game.masked_word() == "_ A _ A _ A"


def test_win(game: Game) -> None:
    """Guessing every letter wins."""
    guess_all(game, "PYTHON")
    assert game.status is Status.WON


@pytest.mark.parametrize(
    ("letters", "status"),
    [("ABCDE", Status.IN_PROGRESS), ("ABCDEF", Status.LOST)],
)
def test_loss_on_last_mistake(game: Game, letters: str, status: Status) -> None:
    """The sixth wrong guess, and not the fifth, loses the game."""
    guess_all(game, letters)
    assert game.status is status


@pytest.mark.parametrize("letters", ["PYTHON", "ABCDEF"])
def test_guess_after_game_over_is_rejected(game: Game, letters: str) -> None:
    """A finished game no longer changes."""
    guess_all(game, letters)
    before = (set(game.correct), set(game.wrong))
    assert game.guess("Z") is GuessResult.INVALID
    assert (game.correct, game.wrong) == before


def test_hint_reveals_one_letter(game: Game) -> None:
    """A hint reveals one hidden letter and costs no life."""
    game.guess("P")
    letter = game.use_hint()
    assert letter in "YTHON"
    assert game.correct == {"P", letter}
    assert game.hints_used == 1
    assert game.mistakes == 0


def test_hint_limit(game: Game) -> None:
    """Only two hints are allowed per game."""
    game.use_hint()
    game.use_hint()
    with pytest.raises(HintUnavailableError):
        game.use_hint()
    assert game.hints_used == 2


@pytest.mark.parametrize("letters", ["PYTHO", "PYTHON", "ABCDEF"])
def test_hint_refused_on_last_letter_or_after_game_over(
    game: Game, letters: str
) -> None:
    """A hint can neither win the game nor change a finished one."""
    guess_all(game, letters)
    assert not game.can_use_hint
    with pytest.raises(HintUnavailableError):
        game.use_hint()


@pytest.mark.parametrize("secret", ["", "TWO WORDS", "ABC1", "CAFÉ"])
def test_invalid_secret(secret: str) -> None:
    """The secret word must contain only A-Z."""
    with pytest.raises(ValueError, match="secret word"):
        Game(secret)


def test_invalid_max_mistakes() -> None:
    """A game needs at least one life."""
    with pytest.raises(ValueError, match="max_mistakes"):
        Game("PYTHON", max_mistakes=0)

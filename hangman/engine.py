"""Game rules and state.

This module never prints or reads input, so any front end can reuse it.
"""

import random
from dataclasses import dataclass, field
from enum import Enum, auto

from hangman.config import DEFAULT_MAX_MISTAKES, MAX_HINTS


class GuessResult(Enum):
    """Outcome of a single guess."""

    CORRECT = auto()
    WRONG = auto()
    ALREADY_GUESSED = auto()
    INVALID = auto()


class Status(Enum):
    """Current state of a game."""

    IN_PROGRESS = auto()
    WON = auto()
    LOST = auto()


class HintUnavailableError(Exception):
    """Raised when a hint is requested but not allowed."""


@dataclass
class Game:
    """One round of Hangman.

    Attributes:
        secret: The word to guess, stored in uppercase.
        max_mistakes: Number of wrong guesses that loses the game.
        max_hints: Number of hints allowed in the game.
        correct: Letters revealed by guesses or hints.
        wrong: Guessed letters that are not in the word.
        hints_used: Number of hints taken so far.
    """

    secret: str
    max_mistakes: int = DEFAULT_MAX_MISTAKES
    max_hints: int = MAX_HINTS
    correct: set[str] = field(default_factory=set)
    wrong: set[str] = field(default_factory=set)
    hints_used: int = 0

    def __post_init__(self) -> None:
        """Validate the settings and normalize the secret word.

        Raises:
            ValueError: If the word is not made of the letters A-Z, or
                max_mistakes is below 1.
        """
        if not (self.secret.isascii() and self.secret.isalpha()):
            raise ValueError("The secret word must contain only the letters A-Z.")
        if self.max_mistakes < 1:
            raise ValueError("max_mistakes must be at least 1.")
        self.secret = self.secret.upper()

    @property
    def mistakes(self) -> int:
        """Number of wrong guesses so far."""
        return len(self.wrong)

    @property
    def lives_left(self) -> int:
        """Number of wrong guesses remaining before the game is lost."""
        return self.max_mistakes - self.mistakes

    @property
    def status(self) -> Status:
        """Whether the game is in progress, won or lost."""
        if self.lives_left <= 0:
            return Status.LOST
        if not self._hidden_letters():
            return Status.WON
        return Status.IN_PROGRESS

    @property
    def hints_left(self) -> int:
        """Number of hints not used yet."""
        return self.max_hints - self.hints_used

    @property
    def can_use_hint(self) -> bool:
        """Whether a hint is allowed right now.

        The last hidden letter is never revealed, so a hint cannot win the game.
        """
        return (
            self.status is Status.IN_PROGRESS
            and self.hints_left > 0
            and len(self._hidden_letters()) > 1
        )

    def guess(self, letter: str) -> GuessResult:
        """Process one guess.

        Args:
            letter: The guessed letter, in either case.

        Returns:
            The outcome. Bad input, or any guess after the game has ended, is
            INVALID and changes nothing.
        """
        if self.status is not Status.IN_PROGRESS:
            return GuessResult.INVALID
        if len(letter) != 1 or not (letter.isascii() and letter.isalpha()):
            return GuessResult.INVALID

        letter = letter.upper()
        if letter in self.correct | self.wrong:
            return GuessResult.ALREADY_GUESSED
        if letter in self.secret:
            self.correct.add(letter)
            return GuessResult.CORRECT
        self.wrong.add(letter)
        return GuessResult.WRONG

    def use_hint(self) -> str:
        """Reveal one random hidden letter.

        Returns:
            The revealed letter.

        Raises:
            HintUnavailableError: If no hint is allowed right now.
        """
        if not self.can_use_hint:
            raise HintUnavailableError("No hint is available.")
        letter = random.choice(sorted(self._hidden_letters()))
        self.correct.add(letter)
        self.hints_used += 1
        return letter

    def masked_word(self) -> str:
        """Return the word with hidden letters as underscores, e.g. ``P _ T``."""
        return " ".join(c if c in self.correct else "_" for c in self.secret)

    def _hidden_letters(self) -> set[str]:
        """Return the letters of the word not yet revealed."""
        return set(self.secret) - self.correct

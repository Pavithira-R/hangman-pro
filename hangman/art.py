"""ASCII gallows art."""

GALLOWS = (
    r"""
  +---+
  |   |
      |
      |
      |
      |
=========""",
    r"""
  +---+
  |   |
  O   |
      |
      |
      |
=========""",
    r"""
  +---+
  |   |
  O   |
  |   |
      |
      |
=========""",
    r"""
  +---+
  |   |
  O   |
 /|   |
      |
      |
=========""",
    r"""
  +---+
  |   |
  O   |
 /|\  |
      |
      |
=========""",
    r"""
  +---+
  |   |
  O   |
 /|\  |
 /    |
      |
=========""",
    r"""
  +---+
  |   |
  O   |
 /|\  |
 / \  |
      |
=========""",
)


def gallows(mistakes: int, max_mistakes: int) -> str:
    """Return the gallows drawing for the number of mistakes.

    Games with more or fewer than 6 lives are scaled to the 7 drawings, so a
    lost game always shows the full figure.

    Args:
        mistakes: Wrong guesses so far, from 0 to max_mistakes.
        max_mistakes: Number of wrong guesses that loses the game.

    Returns:
        The drawing as multi-line text.
    """
    last_stage = len(GALLOWS) - 1
    return GALLOWS[round(mistakes * last_stage / max_mistakes)]

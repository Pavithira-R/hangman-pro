# Hangman Pro

[![CI](https://github.com/Pavithira-R/hangman-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/Pavithira-R/hangman-pro/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)

A terminal Hangman game built with Python and Rich, with difficulty levels,
word categories, hints, scoring and saved statistics.

![Gameplay](docs/screenshots/gameplay.svg)

## Features

- Three difficulty levels and five word categories
- ASCII gallows that updates with each wrong guess
- No penalty for repeated letters or invalid input
- Two hints per game, at a point cost
- Saved statistics, win streaks and a top-10 leaderboard
- Settings for your name, default difficulty and default category
- Command-line options to jump straight into a game

## Installation

You need Python 3.11 or newer.

```bash
git clone https://github.com/Pavithira-R/hangman-pro.git
cd hangman-pro
python -m venv .venv
```

Activate the virtual environment:

```bash
.venv\Scripts\activate         # Windows
source .venv/bin/activate      # macOS and Linux
```

Then install the dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```bash
python hangman.py
```

To start a game right away:

```bash
python hangman.py --difficulty hard --category animals
```

| Option | Values |
|---|---|
| `--difficulty` | `easy`, `medium`, `hard` |
| `--category` | `general`, `animals`, `countries`, `technology`, `programming` |
| `--version` | Shows the version |
| `--help` | Shows all options |

## How to play

Guess the hidden word one letter at a time. Each wrong letter costs a life, and
the game ends when you have none left. Type `?` for a hint, or press Ctrl+C to
quit.

| Level | Word length | Lives | Multiplier |
|---|---|---|---|
| Easy | 4–6 letters | 8 | 1.0 |
| Medium (default) | 6–8 letters | 6 | 1.5 |
| Hard | 9+ letters | 5 | 2.0 |

### Scoring

```text
(100 + 10 × unique letters) × multiplier + 20 × lives left − 30 × hints used
```

Winning on Medium with the word PYTHON, 4 lives left and no hints scores
(100 + 60) × 1.5 + 80 = **320 points**. A loss scores 0.

## Screenshots

| Win | Loss |
|---|---|
| ![Win](docs/screenshots/win.svg) | ![Loss](docs/screenshots/loss.svg) |

| Menu | Statistics |
|---|---|
| ![Menu](docs/screenshots/menu.svg) | ![Statistics](docs/screenshots/statistics.svg) |

## Project structure

```text
hangman-pro/
├── hangman.py          # Entry point
├── hangman/
│   ├── cli.py          # Command-line options and startup
│   ├── ui.py           # Rich interface: menus, board, screens
│   ├── engine.py       # Game rules and state
│   ├── scoring.py      # Score calculation
│   ├── words.py        # Word loading and filtering
│   ├── art.py          # ASCII gallows
│   ├── storage.py      # Saved stats, leaderboard and settings
│   └── config.py       # Difficulty levels and constants
├── data/               # Word lists
├── docs/screenshots/   # README images
└── tests/              # Unit and full-game tests
```

## Design decisions

- **The game engine does no input or output.** It can be tested without a
  terminal, and a web version could reuse it unchanged.
- **Data is saved as JSON.** The files are small and easy to read, and need no
  database. A damaged file never stops the game.
- **Difficulty levels are data, not code.** Adding a level takes one line in
  `config.py`.

## Development

```bash
pip install -r requirements-dev.txt

ruff check .            # Lint
ruff format .           # Format
mypy hangman tests      # Check types
pytest --cov=hangman    # Run tests with coverage
```

GitHub Actions runs these checks on every push with Python 3.11 and 3.12.

**Built with:** Python, Rich, pytest, Ruff, mypy and GitHub Actions.

## Future improvements

- Web version that reuses the game engine
- Two-player mode
- Online leaderboard

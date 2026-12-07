"""Tests for saved statistics, leaderboard and settings."""

from pathlib import Path

import pytest

from hangman.storage import LeaderboardEntry, Settings, Stats, Storage


@pytest.fixture
def storage(tmp_path: Path) -> Storage:
    """Return storage in a temporary folder."""
    return Storage(tmp_path)


def test_missing_files_give_defaults(storage: Storage) -> None:
    """A new player starts with empty data."""
    assert storage.load_stats() == Stats()
    assert storage.load_leaderboard() == []
    assert storage.load_settings() == Settings()


@pytest.mark.parametrize(
    "content",
    ["", "{broken", "null", "5", "[1]", '{"x": 1}', '{"played": "a"}', '{"wins": -1}'],
)
def test_damaged_files_give_defaults(
    storage: Storage, tmp_path: Path, content: str
) -> None:
    """Damaged files never crash the game."""
    for name in ("stats", "leaderboard", "settings"):
        (tmp_path / f"{name}.json").write_text(content, encoding="utf-8")
    assert storage.load_stats() == Stats()
    assert storage.load_leaderboard() == []
    assert storage.load_settings() == Settings()


def test_save_and_load(tmp_path: Path) -> None:
    """Saved data is the same after a restart, also in a new folder."""
    folder = tmp_path / "new"
    stats = Stats(played=5, wins=3, current_streak=1, best_streak=2)
    settings = Settings("Zoë", "hard", "animals")
    entry = LeaderboardEntry("Zoë", 300, "hard")
    storage = Storage(folder)
    storage.save_stats(stats)
    storage.save_settings(settings)
    storage.add_score(entry)

    restarted = Storage(folder)
    assert restarted.load_stats() == stats
    assert restarted.load_settings() == settings
    assert restarted.load_leaderboard() == [entry]


def test_failed_save_does_not_crash(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A save that fails is only logged."""
    blocker = tmp_path / "file"
    blocker.touch()
    Storage(blocker).save_stats(Stats())
    assert "Could not save" in caplog.text


def test_invalid_settings_use_defaults(storage: Storage) -> None:
    """Unknown options are replaced and valid ones are kept."""
    storage.save_settings(Settings("Sam", "impossible", "animals"))
    assert storage.load_settings() == Settings("Sam", category="animals")


def test_stats_record_streaks() -> None:
    """A loss ends the current streak but not the best one."""
    stats = Stats()
    for won in (True, True, False, True):
        stats.record(won)
    assert stats == Stats(played=4, wins=3, current_streak=1, best_streak=2)
    assert stats.win_rate == 0.75


def test_win_rate_without_games() -> None:
    """The win rate is 0 before the first game."""
    assert Stats().win_rate == 0


def test_leaderboard_keeps_top_ten_in_order(storage: Storage) -> None:
    """Only the ten highest scores are kept, highest first."""
    for score in (50, 120, 10, 90, 70, 110, 30, 100, 20, 80, 60, 40):
        storage.add_score(LeaderboardEntry("Sam", score, "easy"))
    scores = [entry.score for entry in storage.load_leaderboard()]
    assert scores == [120, 110, 100, 90, 80, 70, 60, 50, 40, 30]
    assert storage.is_high_score(31)
    assert not storage.is_high_score(30)


def test_zero_is_never_a_high_score(storage: Storage) -> None:
    """A lost game does not enter an empty leaderboard."""
    assert storage.is_high_score(1)
    assert not storage.is_high_score(0)

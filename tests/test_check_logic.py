import pytest

from app.collectors import classify_backup_age, classify_percent


@pytest.mark.parametrize(
    "pct, expected",
    [(0, "ok"), (69.9, "ok"), (70, "warn"), (89.9, "warn"), (90, "fail"), (100, "fail")],
)
def test_classify_percent(pct, expected):
    assert classify_percent(pct) == expected


@pytest.mark.parametrize(
    "hours, expected",
    [(1, "ok"), (25.9, "ok"), (26, "warn"), (47.9, "warn"), (48, "fail"), (200, "fail")],
)
def test_classify_backup_age(hours, expected):
    assert classify_backup_age(hours) == expected

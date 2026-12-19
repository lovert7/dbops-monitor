import subprocess
from collections import namedtuple
from unittest.mock import MagicMock, patch

from app import collectors

DiskUsage = namedtuple("DiskUsage", "total used free")


def test_disk_usage_warn(db):
    with patch("app.collectors.shutil.disk_usage", return_value=DiskUsage(100, 80, 20)):
        [row] = collectors.check_disk_usage(db)
    assert row.status == "warn"
    assert row.value == 80.0


def test_disk_usage_fail(db):
    with patch("app.collectors.shutil.disk_usage", return_value=DiskUsage(100, 95, 5)):
        [row] = collectors.check_disk_usage(db)
    assert row.status == "fail"


def test_db_service_ok(db):
    completed = MagicMock(returncode=0, stdout="accepting connections", stderr="")
    with patch("app.collectors.subprocess.run", return_value=completed) as run:
        [row] = collectors.check_db_service(db)
    run.assert_called_once()
    assert row.status == "ok"


def test_db_service_command_missing(db):
    with patch("app.collectors.subprocess.run", side_effect=FileNotFoundError):
        [row] = collectors.check_db_service(db)
    assert row.status == "warn"


def test_db_service_timeout(db):
    err = subprocess.TimeoutExpired(cmd="pg_isready", timeout=10)
    with patch("app.collectors.subprocess.run", side_effect=err):
        [row] = collectors.check_db_service(db)
    assert row.status == "fail"

from datetime import datetime, timezone

from sqlalchemy import func, select

from app.models import BackupRun, CheckResult


def _add_result(db, name="database", target="primary", status="ok", value=1.0):
    db.add(CheckResult(name=name, target=target, status=status,
                       severity="info", value=value, message="test"))
    db.commit()


def test_health_empty(client):
    body = client.get("/health").json()
    assert body["status"] == "unknown"
    assert body["checks"] == {}
    assert "pool" in body


def test_health_reports_worst_status(client, db):
    _add_result(db, "database", "primary", "ok")
    _add_result(db, "disk", ".", "fail")
    body = client.get("/health").json()
    assert body["status"] == "fail"
    assert body["checks"] == {"database:primary": "ok", "disk:.": "fail"}


def test_connections_endpoint(client, db):
    _add_result(db, "connections", "primary", "ok", 12.0)
    rows = client.get("/metrics/connections").json()
    assert len(rows) == 1 and rows[0]["value"] == 12.0


def test_table_sizes_endpoint(client, db):
    _add_result(db, "table_size", "backup_runs", "ok", 5.0)
    _add_result(db, "table_size", "check_results", "ok", 9.0)
    assert len(client.get("/metrics/table-sizes").json()) == 2


def test_latest_backup_404_when_none(client):
    assert client.get("/backups/latest").status_code == 404


def test_latest_backup(client, db):
    now = datetime.now(timezone.utc)
    db.add(BackupRun(started_at=now, finished_at=now, status="success",
                     size_bytes=10, location="/backups/x.dump"))
    db.commit()
    resp = client.get("/backups/latest")
    assert resp.status_code == 200
    assert resp.json()["location"] == "/backups/x.dump"


def test_post_checks_run_returns_201(client, db):
    resp = client.post("/checks/run")
    assert resp.status_code == 201
    assert resp.json()["created"] >= 5
    assert db.scalar(select(func.count()).select_from(CheckResult)) >= 5


# The next two tests prove the rollback-per-test session: the first test writes a
# row, and the second (which runs after it) must still find an empty table.
def test_rollback_isolation_part1_writes(client, db):
    _add_result(db, "isolation", "demo", "ok")
    assert db.scalar(select(func.count()).select_from(CheckResult)) == 1


def test_rollback_isolation_part2_table_is_empty_again(client, db):
    assert db.scalar(select(func.count()).select_from(CheckResult)) == 0


def test_dashboard_is_served(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "dbops-monitor" in resp.text
    assert "/health" in resp.text

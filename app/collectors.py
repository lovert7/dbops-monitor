"""Collectors: each check writes CheckResult rows."""
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone

from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from .db import SessionLocal, pool_status
from .models import BackupRun, CheckResult

SEVERITY = {"ok": "info", "warn": "warning", "fail": "critical"}
SKIP_TABLES = {"alembic_version", "check_results"}


# ---- pure check logic (unit-tested with parametrize) -------------------------
def classify_percent(pct: float) -> str:
    """Usage percentage -> status. Below 70 ok, 70 to 89.99 warn, 90 and above fail."""
    if pct < 70:
        return "ok"
    if pct < 90:
        return "warn"
    return "fail"


def classify_backup_age(hours: float) -> str:
    """Hours since the last good backup -> status (26h and 48h limits)."""
    if hours < 26:
        return "ok"
    if hours < 48:
        return "warn"
    return "fail"


# ---- helpers -----------------------------------------------------------------
def _save(db: Session, name, target, status, value=None, message=None) -> CheckResult:
    row = CheckResult(
        name=name, target=target, status=status,
        severity=SEVERITY[status], value=value, message=message,
    )
    db.add(row)
    return row


# ---- checks ------------------------------------------------------------------
def check_database_up(db: Session) -> list[CheckResult]:
    try:
        db.execute(text("SELECT 1"))
        return [_save(db, "database", "primary", "ok", 1, "Database reachable")]
    except Exception as exc:  # noqa: BLE001
        return [_save(db, "database", "primary", "fail", 0, str(exc))]


def check_connections(db: Session) -> list[CheckResult]:
    if db.get_bind().dialect.name == "postgresql":
        used = db.execute(text("SELECT count(*) FROM pg_stat_activity")).scalar_one()
        limit = int(db.execute(text("SHOW max_connections")).scalar_one())
        pct = 100.0 * used / limit
        return [_save(db, "connections", "primary", classify_percent(pct), pct,
                      f"{used}/{limit} connections in use")]
    used = pool_status().get("checked_out", 0)
    return [_save(db, "connections", "primary", "ok", float(used),
                  f"{used} pooled connections checked out")]


def check_table_sizes(db: Session) -> list[CheckResult]:
    bind = db.get_bind()
    postgres = bind.dialect.name == "postgresql"
    rows = []
    for table in inspect(bind).get_table_names():
        if table in SKIP_TABLES:
            continue
        if postgres:
            size = db.execute(
                text("SELECT pg_total_relation_size(cast(:t AS regclass))"), {"t": table}
            ).scalar_one()
            msg = f"{size} bytes"
        else:  # SQLite fallback: row count
            size = db.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one()
            msg = f"{size} rows"
        rows.append(_save(db, "table_size", table, "ok", float(size), msg))
    return rows


def check_backup_age(db: Session) -> list[CheckResult]:
    last = db.execute(
        select(func.max(BackupRun.finished_at)).where(BackupRun.status == "success")
    ).scalar_one()
    if last is None:
        return [_save(db, "backup_age", "latest", "fail", None, "No successful backup found")]
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    hours = (datetime.now(timezone.utc) - last).total_seconds() / 3600
    return [_save(db, "backup_age", "latest", classify_backup_age(hours), hours,
                  f"Last backup {hours:.1f}h ago")]


def check_disk_usage(db: Session) -> list[CheckResult]:
    path = os.getenv("DISK_PATH", ".")
    usage = shutil.disk_usage(path)
    pct = 100.0 * usage.used / usage.total
    return [_save(db, "disk", path, classify_percent(pct), pct, f"{pct:.1f}% of disk used")]


def check_db_service(db: Session) -> list[CheckResult]:
    """Runs a status command (default pg_isready); exit code 0 means the service is up."""
    cmd = os.getenv("DB_STATUS_CMD", "pg_isready")
    try:
        result = subprocess.run([cmd], capture_output=True, text=True, timeout=10)
    except FileNotFoundError:
        return [_save(db, "db_service", cmd, "warn", None, f"{cmd} not installed")]
    except subprocess.TimeoutExpired:
        return [_save(db, "db_service", cmd, "fail", None, f"{cmd} timed out")]
    status = "ok" if result.returncode == 0 else "fail"
    return [_save(db, "db_service", cmd, status, float(result.returncode),
                  (result.stdout or result.stderr).strip())]


CHECKS = [
    check_database_up, check_connections, check_table_sizes,
    check_backup_age, check_disk_usage, check_db_service,
]


def run_all(db: Session) -> int:
    created = 0
    for check in CHECKS:
        created += len(check(db))
    db.commit()
    return created


def main() -> int:
    try:
        with SessionLocal() as db:
            n = run_all(db)
        print(f"{datetime.now(timezone.utc).isoformat()} collected {n} results")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"collector failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

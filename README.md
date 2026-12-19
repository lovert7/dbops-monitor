# dbops-monitor

Scheduled collectors store health, size, connection and backup metrics through the ORM;
a FastAPI service exposes them. (Task 2 adds the dashboard, tests and release tag.)

## Setup
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=sqlite:///./dbops.db     # or your PostgreSQL/MySQL URL
alembic revision --autogenerate -m "initial schema"   # review the file, then:
alembic upgrade head
uvicorn app.main:app --reload
```

## Collectors (cron)
```
*/5 * * * * /full/path/to/dbops-monitor/scripts/run_collectors.sh
```
The wrapper uses `flock` to prevent overlapping runs, logs to `logs/collect.log`, and exits with the collector's exit code.

## API
`GET /health`, `GET /metrics/connections`, `GET /metrics/table-sizes`, `GET /backups/latest`, `POST /checks/run` (201).

## Performance
- Pool: `pool_size=5`, `max_overflow=5` (env: `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`). Reason: <your deployment numbers>.
- Tuning note: slowest query = latest result per (name, target). `python -m scripts.explain`
  - Before: <paste plan>
  - Change: composite index on `check_results (name, target, taken_at)` via a second Alembic migration
  - After: <paste plan>

## Screenshots
See `docs/screenshots/task1/`.

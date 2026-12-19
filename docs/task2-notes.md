# Task 2 notes: dashboard, tests, release

## Dashboard
`static/index.html` is served by FastAPI at `/` (StaticFiles mounted after the API routes).
It calls `/health` immediately and then every 30 seconds with `setInterval`, and lists each
check with a status word (OK, WARNING, FAILED) and a colour (green, orange, red).
If the API cannot be reached, the page says so instead of showing stale data.

## Tests (`pytest -v`, 27 tests)
- `test_check_logic.py`: parametrized unit tests for the threshold functions
  (`classify_percent`, `classify_backup_age`), including the boundary values.
- `test_collectors_mocked.py`: `shutil.disk_usage` and `subprocess.run` are mocked, so the
  tests never touch the real disk or run a real command (ok, missing command and timeout cases).
- `test_api.py`: API tests with a rollback-per-test session. `conftest.py` opens a connection,
  begins a transaction, hands the session to the app through `app.dependency_overrides[get_db]`,
  and rolls everything back after each test. Two tests prove the isolation: the first writes a
  row, the second (run afterwards) finds the table empty.

## Version control
Every change went through a feature branch and a reviewed pull request.
The final release is tagged `v1.0`.

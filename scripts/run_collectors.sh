#!/usr/bin/env bash
# Cron wrapper: prevents overlapping runs (flock), logs, and returns the collector's exit code.
set -u
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="${LOG_DIR:-$PROJECT_DIR/logs}"
LOCK_FILE="${LOCK_FILE:-/tmp/dbops_collect.lock}"
PYTHON="${PYTHON:-$PROJECT_DIR/.venv/bin/python}"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/collect.log"

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "$(date -Is) SKIP previous run still active" >> "$LOG"
  exit 0
fi

cd "$PROJECT_DIR" || exit 2
echo "$(date -Is) START" >> "$LOG"
"$PYTHON" -m app.collectors >> "$LOG" 2>&1
rc=$?
echo "$(date -Is) END exit=$rc" >> "$LOG"
exit "$rc"

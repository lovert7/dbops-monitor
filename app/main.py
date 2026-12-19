from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import collectors
from .db import get_db, pool_status
from .models import BackupRun
from .queries import latest_results_stmt
from .schemas import BackupRunOut, CheckResultOut, HealthOut, RunOut

app = FastAPI(title="dbops-monitor")

RANK = {"ok": 0, "warn": 1, "fail": 2}


@app.get("/health", response_model=HealthOut)
def health(db: Session = Depends(get_db)):
    rows = db.scalars(latest_results_stmt()).all()
    checks = {f"{r.name}:{r.target}": r.status for r in rows}
    overall = max(checks.values(), key=RANK.get) if checks else "unknown"
    return HealthOut(status=overall, checks=checks, pool=pool_status())


@app.get("/metrics/connections", response_model=list[CheckResultOut])
def connections(db: Session = Depends(get_db)):
    return db.scalars(latest_results_stmt("connections")).all()


@app.get("/metrics/table-sizes", response_model=list[CheckResultOut])
def table_sizes(db: Session = Depends(get_db)):
    return db.scalars(latest_results_stmt("table_size")).all()


@app.get("/backups/latest", response_model=BackupRunOut)
def latest_backup(db: Session = Depends(get_db)):
    run = db.scalars(select(BackupRun).order_by(BackupRun.started_at.desc()).limit(1)).first()
    if run is None:
        raise HTTPException(status_code=404, detail="No backups recorded")
    return run


@app.post("/checks/run", response_model=RunOut, status_code=201)
def run_checks(db: Session = Depends(get_db)):
    return RunOut(created=collectors.run_all(db))


# Dashboard: static page served at / (mounted last so the API routes above win)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

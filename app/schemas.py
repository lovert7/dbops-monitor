from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CheckResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    target: str
    status: str
    severity: str
    value: float | None
    message: str | None
    taken_at: datetime


class HealthOut(BaseModel):
    status: str
    checks: dict[str, str]
    pool: dict[str, int | str]


class BackupRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    started_at: datetime
    finished_at: datetime | None
    status: str
    size_bytes: int | None
    location: str | None


class RunOut(BaseModel):
    created: int

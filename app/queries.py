from sqlalchemy import and_, func, select

from .models import CheckResult


def latest_results_stmt(name: str | None = None):
    """Latest CheckResult per (name, target). This is the endpoint query to EXPLAIN."""
    sub = select(
        CheckResult.name, CheckResult.target,
        func.max(CheckResult.taken_at).label("mx"),
    ).group_by(CheckResult.name, CheckResult.target)
    if name:
        sub = sub.where(CheckResult.name == name)
    sub = sub.subquery()
    return select(CheckResult).join(
        sub,
        and_(CheckResult.name == sub.c.name,
             CheckResult.target == sub.c.target,
             CheckResult.taken_at == sub.c.mx),
    ).order_by(CheckResult.name, CheckResult.target)

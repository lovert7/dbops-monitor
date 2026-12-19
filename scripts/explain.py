"""Print the query plan for the slowest endpoint query (latest result per check)."""
from sqlalchemy import text

from app.db import engine
from app.queries import latest_results_stmt

sql = str(latest_results_stmt().compile(engine, compile_kwargs={"literal_binds": True}))
prefix = {"postgresql": "EXPLAIN (ANALYZE, BUFFERS) ", "sqlite": "EXPLAIN QUERY PLAN "}.get(
    engine.dialect.name, "EXPLAIN ")
with engine.connect() as conn:
    print(sql, "\n")
    for row in conn.execute(text(prefix + sql)):
        print(row)

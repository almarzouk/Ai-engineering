import math
import os
import re
import sys

METRICS = {  # metric: (operator, operator class)
    "l2": ("<->", "vector_l2_ops"), "ip": ("<#>", "vector_ip_ops"),
    "cosine": ("<=>", "vector_cosine_ops"), "l1": ("<+>", "vector_l1_ops"),
}
NAME = re.compile(r"^[a-z_][a-z0-9_]*$")


def suggest_lists(rows: int) -> int:
    return max(1, rows // 1000 if rows <= 1_000_000 else round(math.sqrt(rows)))


def build_plan(index: str, metric: str, rows: int, k: int, table: str = "chunks", scope: str = "") -> dict:
    if metric not in METRICS or index not in ("hnsw", "ivfflat") or (index == "ivfflat" and metric == "l1"):
        raise ValueError("Unsupported index type and metric")
    if not all(NAME.match(n) for n in (table, scope or "x")) or k < 1:
        raise ValueError("Invalid identifier or k")
    operator, opclass = METRICS[metric]
    if index == "hnsw":
        options, setting, iterative = "m = 16, ef_construction = 64", "hnsw.ef_search = 100", "hnsw.iterative_scan = strict_order"
    else:
        lists = suggest_lists(rows)
        options, setting, iterative = f"lists = {lists}", f"ivfflat.probes = {math.isqrt(lists)}", "ivfflat.iterative_scan = relaxed_order"
    where = f"WHERE {scope} = %s " if scope else ""
    settings = [f"SET LOCAL {setting};"] + ([f"SET LOCAL {iterative};"] if scope else [])
    return {
        "ddl": f"CREATE INDEX ON {table} USING {index} (embedding {opclass}) WITH ({options});",
        "settings": settings,
        "query": f"SELECT id FROM {table} {where}ORDER BY embedding {operator} %s::vector LIMIT {k};",
        "operator": operator,
    }


def check_query(sql: str, operator: str) -> list:
    problems = []
    match = re.search(r"ORDER BY (\w+) (<->|<#>|<=>|<\+>) ", sql)
    if not match:
        problems.append("ORDER BY is not a bare distance operator")
    elif match.group(2) != operator:
        problems.append(f"index serves {operator}, query uses {match.group(2)}")
    if "LIMIT" not in sql:
        problems.append("no LIMIT")
    if re.search(r"ORDER BY .*\bDESC\b", sql):
        problems.append("distance order must be ascending")
    return problems


def run_live(plan: dict) -> None:
    import psycopg  # imported here so the recorded mode needs no database driver

    rows = [(i, "office", f"[{math.sin(i):.4f},{math.cos(i):.4f},{i % 7}]") for i in range(1, 501)]
    with psycopg.connect(os.environ["ACADEMY_PGVECTOR_DSN"]) as connection:
        connection.execute("CREATE TEMP TABLE chunks (id int, tenant text, embedding vector(3))")
        connection.cursor().executemany("INSERT INTO chunks VALUES (%s, %s, %s::vector)", rows)
        connection.execute(plan["ddl"])
        for statement in plan["settings"] + ["SET LOCAL enable_seqscan = off;"]:
            connection.execute(statement)
        for line in connection.execute("EXPLAIN " + plan["query"], ("office", "[0,1,2]")):
            print(line[0])


if __name__ == "__main__":
    for index in ("hnsw", "ivfflat"):
        plan = build_plan(index, "cosine", rows=50_000, k=5, scope="tenant")
        print("\n".join([plan["ddl"], "BEGIN;"] + plan["settings"] + [plan["query"], "COMMIT;"]), end="\n\n")
    bad = {
        "wrong operator": "SELECT id FROM chunks ORDER BY embedding <-> %s::vector LIMIT 5;",
        "expression": "SELECT id FROM chunks ORDER BY 1 - (embedding <=> %s::vector) DESC LIMIT 5;",
        "no limit": "SELECT id FROM chunks ORDER BY embedding <=> %s::vector;",
    }
    print("plan query:", check_query(plan["query"], "<=>") or "ok")
    for name, sql in bad.items():
        print(f"{name}:", check_query(sql, "<=>"))
    if "--live" in sys.argv:
        run_live(build_plan("hnsw", "cosine", rows=500, k=5, scope="tenant"))

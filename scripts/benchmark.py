"""Generate 120 reports across five depths with twelve underlying cohorts."""

import platform
import statistics
import tempfile
import time
from pathlib import Path
from second_source.graph import build, connection, filters, query, rows
import relate


def main():
    case = dict(
        id="bench",
        title="Benchmark",
        kind="Synthetic",
        claims=[dict(id="c", title="Latency", scope="Lab", kind="Measured")],
        studies=[dict(id="s", title="Trial")],
        measurements=[],
        origins=[],
        documents=[],
        passages=[],
    )
    for i in range(120):
        key = str(i)
        record = dict(
            id=key,
            document=key,
            claim="c",
            text="Synthetic latency result",
            why="Benchmark",
        )
        if i < 12:
            case["origins"].append(dict(id=key, title="Cohort " + key))
            case["measurements"].append(
                dict(id=key, title="Result " + key, origins=[key], study="s")
            )
            record["reports"] = [key]
        else:
            parent = (i - 12) % 12 if i < 36 else i - 24
            record["via"] = [str(parent)]
        case["documents"].append(
            dict(
                id=key,
                title=key,
                publisher="Lab " + str(i % 7),
                url="https://example.org/" + key,
            )
        )
        case["passages"].append(record)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bench.rl"
        build(path, case)
        with connection(path) as db:
            params = filters("c")
            sql = query("count")
            result = rows(db, sql, **params)[0]
            assert result["origins"] == 12
            times = []
            for _ in range(31):
                t = time.perf_counter()
                rows(db, sql, **params)
                times.append((time.perf_counter() - t) * 1000)
            print(
                platform.system(),
                platform.machine(),
                platform.python_version(),
                "Relate",
                relate.__version__,
            )
            print(
                rows(db, "MATCH (n) RETURN count(n) AS nodes"),
                rows(db, "MATCH ()-[r]->() RETURN count(r) AS edges"),
            )
            print("120 documents, 12 cohorts,", path.stat().st_size, "bytes")
            print(
                "31 warm count.cypher calls, ms: median",
                round(statistics.median(times), 2),
                "min",
                round(min(times), 2),
                "max",
                round(max(times), 2),
            )
            plan = db.execute("EXPLAIN " + sql, params).consume().plan
            print("EXPLAIN:", str(plan)[:1000])


if __name__ == "__main__":
    main()

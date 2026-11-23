"""Exercise the installed Relate engine on a fresh, temporary single-file store."""

from pathlib import Path
from tempfile import TemporaryDirectory

import relate

PATH = """
MATCH route=(p:Passage {id:$start})-[:CITES*1..4]->(m:Measurement)
MATCH (m)-[:FROM_STUDY]->(s:Study), (m)-[:USES]->(o:Origin)
WHERE none(n IN nodes(route) WHERE n.id = $excluded) AND s.id <> $excluded
"""


def experiment():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "experiment.rl"
        db = relate.connect(str(path))
        db.execute("""CREATE (a:Passage {id:'reader'}), (b:Passage {id:'wire'}),
        (c:Passage {id:'paper'}), (m:Measurement {id:'time'}), (s:Study {id:'trial'}),
        (o:Origin {id:'cohort'}), (a)-[:CITES]->(b)-[:CITES]->(m),
        (a)-[:CITES]->(c)-[:CITES]->(m), (m)-[:FROM_STUDY]->(s), (m)-[:USES]->(o)""")
        try:
            second = relate.connect(str(path))
        except relate.Error as exc:
            assert "locked" in str(exc)
        else:
            second.close()
            raise AssertionError("Expected an exclusive writer")
        db.autocommit = False
        db.execute("CREATE (:Scratch)")
        db.rollback()
        assert (
            db.execute("MATCH (s:Scratch) RETURN count(s) AS total").fetchone()["total"]
            == 0
        )

        def check(excluded, routes, origins):
            params = dict(start="reader", excluded=excluded)
            rows = db.execute(
                PATH + "RETURN [n IN nodes(route) | n.id] AS ids", params
            ).fetchall()
            count = db.execute(
                PATH + "RETURN count(DISTINCT o.id) AS total", params
            ).fetchone()["total"]
            assert (len(rows), count) == (routes, origins), (rows, count)
            print(
                excluded or "baseline", [row["ids"] for row in rows], count, "origin(s)"
            )

        check("", 2, 1)
        check("wire", 1, 1)
        check("trial", 0, 0)
        db.close()
        assert path.is_file()
        db = relate.connect(str(path))
        check("", 2, 1)
        db.close()


if __name__ == "__main__":
    experiment()

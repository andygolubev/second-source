import copy
import tempfile
import unittest
from pathlib import Path
from second_source.graph import (
    build,
    connection,
    counts,
    filters,
    fixture,
    ingest,
    view,
    rows,
    query,
    dependents,
)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "case.rl"

    def test_flagship(self):
        data = fixture("metr")
        build(self.path, data)
        with connection(self.path) as db:

            def check(opts, docs, ms, origins):
                result = view(db, "timing", **opts)
                self.assertEqual(
                    result["after"],
                    dict(documents=docs, measurements=ms, origins=origins),
                )
                return result

            check({}, 5, 1, 1)
            self.assertNotIn(
                "reprint",
                [
                    p["document"]
                    for p in check({"publishers": ["Reuters"]}, 4, 1, 1)["paths"]
                ],
            )
            self.assertIn(
                "ars",
                [
                    p["document"]
                    for p in check({"documents": ["wire"]}, 4, 1, 1)["paths"]
                ],
            )
            check({"studies": ["trial"]}, 5, 0, 0)
            check({}, 5, 1, 1)
            ingest(db, data)
            check({}, 5, 1, 1)
            self.assertEqual(
                view(db, "timing", passage="reprint-timing")["paths"][0]["passages"],
                ["reprint-timing", "wire-timing"],
            )
            self.assertTrue(rows(db, query("search"), query="19"))
        with connection(self.path) as db:
            self.assertEqual(view(db, "timing")["after"]["documents"], 5)

    def test_social_quotes_trace_wording_without_inheriting_evidence(self):
        case = fixture("social")
        build(self.path, case)
        with connection(self.path) as db:
            ingest(db, case)
            broad = view(db, "job")
            self.assertEqual(broad["after"], dict(documents=1, measurements=0, origins=0))
            self.assertEqual(len(broad["wording"]), 2)
            broader, scoped = broad["wording"]
            self.assertEqual(broader["original_url"], scoped["original_url"])
            self.assertEqual(broader["after_phrase"], "worse at your job")
            self.assertEqual(scoped["after_phrase"], "in this test")
            self.assertEqual(view(db, "study")["after"], dict(documents=2, measurements=1, origins=1))
            excluded = view(db, "study", studies=["trial"])
            self.assertEqual(excluded["after"]["origins"], 0)
            self.assertEqual(excluded["wording"], broad["wording"])
            case["documents"][1]["quoted_cid"] = "different-record"
            with self.assertRaisesRegex(ValueError, "Quote-post reference"):
                ingest(db, case)
        with connection(self.path) as db:
            self.assertEqual(view(db, "job")["wording"], broad["wording"])

    def test_reprint_and_separate_collections(self):
        original = fixture("metr")
        data = copy.deepcopy(original)
        data["documents"].pop()
        data["passages"] = [p for p in data["passages"] if p["document"] != "reprint"]
        build(self.path, data)
        with connection(self.path) as db:
            self.assertEqual(
                counts(db, filters("timing")),
                dict(documents=4, measurements=1, origins=1),
            )
            ingest(db, original)
            self.assertEqual(
                counts(db, filters("timing")),
                dict(documents=5, measurements=1, origins=1),
            )
            for i in range(10):
                original["origins"].append({"id": str(i), "title": str(i)})
                original["measurements"][0]["origins"].append(str(i))
            ingest(db, original)
            result = view(db, "timing")
            self.assertEqual(len(result["paths"]), 10)
            self.assertEqual(result["after"]["origins"], 11)

    def test_shared_origins_and_cycles(self):
        build(self.path, fixture("synthetic"))
        with connection(self.path) as db:
            v = view(db, "latency")
            self.assertEqual(v["after"], dict(documents=6, measurements=3, origins=2))
            self.assertEqual(set(v["unresolved"]), {"unknown", "cycle-a", "cycle-b"})
            self.assertEqual(len(v["related"]), 1)
            for label, target in [("Origin", "o1"), ("Study", "s1")]:
                self.assertEqual(
                    [(c["before"], c["after"]) for c in dependents(db, label, target)],
                    [(1, 0), (2, 1)],
                )
            self.assertEqual(
                counts(db, filters("latency", studies=["s2"]))["origins"], 1
            )

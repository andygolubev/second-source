import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from second_source.app import create_app
from second_source.graph import build, connection, fixture
from second_source.news import ingest_news, news_view


class NewsMaps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name)
        self.client = create_app(self.data, reference_fixtures=True).test_client()

    def test_offline_entry_catalog_and_download(self):
        with patch("second_source.live.keys", side_effect=AssertionError("offline")):
            home = self.client.get("/")
            self.assertIn(b"Where did this claim come from?", home.data)
            catalog = self.client.get("/api/cases").json["cases"]
            self.assertEqual(catalog, [])
            self.assertEqual(list(self.data.glob("*.rl")), [])
            for case, report, copies, edition in [
                ("elmo", "NPR", 22, "Iowa Public Radio"),
                ("star", "CNN", 10, "ABC17"),
            ]:
                payload = self.client.get(f"/api/{case}/view").json
                days = sorted(payload["snapshots"])
                final = payload["snapshots"][days[-1]]
                self.assertEqual(final["copies"], copies)
                self.assertEqual(final["groups"][0]["report"], report)
                self.assertEqual(final["groups"][0]["copies"], copies)
                self.assertEqual(payload["snapshots"][days[0]]["groups"], [])
                self.assertTrue(
                    any(
                        t[:2] == [edition, report] and len(t) == 3
                        for t in payload["traces"][edition]
                    )
                )
                export = self.client.get(f"/api/{case}/export")
                path = self.data / "download.rl"
                path.write_bytes(export.data)
                with connection(path) as db:
                    self.assertEqual(payload, news_view(db))

    def test_reimport_and_graph_derived_totals(self):
        case = fixture("star")
        path = self.data / "star.rl"
        path.write_bytes(self.client.get("/api/star/export").data)
        with connection(path) as db:
            baseline = news_view(db)
            ingest_news(db, case)
            self.assertEqual(news_view(db), baseline)
        edition = next(s for s in case["nodes"] if s["id"] == "ABC17")
        case["nodes"].append(
            dict(
                edition,
                id="test-copy",
                pub="Test station",
                url="https://example.org/test",
                day="2022-08-07",
            )
        )
        case["edges"].append(
            {
                "child": "test-copy",
                "parent": "CNN",
                "kind": "REPUBLISHES",
                "proof": "Test fixture credit",
            }
        )
        build(path, case, ingest_news)
        payload = self.client.get("/api/star/view").json
        self.assertEqual(payload["snapshots"]["2022-08-06"]["copies"], 10)
        self.assertEqual(payload["snapshots"]["2022-08-07"]["copies"], 11)
        self.assertIn(
            "test-copy", payload["snapshots"]["2022-08-07"]["groups"][0]["editions"]
        )
        case["edges"][-1]["parent"] = "Klein1"
        with self.assertRaises(ValueError):
            build(path, case, ingest_news)
        self.assertEqual(self.client.get("/api/star/view").json, payload)

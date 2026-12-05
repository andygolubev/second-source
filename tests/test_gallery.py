import fcntl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.archive_cases import archive_cases
from second_source.app import create_app
from second_source.graph import connection, query, rows


class GalleryTests(unittest.TestCase):
    def test_clean_home_and_offline_gallery(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            client = create_app(data).test_client()
            with patch("second_source.live.keys", side_effect=AssertionError("Unexpected live call")):
                home = client.get("/")
                self.assertIn(b"New investigation", home.data)
                self.assertNotIn(b'id="live-map"', home.data)
                self.assertEqual(client.get("/api/cases").json["cases"], [])
                for public in ("elmo", "metr", "social"):
                    self.assertEqual(client.get("/?case=" + public).status_code, 200)
                    self.assertEqual(client.get(f"/api/{public}/view").status_code, 200)
                for retired in ("star", "synthetic", "live-" + "a" * 32):
                    self.assertEqual(client.get("/?case=" + retired).location, "/")
                    self.assertEqual(client.get(f"/api/{retired}/view").status_code, 404)
                gallery = client.get("/gallery")
                self.assertEqual(gallery.status_code, 200)
                self.assertNotIn(b"gallery-parker", gallery.data)
                for case, years in (
                    ("gallery-olympic-beds", {"2021", "2024"}),
                    ("gallery-apophis", {"2004", "2013", "2021"}),
                ):
                    self.assertIn(case.encode(), gallery.data)
                    view = client.get(f"/api/{case}/view").json
                    run = view["runs"][0]
                    self.assertIn(run["conclusion"], {"supported", "qualified", "contradicted"})
                    self.assertTrue(run["passages"])
                    docs = [lead["doc"] for lead in view["leads"]]
                    discoveries = {hit["document"] for hit in view["source_map"]["discoveries"]}
                    self.assertEqual(discoveries, {d["id"] for d in docs})
                    self.assertTrue(4 <= len(docs) <= 5)
                    self.assertTrue(years <= {(d.get("date") or d.get("estimated_page_date") or "")[:4] for d in docs})
                    matches = {match["passage"] for match in view["source_map"]["matches"]}
                    self.assertTrue(set(run["passages"]) <= matches)
                    self.assertIn(f"{len(docs)} source pages · {len(matches)} matched passages".encode(), gallery.data)
                    exported = data / "download.rl"
                    exported.write_bytes(client.get(f"/api/{case}/export").data)
                    with connection(exported, read_only=True) as db:
                        kinds = {r["kind"] for r in rows(db, "MATCH (i:Invocation) RETURN DISTINCT i.kind AS kind")}
                        self.assertEqual(kinds, {"search", "page", "model", "planner"})
                        totals = rows(db, query("gallery_sources"), claim=view["claim"]["id"])[0]
                        self.assertEqual((totals["pages"], totals["passages"]), (len(docs), len(matches)))
                    exported.unlink()
            self.assertEqual(list(data.glob("*.rl")), [])

    def test_reset_archives_only_cases_and_keeps_the_gallery(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            client = create_app(data, live=True).test_client()
            case = "live-" + "1" * 32
            contents = client.get("/api/gallery-parker/export").data
            (data / (case + ".rl")).write_bytes(contents)
            (data / "metr.rl").write_bytes(b"old prepared copy")
            (data / "unrelated.rl").write_bytes(b"keep")
            self.assertEqual([row["id"] for row in client.get("/api/cases").json["cases"]], [case])
            with (data / ".owner").open("a") as owner:
                fcntl.flock(owner, fcntl.LOCK_EX)
                with self.assertRaises(SystemExit):
                    archive_cases(data)
            archive, count = archive_cases(data)
            self.assertEqual(count, 2)
            self.assertEqual((archive / (case + ".rl")).read_bytes(), contents)
            self.assertEqual((data / "unrelated.rl").read_bytes(), b"keep")
            self.assertEqual(archive_cases(data), (None, 0))
            reopened = create_app(data).test_client()
            self.assertEqual(reopened.get("/api/cases").json["cases"], [])
            self.assertEqual(reopened.get("/api/gallery-parker/export").data, contents)

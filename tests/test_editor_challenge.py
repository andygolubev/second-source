import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from second_source.app import create_app
from second_source.graph import connection, document, edge, node, passage, rows, view
from second_source.live import record_provenance


class EditorChallengeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name)
        self.client = create_app(self.data, reference_fixtures=False).test_client()

    def test_public_challenge_separates_scope_and_exclusions(self):
        self.assertIn(b"/editor-challenge", self.client.get("/").data)
        packaged = self.client.get("/api/metr/export").data
        # A stale developer copy must never replace a public curated case.
        (self.data / "metr.rl").write_bytes(b"old local fixture")
        with patch("second_source.live.keys", side_effect=AssertionError("unexpected provider call")):
            for aside, digits in (("all", (5, 1, 1)), ("reuters", (4, 1, 1)), ("study", (5, 0, 0))):
                page = self.client.get("/editor-challenge", query_string={"aside": aside, "headline": "job"})
                self.assertEqual(page.status_code, 200)
                for field, n in zip(("documents", "measurements", "origins"), digits):
                    self.assertIn(f'data-count="{field}">{n}</dd>'.encode(), page.data)
                self.assertIn(b"0 verified origins</strong>", page.data)
                self.assertIn(b"Reuters byline", page.data)
            self.assertEqual(self.client.get("/api/metr/export").data, packaged)
            self.assertEqual(self.client.get("/api/cases").json["cases"], [])
            self.assertEqual(self.client.get("/editor-challenge?passage=missing").status_code, 404)
            self.assertEqual(self.client.get("/editor-challenge?aside=unknown").status_code, 404)
        exported = self.data / "download.rl"
        exported.write_bytes(packaged)
        with connection(exported, read_only=True) as db:
            result = view(db, "timing")
            self.assertEqual(result["after"], {"documents": 5, "measurements": 1, "origins": 1})
            note = result["evidence_note"]
            self.assertEqual((note["documents"], note["reporting_sources"]), (5, 3))
            self.assertIn(note["citation"]["id"], {"paper-timing", "overview-timing"})
            self.assertIn("19%", note["sentence"])
            narrowed = view(db, "timing", publishers=["Reuters"])["evidence_note"]
            self.assertEqual(narrowed["documents"], 4)
            self.assertNotEqual(narrowed["citation"]["source"], "Reuters")
            unsupported = view(db, "timing", studies=["trial"])["evidence_note"]
            self.assertIsNone(unsupported["citation"])
            self.assertNotIn("19%", unsupported["sentence"])
            self.assertIn("No verified origin found in this investigation.", unsupported["limitation"])

    def test_note_selects_quantity_and_unit_in_previously_saved_run(self):
        case = "live-" + "3" * 32
        question = "In March 2022 a new antenna made the tower six metres taller."
        with connection(self.data / (case + ".rl")) as db:
            node(db, "Investigation", {"id": case, "kind": "Live", "title": question})
            node(db, "Claim", {"id": "claim", "title": question, "scope": question})
            document(db, {"id": "dispatch", "publisher": "Newsroom", "url": "https://example.org/tower", "title": "The new antenna"})
            for pid, text in [
                ("photo", "In March 2022 a helicopter lifted a new antenna to the tower."),
                ("height", "It grew by six meters to a height of 330 meters after installation."),
                ("time", "On March 15, the crane operator inspected six hours of footage."),
            ]:
                passage(db, dict(id=pid, claim="claim", document="dispatch", text=text, verdict="supports"), "Newsroom", verified=False)
            node(db, "Run", dict(id="run", claim="claim", status="Completed", conclusion="supported", stop_kind="enough",
                                 stop_reason="Several reporters agree.", citation_order=["photo"]))
            edge(db, "Run", "run", "CITES_PASSAGE", "Passage", "photo")
        answer = self.client.get(f"/api/{case}/view").json
        self.assertEqual(answer["runs"][0]["passages"][0], "height")
        note = answer["evidence_note"]
        self.assertEqual((note["documents"], note["reporting_sources"], note["citation"]["id"]), (1, 1, "height"))
        self.assertEqual(note["citation"]["url"], "https://example.org/tower")
        self.assertIn("underlying evidence", note["limitation"])
        erased = self.client.get(f"/api/{case}/view?publishers=Newsroom").json["evidence_note"]
        self.assertEqual((erased["documents"], erased["reporting_sources"], erased["citation"]), (0, 0, None))
        self.assertNotIn("grew", erased["sentence"])
        with connection(self.data / (case + ".rl")) as db:
            node(db, "Run", {"id":"run", "stop_kind":"error"})
        interrupted = self.client.get(f"/api/{case}/view").json["evidence_note"]
        self.assertIn("interrupted", interrupted["sentence"])
        self.assertNotIn("supports", interrupted["sentence"])

    def test_retrieved_byline_replaces_fallback_and_survives_an_empty_retry(self):
        path = self.data / "credit.rl"
        doc = {"id": "edition", "publisher": "example.org", "title": "Wire story", "url": "https://example.org/edition"}
        with connection(path) as db:
            document(db, doc)
            for body, expected in (("", "example.org"), ("(Reuters) - A reported result.", "Reuters"), ("", "Reuters")):
                record_provenance(db, doc, "claim", "Which source?", [], raw=body)
                credits = rows(db, "MATCH (:Document)-[:REPORTED_BY]->(r) RETURN r.title AS reporter")
                self.assertEqual(credits, [{"reporter": expected}])

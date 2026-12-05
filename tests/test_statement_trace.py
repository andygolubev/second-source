import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from second_source.app import create_app
from second_source.graph import connection, document, edge, node, passage, query, rows
from second_source.provenance import original_link, post_proof, reporting_credit

CLAIM = "On August 7, 2025, Donald Trump publicly called for Intel CEO Lip-Bu Tan to resign."
DEMAND = "The CEO of INTEL is highly CONFLICTED and must resign, immediately"
REPORT = "https://x.com/TheStreet/status/1953476806218006599"
ORIGINAL = "https://truthsocial.com/@realDonaldTrump/114987288040725570"
ARCHIVE = "https://www.trumpstruth.org/statuses/32396"
REUTERS = "https://www.reuters.com/world/china/trump-calls-intel-ceo-resign-2025-08-07/"
COPY = "https://www.investing.com/news/stock-market-news/trump-calls-on-intel-ceo-to-resign-4176539"
POST = f"President Donald Trump called for Intel CEO Lip-Bu Tan to resign. On his Truth Social platform he said, “{DEMAND}. There is no other solution to this problem.” More:"
STAMP = "Thursday, August 7, 2025, 07:39 am EDT"
ARCHIVED = f"{DEMAND}.\n\n| Original Post Date | {STAMP} |\n| Original URL | [{ORIGINAL}]({ORIGINAL}) |"


class SourceTraceTests(unittest.TestCase):
    def investigate(self, *, archive=False, wire=False, direct=False, question=CLAIM):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app = create_app(tmp.name, live=True)
        app.testing = True
        searches, reads = [], []
        body = {
            REPORT: POST,
            ARCHIVE: ARCHIVED,
            ORIGINAL: f"{DEMAND}.\n\nPosted: 2025-08-07T11:39:33Z" if direct else "",
            REUTERS: "President Trump demanded the resignation of Intel CEO Lip-Bu Tan.",
            COPY: "(Reuters) - President Trump demanded the resignation of Intel CEO Lip-Bu Tan.",
        }

        def provider(url, key, args):
            if url.endswith("/search"):
                searches.append(args)
                urls = (
                    ([REUTERS, COPY] if wire else [REPORT])
                    if len(searches) == 1
                    else ([ARCHIVE] if archive else [])
                )
                return {
                    "results": [
                        dict(url=u, title=DEMAND if u == ARCHIVE else "News report")
                        for u in urls
                    ]
                }
            if url.endswith("/extract"):
                u = args["urls"][0]
                reads.append(u)
                return {
                    "results": [dict(url=u, raw_content=body[u])] if body[u] else []
                }
            context = json.loads(args["messages"][1]["content"])
            if "excerpts" in context:
                excerpts = context["excerpts"]
                selected = list(excerpts)[:3]
                result = dict(
                    role="firsthand",
                    followup_query="",
                    quotation=dict(speaker="Donald Trump", words=DEMAND)
                    if not wire
                    else None,
                    findings=[
                        dict(
                            excerpt=k,
                            verdict="supports",
                            scope="Claim",
                            attribution="Reported on page",
                            reason="The page reports the event.",
                        )
                        for k in selected
                    ],
                )
            elif "passages" not in context:
                result = dict(
                    source=next(iter(context["remaining_sources"])),
                    reason="Read the report.",
                )
            elif wire and context["remaining_sources"]:
                result = dict(
                    action="read",
                    conclusion="undecided",
                    source=next(iter(context["remaining_sources"])),
                    passages=[],
                    corrections=[],
                    reason="Check the credited second edition.",
                )
            else:
                result = dict(
                    action="enough",
                    conclusion="supported",
                    source="",
                    passages=list(context["passages"]),
                    corrections=[],
                    reason="Multiple independent outlets corroborate the date and wording.",
                )
            return {"choices": [{"message": {"content": json.dumps(result)}}]}

        app.config["PROVIDER_TRANSPORT"] = provider
        client = app.test_client()
        with patch("second_source.live.keys", return_value=("", "")):
            result = client.post("/api/research", json=dict(question=question))
        self.assertEqual(result.status_code, 200)
        case = result.json["case"]
        data = client.get(f"/api/{case}/view").json
        with connection(Path(tmp.name) / (case + ".rl"), read_only=True) as db:
            stored = rows(db, query("research_runs"), claim="claim")[0]
        self.assertEqual(stored["stop_reason"], data["runs"][0]["stop_reason"])
        return data, searches, reads

    def test_one_document_three_passages_cannot_claim_independent_confirmation(self):
        data, searches, reads = self.investigate()
        run = data["runs"][0]
        self.assertEqual(reads, [REPORT])
        self.assertEqual(len(data["candidates"]), 3)
        self.assertEqual(
            (run["cited_documents"], run["reporting_sources"]), (1, ["TheStreet"])
        )
        self.assertIn("one supporting document", run["stop_reason"])
        self.assertIn("yet to verify", run["stop_reason"])
        self.assertNotIn("independent", run["stop_reason"])
        note = data["evidence_note"]
        self.assertEqual((note["documents"], note["reporting_sources"]), (1, 1))
        self.assertIn(DEMAND, note["citation"]["quote"])
        self.assertIn("yet to be verified", note["limitation"])
        self.assertIn(DEMAND, searches[1]["query"])
        self.assertIn("Donald Trump", searches[1]["query"])
        self.assertIn("August 7", searches[1]["query"])
        lead = data["source_map"]["statement_traces"][0]
        self.assertIsNone(lead["method"])
        best = next(
            p["passage"]["text"]
            for p in data["candidates"]
            if p["passage"]["id"] == run["passages"][0]
        )
        for term in ("Donald Trump", "Lip-Bu Tan", DEMAND):
            self.assertIn(term, best)
        self.assertNotIn("More:", best)

    def test_reopening_legacy_case_recovers_context_and_repairs_saved_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = "live-" + "e" * 32
            path = Path(tmp) / (case + ".rl")
            intro, quote, tail = POST.split(". ", 2)
            samples = [intro + ".", quote + ".", tail]
            with connection(path) as db:
                node(db, "Investigation", dict(id=case, kind="Live", title=CLAIM))
                node(db, "Claim", dict(id="claim", title=CLAIM, scope=CLAIM))
                node(
                    db,
                    "Run",
                    dict(
                        id="run",
                        claim="claim",
                        conclusion="supported",
                        stop_kind="enough",
                        stop_reason="Independent outlets corroborate this.",
                    ),
                )
                document(db, dict(id="doc", publisher="x.com", url=REPORT, title=POST))
                node(db, "Lead", dict(id="lead", status="Assessed"))
                edge(db, "Lead", "lead", "LEAD_FOR", "Claim", "claim")
                edge(db, "Lead", "lead", "DISCOVERED", "Document", "doc")
                for i, text in enumerate(samples):
                    passage(
                        db,
                        dict(
                            id=str(i),
                            claim="claim",
                            document="doc",
                            text=text,
                            verdict="supports",
                        ),
                        "x.com",
                        verified=False,
                    )
                edge(db, "Run", "run", "CITES_PASSAGE", "Passage", "2")
            for _ in range(2):
                client = create_app(tmp).test_client()
                result = client.get(f"/api/{case}/view").json
                self.assertIn(
                    "one supporting document", result["runs"][0]["stop_reason"]
                )
                self.assertEqual(result["runs"][0]["passages"], ["1"])
                strongest = next(
                    p["passage"]
                    for p in result["candidates"]
                    if p["passage"]["id"] == "1"
                )
                self.assertIn("Lip-Bu Tan", strongest["context_before"])
                self.assertEqual(len(result["source_map"]["statement_traces"]), 1)
            with connection(path, read_only=True) as db:
                self.assertEqual(
                    rows(db, query("research_runs"), claim="claim")[0]["passages"],
                    ["1"],
                )

    def test_archive_points_to_original_and_failed_direct_access_stays_visible(self):
        data, _, reads = self.investigate(archive=True)
        self.assertEqual(reads, [REPORT, ARCHIVE, ORIGINAL])
        trace = data["source_map"]["statement_traces"][0]
        self.assertEqual(
            (trace["method"], trace["url"], trace["timestamp"]),
            ("archive", ORIGINAL, STAMP),
        )
        run = data["runs"][0]
        self.assertEqual(
            (run["cited_documents"], run["reporting_sources"]), (2, ["TheStreet"])
        )
        self.assertIn(trace["evidence_passage"], run["passages"])
        self.assertIn("Direct verification remains open", run["stop_reason"])
        self.assertIn("archive", data["evidence_note"]["limitation"])
        self.assertEqual(len(data["source_map"]["reporting_groups"]), 1)
        self.assertEqual(
            data["source_map"]["statement_counts"], {"statements": 1, "direct": 0}
        )
        self.assertTrue(
            any("insufficient" in l["doc"]["status"] for l in data["leads"])
        )
        self.assertEqual(
            data["after"]["origins"], 0
        )  # No measurement/cohort was imported.

    def test_direct_record_and_archive_identify_one_post(self):
        data, _, reads = self.investigate(archive=True, direct=True)
        traces = data["source_map"]["statement_traces"]
        self.assertEqual({t["method"] for t in traces}, {"direct", "archive"})
        self.assertEqual(len({t["post"] for t in traces}), 1)
        self.assertEqual(
            data["source_map"]["statement_counts"], {"statements": 1, "direct": 1}
        )
        self.assertNotIn("verification remains open", data["runs"][0]["stop_reason"])

    def test_wire_credit_groups_editions_without_hiding_either_document(self):
        data, _, _ = self.investigate(wire=True, question=CLAIM)
        run = data["runs"][0]
        self.assertEqual(
            (run["cited_documents"], run["reporting_sources"]), (2, ["Reuters"])
        )
        self.assertEqual(len(data["source_map"]["reporting_groups"][0]["documents"]), 2)
        self.assertEqual(data["evidence_note"]["reporting_sources"], 1)
        self.assertEqual(data["evidence_note"]["documents"], 2)
        self.assertIn("credit one reporting source", run["stop_reason"])
        self.assertEqual(
            reporting_credit(dict(url=COPY), "Another outlet cited Reuters yesterday.")[
                0
            ],
            "investing.com",
        )

    def test_demand_to_resign_is_insufficient_for_a_firing(self):
        data, _, _ = self.investigate(
            question="Intel fired Lip-Bu Tan on August 7, 2025."
        )
        self.assertEqual(data["runs"][0]["conclusion"], "inconclusive")
        self.assertIn("do not establish", data["evidence_note"]["sentence"])
        self.assertTrue(
            all(p["passage"]["verdict"] == "insufficient" for p in data["candidates"])
        )

    def test_no_archive_proof_from_different_account_quote_or_capture_time(self):
        lead = dict(words=DEMAND, platform="Truth Social", speaker="Donald Trump")
        self.assertEqual(original_link(ARCHIVED), ORIGINAL)
        self.assertIsNone(
            post_proof(
                dict(url=ARCHIVE), ARCHIVED, lead, [DEMAND], "On August 8, 2025?"
            )
        )
        for raw, quotes in (
            (ARCHIVED.replace("Original Post Date", "Capture Date"), [DEMAND]),
            (ARCHIVED.replace("@realDonaldTrump", "@anotherperson"), [DEMAND]),
            (ARCHIVED, ["A similar statement."]),
        ):
            self.assertIsNone(post_proof(dict(url=ARCHIVE), raw, lead, quotes))

import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from second_source.app import create_app
from second_source.graph import ROOT, build, connection, fixture, ingest
from second_source.reading import next_sources


# Expected memberships transcribed from the source ledger independently of the
# graph queries. Each pair is (observation campaigns reached, firsthand campaigns).
CASES = {
    ("higgs", "boson"): {
        "atlas": ({"atlas-data"}, {"atlas-data"}),
        "cern": ({"atlas-data", "cms-data"}, set()),
        "cms": ({"cms-data"}, {"cms-data"}),
    },
    ("metr", "timing"): {
        "wire": ({"cohort"}, set()), "reprint": ({"cohort"}, set()), "ars": ({"cohort"}, set()),
        "paper": ({"cohort"}, {"cohort"}), "overview": ({"cohort"}, {"cohort"}),
    },
    ("m87", "ring"): {
        "nsf": ({"m87-2017"}, set()), "primo": ({"m87-2017"}, set()),
        "imaging": ({"m87-2017"}, {"m87-2017"}),
        "followup": ({"m87-2017", "m87-2018"}, {"m87-2018"}),
    },
}


class ReadingTests(unittest.TestCase):
    def test_every_reading_set_on_the_three_packaged_cases(self):
        for (case, claim), expected in CASES.items():
            with connection(ROOT / "fixtures" / f"{case}.rl", read_only=True) as db:
                for size in range(len(expected) + 1):
                    for read in itertools.combinations(expected, size):
                        with self.subTest(case=case, read=read):
                            result = next_sources(db, claim, read)
                            datasets = set().union(*(expected[key][0] for key in read))
                            firsthand = set().union(*(expected[key][1] for key in read))
                            self.assertEqual((result["datasets"], result["firsthand"]), (len(datasets), len(firsthand)))
                            self.assertEqual({c["id"] for c in result["collections"]}, datasets)
                            self.assertEqual({d["id"] for d in result["candidates"]}, expected.keys() - set(read))
                            for doc in result["candidates"]:
                                origins, accounts = expected[doc["id"]]
                                self.assertEqual((doc["new_datasets"], doc["new_firsthand"]),
                                                 (len(origins - datasets), len(accounts - firsthand)))
                                self.assertEqual({p["id"] for p in doc["proofs"]}, origins)
                                self.assertEqual({p["id"] for p in doc["proofs"] if p["firsthand"]}, accounts)
                                for proof in doc["proofs"]:
                                    self.assertEqual(proof["path"][0]["document"], doc["id"])
                                    self.assertTrue(all(p["text"] and p["url"] for p in proof["path"]))

    def test_priority_changes_the_next_paper_and_reanalysis_gains_neither(self):
        with connection(ROOT / "fixtures/m87.rl", read_only=True) as db:
            result = next_sources(db, "ring", ["nsf"])
            self.assertEqual([d["id"] for d in result["candidates"]], ["followup", "imaging", "primo"])
            result = next_sources(db, "ring", ["nsf"], "firsthand")
            self.assertEqual([d["id"] for d in result["candidates"]], ["imaging", "followup", "primo"])
            primo = result["candidates"][-1]
            self.assertEqual((primo["new_datasets"], primo["new_firsthand"]), (0, 0))
            self.assertIn("2017 data set", primo["proofs"][0]["path"][0]["text"])

    def test_representative_paths_do_not_limit_the_number_of_datasets(self):
        case = fixture("higgs")
        for n in range(12):
            key = f"extra-{n}"
            case["origins"].append({"id": key, "title": f"Additional test collection {n}"})
            case["measurements"][-1]["origins"].append(key)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wide.rl"
            build(path, case)
            with connection(path, read_only=True) as db:
                cms = next(d for d in next_sources(db, "boson", ["cern"])["candidates"] if d["id"] == "cms")
                self.assertEqual((cms["new_datasets"], cms["new_firsthand"], len(cms["proofs"])), (12, 1, 13))

    def test_attestation_is_per_origin_atomic_and_never_inherited(self):
        case = fixture("synthetic")
        # One measurement uses two cohorts, although its authors collected only o1.
        case["measurements"][0]["origins"].append("o2")
        original = case["passages"][0]
        original["firsthand_origins"] = ["o1"]
        case["documents"][1]["primary_report"] = True
        case["passages"][1]["via"] = [original["id"]]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "roles.rl"
            build(path, case)
            with connection(path) as db:
                def credit():
                    result = next_sources(db, "latency")
                    return {doc["id"]: {p["id"] for p in doc["proofs"] if p["firsthand"]}
                            for doc in result["candidates"]}
                ingest(db, case)
                self.assertEqual(credit()["first"], {"o1"})
                self.assertEqual(credit()["analysis"], set())
                original["firsthand_origins"] = ["missing"]
                with self.assertRaisesRegex(ValueError, "Firsthand"):
                    ingest(db, case)
                self.assertEqual(credit()["first"], {"o1"})
                original.pop("firsthand_origins")
                ingest(db, case)
                self.assertEqual(credit()["first"], set())

    def test_cycles_missing_pages_claim_scope_and_bounded_partial_paths(self):
        case = fixture("synthetic")
        for n in range(7):
            name = f"hop-{n}"
            case["documents"].append(dict(id=name, publisher=name, title=name, url="https://example.org/" + name))
            case["passages"].append(dict(id=name, document=name, claim="latency", text=name,
                                         via=["first" if n == 0 else f"hop-{n-1}"]))
        case["passages"].append(dict(id="direct", document="hop-6", claim="latency", text="Another measurement",
                                     reports=["b"]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gaps.rl"
            build(path, case)
            with connection(path) as db:
                db.execute("""MATCH (c:Claim {id:'latency'})
                    CREATE (d:Document {id:'failed', publisher:'Outlet', title:'Failed read', url:'https://example.org/failed'}),
                           (l:Lead {id:'lead', status:'Page unavailable'}), (l)-[:DISCOVERED]->(d), (l)-[:LEAD_FOR]->(c),
                           (:Run {claim:'latency'})-[:FOUND]->(:Discovery)-[:IDENTIFIES]->(:Document
                             {id:'hit', title:'Interrupted source', publisher:'Outlet', url:'https://example.org/hit'})""")
                result = next_sources(db, "latency", ["unknown"])
                docs = {d["id"]: d for d in result["candidates"]}
                self.assertEqual(result["datasets"], 0)
                self.assertNotIn("survey", docs)  # different scoped claim
                for key in ("failed", "hit", "cycle-a", "cycle-b"):
                    self.assertIsNone(docs[key]["new_datasets"])
                    self.assertIsNone(docs[key]["new_firsthand"])
                    self.assertTrue(docs[key]["gaps"])
                self.assertIn("cycle", docs["cycle-a"]["gaps"][0]["reason"].lower())
                self.assertEqual(docs["hop-6"]["new_datasets"], 1)
                self.assertIn("six hops", docs["hop-6"]["gaps"][0]["reason"])

    def test_normal_api_export_offline_command_and_read_only_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            c = create_app(directory, reference_fixtures=False).test_client()
            base = "/api/higgs/next-source?claim=boson"
            original = c.get("/api/higgs/export").data
            result = c.get(base + "&read=atlas&read=cern&read=atlas").json
            self.assertEqual(result["read_ids"], ["atlas", "cern"])
            self.assertEqual((result["datasets"], result["firsthand"]), (2, 1))
            page = c.get("/next-source?case=higgs&claim=boson&read=atlas&read=cern")
            self.assertIn(b'data-gain-firsthand="1"', page.data)
            self.assertIn(b'data-gain-datasets="0"', page.data)
            path = Path(directory) / "download.rl"
            path.write_bytes(c.get("/api/higgs/export").data)
            self.assertEqual(original, path.read_bytes())
            run = subprocess.run([sys.executable, "-m", "second_source.cli", "next-source",
                                  str(path), "boson", "atlas", "cern"],
                                 check=True, capture_output=True, cwd=ROOT)
            self.assertEqual(json.loads(run.stdout), result)
            self.assertEqual(c.get(base + "&read=unknown").status_code, 404)
            self.assertEqual(c.get(base + "&goal=unsupported").status_code, 400)
            self.assertEqual(c.get("/api/higgs/next-source?claim=latency").status_code, 404)
            self.assertEqual(c.get(base + "&read=atlas").json["datasets"], 1)
            self.assertEqual(c.get(base).json["datasets"], 0)

    def test_saved_live_searches_with_no_verified_origin_abstain(self):
        with tempfile.TemporaryDirectory() as directory:
            c = create_app(directory).test_client()
            for case in ("gallery-apophis", "gallery-olympic-beds"):
                result = c.get(f"/api/{case}/next-source").json
                self.assertEqual((result["available"], len(result["candidates"])), (0, 5))
                self.assertTrue(all(d["new_datasets"] is None and d["new_firsthand"] is None
                                    and d["gaps"] for d in result["candidates"]))
                self.assertIn(b"No verified origin found in this investigation.",
                              c.get(f"/next-source?case={case}").data)

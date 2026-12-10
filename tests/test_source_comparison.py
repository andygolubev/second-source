import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from second_source.app import create_app
from second_source.comparison import compare_sources
from second_source.graph import ROOT, build, connection, fixture


class ComparisonTests(unittest.TestCase):
    def test_packaged_cases_and_exported_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = create_app(tmp, reference_fixtures=False).test_client()
            self.assertIn(b'href="/compare"', client.get("/").data)
            self.assertIn(b'HTTP 401', client.get("/compare").data)
            downloaded = client.get("/api/higgs/export")
            self.assertEqual(downloaded.status_code, 200)
            path = Path(tmp) / "download.rl"
            path.write_bytes(downloaded.data)
            for first, second, expected in [
                ("atlas", "cms", (1, 1, 0, 2)),
                ("cern", "atlas", (2, 0, 1, 2)),
                ("atlas", "cern", (1, 1, 1, 2)),
            ]:
                with self.subTest(first=first, second=second):
                    page = client.get("/compare", query_string=dict(case="higgs", claim="boson", first=first, second=second))
                    self.assertEqual(page.status_code, 200)
                    self.assertIn(f'data-gain="{expected[1]}"'.encode(), page.data)
                    with connection(path, read_only=True) as db:
                        result = compare_sources(db, "boson", first, second)
                    self.assertEqual(tuple(result[k] for k in ("baseline", "added", "shared", "total")), expected)
                    self.assertEqual({o["id"] for o in result["origins"]}, {"cms-data", "atlas-data"})
                    for origin in result["origins"]:
                        for proof in origin["proofs"]:
                            step = proof["path"][0]
                            self.assertEqual(step["document"], proof["document"])
                            self.assertTrue(step["text"] and step["url"].startswith("https://"))
            output = subprocess.check_output([sys.executable, "-m", "second_source.cli", "compare",
                                              str(path), "boson", "atlas", "cms"], cwd=ROOT)
            self.assertEqual(json.loads(output)["added"], 1)
            self.assertEqual(downloaded.data, client.get("/api/higgs/export").data)
            for params, code in [({"first":"wire", "second":"wire"}, 400), ({"first":"unknown"}, 404),
                                 ({"claim":"absent"}, 404), ({"case":"missing"}, 404)]:
                self.assertEqual(client.get("/compare", query_string=params).status_code, code)

    def test_shared_data_distinct_analyses_and_unresolved_cycle(self):
        with connection(ROOT/"fixtures"/"synthetic.rl", read_only=True) as db:
            result = compare_sources(db, "latency", "first", "analysis")
            self.assertEqual((result["added"], result["shared"]), (0, 1))
            self.assertEqual(len({p["measurement"] for p in result["origins"][0]["proofs"]}), 2)
            result = compare_sources(db, "latency", "cycle-a", "unknown")
            self.assertEqual((result["added"], result["total"]), (0, 0))
            self.assertEqual(len(result["warnings"]), 2)
            with self.assertRaises(KeyError):
                compare_sources(db, "latency", "first", "survey")
            self.assertFalse(compare_sources(db, "accuracy")["pair"])

    def test_normal_import_recounts_all_origins_beyond_display_limit(self):
        seed = fixture("higgs")
        for n in range(12):
            origin = f"campaign-{n}"
            seed["origins"].append(dict(id=origin, title=origin))
            seed["measurements"][3]["origins"].append(origin)
        # Two routes from one document to the same dataset must count once.
        seed["passages"].append(dict(seed["passages"][1], id="another-cms-excerpt"))
        # One branch continues beyond six hops while another is completely traced.
        for n in range(7):
            seed["passages"].append(dict(id=f"hop-{n}", claim="boson", document="cms",
                text="Synthetic additional attribution", via=[f"hop-{n+1}" if n < 6 else "cms-result"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "higgs.rl"
            build(path, seed)
            with connection(path, read_only=True) as db:
                result = compare_sources(db, "boson", "atlas", "cms")
            self.assertEqual((result["added"], result["total"]), (13, 14))
            self.assertTrue(any("six-hop" in warning for warning in result["warnings"]))
            page = create_app(tmp, reference_fixtures=True).test_client().get("/compare?case=higgs")
            self.assertIn(b'data-gain="13"', page.data)
            self.assertIn(b'six-hop', page.data)

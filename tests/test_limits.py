import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from second_source.graph import ROOT, build, connection, fixture, view


class Boundaries(unittest.TestCase):
    def test_auth_init_preserves_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            init = [sys.executable, str(ROOT / "scripts/auth_init.py")]
            subprocess.run(init, cwd=tmp, check=True)
            key = Path(tmp) / ".auth/tavily_api_key"
            key.write_text("preserve these bytes")
            subprocess.run(init, cwd=tmp, check=True)
            self.assertEqual(key.read_text(), "preserve these bytes")
            self.assertEqual(key.stat().st_mode & 0o777, 0o600)
            self.assertEqual(key.parent.stat().st_mode & 0o777, 0o700)

    def test_frontier_and_unknown_measurement(self):
        case = fixture("synthetic")
        for i in range(7):
            key = "hop-" + str(i)
            case["documents"].append(
                dict(id=key, title=key, url="https://example.org/" + key, publisher=key)
            )
            case["passages"].append(
                dict(
                    id=key,
                    claim="latency",
                    document=key,
                    text=key,
                    why="Synthetic chain",
                    via=["first" if i == 0 else "hop-" + str(i - 1)],
                )
            )
        case["measurements"].append(
            dict(id="undated", title="Unknown cohort", study="s1", origins=[])
        )
        case["passages"][-1]["reports"] = ["undated"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.rl"
            build(path, case)
            with connection(path) as db:
                v = view(db, "latency", passage="hop-6")
                self.assertEqual(
                    v["after"], dict(documents=1, measurements=1, origins=0)
                )
                self.assertIn({"id": "hop-6"}, v["frontier"])
                self.assertTrue(
                    any(p["start"] == "hop-6" for p in v["unresolved_paths"])
                )

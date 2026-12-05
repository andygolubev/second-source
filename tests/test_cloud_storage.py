import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from second_source import cloud_storage
from second_source.graph import build, connection, fixture, rows


class CloudStorageTests(unittest.TestCase):
    def test_closed_file_survives_replacement_container(self):
        objects = {}

        def gateway(request, timeout):
            if not isinstance(request, str):
                name = request.full_url.split("/")[-1]
                objects[name] = request.data
                return io.BytesIO()
            if request == cloud_storage.ARCHIVE:
                return io.BytesIO(json.dumps({"files": list(objects), "cursor": None}).encode())
            return io.BytesIO(objects[request.split("/")[-1]])

        with TemporaryDirectory() as first, TemporaryDirectory() as second, patch.dict(
            os.environ, SECOND_SOURCE_CLOUDFLARE="1", SECOND_SOURCE_DATA=first
        ), patch.object(cloud_storage, "urlopen", side_effect=gateway):
            name = "live-" + "1" * 32 + ".rl"
            path = Path(first, name)
            build(path, fixture("metr"))
            with connection(path) as db:
                db.execute("CREATE (:Checkpoint {marker: 'after mutation'})")
            self.assertEqual(set(objects), {name})
            self.assertEqual(objects[name], path.read_bytes())
            cloud_storage.restore(Path(second))
            with connection(Path(second, name), read_only=True) as db:
                self.assertEqual(rows(db, "MATCH (c:Checkpoint) RETURN c.marker AS marker"),
                                 [{"marker": "after mutation"}])

    def test_runtime_secrets_are_backend_only_files(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "TAVILY_API_KEY": "fixture", "NEBIUS_TOKEN_FACTORY_API_KEY": "fixture",
        }), patch.object(cloud_storage, "Path", return_value=Path(tmp, ".auth")):
            self.assertTrue(cloud_storage.configure_live_keys())
            directory = Path(tmp, ".auth")
            self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
            self.assertEqual({p.name for p in directory.iterdir()},
                             {"tavily_api_key", "nebius_token_factory_api_key"})
            self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in directory.iterdir()))
            self.assertNotIn("TAVILY_API_KEY", os.environ)

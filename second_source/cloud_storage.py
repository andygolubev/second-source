"""Store closed live Relate files through the container's private R2 binding."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ARCHIVE = "http://investigations.internal/files"
CASE_FILE = re.compile(r"live-[0-9a-f]{32}\.rl")
_saved = {}


def checkpoint(path):
    if os.environ.get("SECOND_SOURCE_CLOUDFLARE") != "1":
        return
    path = Path(path)
    if path.parent != Path(os.environ["SECOND_SOURCE_DATA"]) or not CASE_FILE.fullmatch(path.name):
        return
    content = path.read_bytes()
    digest = sha256(content).digest()
    if _saved.get(path) == digest:
        return
    request = Request(f"{ARCHIVE}/{path.name}", data=content, method="PUT")
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30):
                _saved[path] = digest
            return
        except HTTPError as exc:
            if exc.code not in (429, 502, 503, 504) or attempt == 2:
                raise
            sleep(2 ** attempt)


def restore(directory):
    directory.mkdir(parents=True, exist_ok=True)
    url = ARCHIVE
    while url:
        with urlopen(url, timeout=30) as response:
            page = json.load(response)
        for name in page["files"]:
            if not CASE_FILE.fullmatch(name):
                continue
            with TemporaryDirectory(dir=directory) as tmp:
                download = Path(tmp) / name
                with urlopen(f"{ARCHIVE}/{name}", timeout=30) as response, download.open("wb") as output:
                    shutil.copyfileobj(response, output)
                os.replace(download, directory / name)
            _saved[directory / name] = sha256((directory / name).read_bytes()).digest()
        url = ARCHIVE + "?" + urlencode({"cursor": page["cursor"]}) if page["cursor"] else None


def configure_live_keys():
    directory = Path(".auth")
    directory.mkdir(mode=0o700, exist_ok=True)
    for variable in ("TAVILY_API_KEY", "NEBIUS_TOKEN_FACTORY_API_KEY"):
        value = os.environ.pop(variable, "").strip()
        path = directory / variable.lower()
        if value:
            try:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                continue
            with os.fdopen(fd, "w") as output:
                output.write(value)
    return all((directory / name).is_file() and (directory / name).stat().st_size
               for name in ("tavily_api_key", "nebius_token_factory_api_key"))

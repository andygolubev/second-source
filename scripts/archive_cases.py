"""Move saved native cases out of the active directory while the server is stopped."""

import fcntl
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from second_source.graph import ROOT, SEEDS
from second_source.news import NEWS_CASES


def archive_cases(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".owner").open("a") as owner:
        try:
            fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Run make stop before archiving this server’s cases.") from None
        cases = [
            path for path in directory.glob("*.rl")
            if path.stem in (*SEEDS, *NEWS_CASES) or re.fullmatch(r"live-[0-9a-f]{32}", path.stem)
        ]
        if not cases:
            return None, 0
        parent = directory / "archive"
        parent.mkdir(mode=0o700, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive = Path(tempfile.mkdtemp(prefix=stamp + "-", dir=parent))
        for path in cases:
            path.rename(archive / path.name)
        return archive, len(cases)


if __name__ == "__main__":
    directory = Path(os.environ.get("SECOND_SOURCE_DATA", ROOT / "data")).resolve()
    archive, count = archive_cases(directory)
    print(f"Archived {count} cases in {archive}" if archive else "The saved case list is empty.")

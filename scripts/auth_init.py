"""Create missing empty files and preserve all existing contents."""

import os
from pathlib import Path

directory = Path(".auth")
directory.mkdir(mode=0o700, exist_ok=True)
directory.chmod(0o700)
for name in ("tavily_api_key", "nebius_token_factory_api_key"):
    fd = os.open(directory / name, os.O_CREAT | os.O_RDONLY | os.O_NOFOLLOW, 0o600)
    try:
        os.fchmod(fd, 0o600)
    finally:
        os.close(fd)

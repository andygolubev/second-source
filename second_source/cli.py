import argparse
import json
from pathlib import Path
from .graph import build, connection, fixture, view


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    seed = commands.add_parser("seed")
    seed.add_argument("fixture", choices=["metr", "synthetic"])
    seed.add_argument("path", type=Path)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("path", type=Path)
    inspect.add_argument("claim")
    args = parser.parse_args()
    if args.command == "seed":
        build(args.path, fixture(args.fixture))
    else:
        if not args.path.is_file():
            parser.error("Store does not exist")
        with connection(args.path) as db:
            v = view(db, args.claim)
            print(json.dumps({k: v[k] for k in ("claim", "after", "paths")}, indent=2))


if __name__ == "__main__":
    main()

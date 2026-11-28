import argparse
import json
from pathlib import Path
from .graph import SEEDS, build, connection, fixture, view
from .news import NEWS_CASES, ingest_news, news_view


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    seed = commands.add_parser("seed")
    seed.add_argument("fixture", choices=(*SEEDS, *NEWS_CASES))
    seed.add_argument("path", type=Path)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("path", type=Path)
    inspect.add_argument("claim")
    news = commands.add_parser("news")
    news.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.command == "seed":
        if args.fixture in NEWS_CASES:
            build(args.path, fixture(args.fixture), ingest_news)
        else:
            build(args.path, fixture(args.fixture))
    else:
        if not args.path.is_file():
            parser.error("Store does not exist")
        with connection(args.path, read_only=True) as db:
            if args.command == "news":
                result = news_view(db)
                print(json.dumps(result["snapshots"], indent=2))
                return
            v = view(db, args.claim)
            print(json.dumps({k: v[k] for k in ("claim", "after", "paths")}, indent=2))


if __name__ == "__main__":
    main()

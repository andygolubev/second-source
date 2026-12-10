import argparse
import json
from pathlib import Path
from .graph import SEEDS, build, connection, fixture, view
from .comparison import compare_sources
from .reading import next_sources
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
    compare = commands.add_parser("compare", help="Compare the measurement origins behind two documents")
    compare.add_argument("path", type=Path)
    compare.add_argument("claim")
    compare.add_argument("first")
    compare.add_argument("second")
    reading = commands.add_parser("next-source", help="Rank unread documents by the evidence they add")
    reading.add_argument("path", type=Path)
    reading.add_argument("claim")
    reading.add_argument("read", nargs="*", metavar="DOCUMENT")
    reading.add_argument("--goal", choices=("datasets", "firsthand"), default="datasets")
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
            if args.command in ("compare", "next-source"):
                try:
                    if args.command == "next-source":
                        result = next_sources(db, args.claim, args.read, args.goal)
                    else:
                        result = compare_sources(db, args.claim, args.first, args.second)
                except (KeyError, ValueError) as error:
                    parser.error(str(error))
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return
            v = view(db, args.claim)
            print(json.dumps({k: v[k] for k in ("claim", "after", "paths")}, indent=2))


if __name__ == "__main__":
    main()

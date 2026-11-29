"""Run one paid acceptance case, or check its saved result locally with --case."""

import argparse
import json
from urllib.request import Request, urlopen
from uuid import uuid4

CASES = {
    "intel-statement": (
        "On August 7, 2025, Donald Trump publicly called for Intel CEO Lip-Bu Tan to resign.",
        "supported",
    ),
    "intel-firing": (
        "Intel fired Lip-Bu Tan on August 7, 2025.",
        ("inconclusive", "contradicted"),
    ),
    "fda": (
        "In May 2025, U.S. regulators cleared the first blood test to help diagnose Alzheimer’s disease in adults aged 55 and older who show symptoms.",
        "qualified",
    ),
    "dart": (
        "NASA’s DART spacecraft struck the asteroid Dimorphos on September 26, 2022.",
        "supported",
    ),
    "wrong-target": (
        "On September 26, 2022, NASA’s DART spacecraft struck Didymos itself, the larger asteroid in the pair.",
        "contradicted",
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", choices=CASES)
    parser.add_argument(
        "--case", help="Read an existing case without making provider calls"
    )
    args = parser.parse_args()
    question, expected = CASES[args.example]
    base = "http://127.0.0.1:8765"
    case = args.case
    if not case:
        payload = json.dumps({"question": question, "request_id": uuid4().hex}).encode()
        request = Request(
            base + "/api/research",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=600) as response:
            case = json.load(response)["case"]
    with urlopen(f"{base}/api/{case}/view", timeout=15) as response:
        view = json.load(response)
    run = view["runs"][0]
    print(f"{base}/?case={case}#live-map")
    print(f"{len(view['leads'])} pages. {run['stop_reason']}")
    passages = {c["passage"]["id"]: c["passage"] for c in view["candidates"]}
    cited = [passages[pid] for pid in run["passages"]]
    if (
        view["claim"]["title"] != question
        or run["conclusion"] not in ((expected,) if isinstance(expected, str) else expected)
        or not cited
        or not 1 <= len(view["leads"]) <= 5
    ):
        raise SystemExit(
            f"Expected a cited {expected} conclusion for the selected question."
        )
    if args.example == "intel-statement":
        records = view["source_map"]["statement_traces"]
        if not any(r["method"] in ("archive", "direct") and r["evidence_passage"] in run["passages"] for r in records):
            raise SystemExit("The original statement is still unresolved in this run.")
        if "must resign, immediately" not in cited[0]["text"].casefold():
            raise SystemExit("The first citation should open the operative quotation.")
    if args.example == "fda":
        for role, threshold in (("formal_record", "50"), ("announcement", "55")):
            if not any(
                p["source_role"] == role and threshold in p["text"] for p in cited
            ):
                raise SystemExit(f"The cited {role} should establish age {threshold}.")


if __name__ == "__main__":
    main()

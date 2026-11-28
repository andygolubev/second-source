"""Curated Twitter-to-news maps, stored separately from scoped evidence claims."""

from datetime import date
from urllib.parse import urlsplit

from .graph import catalog, node, query, rows, transaction

NEWS_CASES = ("elmo", "star")
RELATIONSHIPS = {"CITES_POST": ("report", "tweet"), "REPUBLISHES": ("copy", "report")}


def ingest_news(db, case):
    sources = {s["id"]: s for s in case["nodes"]}
    if len(sources) != len(case["nodes"]):
        raise ValueError("Duplicate source ID in news fixture")
    editions = set()
    with transaction(db):
        node(
            db,
            "Investigation",
            {k: v for k, v in case.items() if k not in ("nodes", "edges")},
        )
        for item in sources.values():
            date.fromisoformat(item["day"])
            url = urlsplit(item["url"])
            if url.scheme not in ("https", "http") or not url.hostname:
                raise ValueError("A source must have a public web URL")
            node(db, "Source", item)
        for link in case["edges"]:
            kind = link["kind"]
            child, parent = sources[link["child"]], sources[link["parent"]]
            if (child["kind"], parent["kind"]) != RELATIONSHIPS.get(kind) or not link[
                "proof"
            ].strip():
                raise ValueError("Unsupported attribution or missing proof")
            if child["day"] < parent["day"]:
                raise ValueError("Attribution predates its source")
            if kind == "REPUBLISHES":
                if child["id"] in editions:
                    raise ValueError("Edition must name one credited report")
                editions.add(child["id"])
            db.execute(
                f"MATCH (c:Source {{id:$child}}), (p:Source {{id:$parent}}) "
                f"MERGE (c)-[r:{kind}]->(p) SET r.proof=$proof",
                link,
            )
        if editions != {i["id"] for i in sources.values() if i["kind"] == "copy"}:
            raise ValueError("Missing edition credit")


def news_view(db):
    sources = rows(
        db, "MATCH (s:Source) RETURN properties(s) AS item ORDER BY s.day, s.id"
    )
    nodes = [r["item"] for r in sources]
    traces = {}
    for row in rows(db, query("news_paths")):
        traces.setdefault(row["source"], []).append(row["trail"])
    snapshots = {}
    for day in sorted({n["day"] for n in nodes}):
        totals = rows(db, query("news_totals"), day=day)[0]
        snapshots[day] = dict(totals, groups=rows(db, query("news_editions"), day=day))
    return {
        "investigation": catalog(db, "Investigation")[0],
        "nodes": nodes,
        "edges": rows(db, query("news_links")),
        "traces": traces,
        "snapshots": snapshots,
    }

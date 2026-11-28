"""Scoped graph writes and parameterized investigation queries."""

import json
import re
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from functools import lru_cache
import os
import tempfile

import relate

ROOT = Path(__file__).resolve().parents[1]
LOCK = RLock()
SEEDS = ("metr", "synthetic", "social")


@contextmanager
def connection(path, *, read_only=False):
    with LOCK:
        db = relate.connect(str(path), read_only=read_only)
        try:
            yield db
        finally:
            db.close()


@contextmanager
def transaction(db):
    db.autocommit = False
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.autocommit = True


def rows(db, statement, **params):
    return [dict(row) for row in db.execute(statement, params).fetchall()]


@lru_cache
def query(name):
    sql = (ROOT / "queries" / (name + ".cypher")).read_text()
    if sql.startswith("// Include eligible.cypher"):
        return query("eligible") + "\n" + sql.split("\n", 1)[1]
    return sql


def node(db, label, fields):
    # Labels, relationship types and property names originate in application code.
    db.execute(
        f"MERGE (n:{label} {{id:$id}}) SET n += $props",
        {"id": fields["id"], "props": fields},
    )


def edge(db, left, a, kind, right, b):
    result = rows(
        db,
        f"MATCH (a:{left} {{id:$a}}), (b:{right} {{id:$b}}) "
        f"MERGE (a)-[:{kind}]->(b) RETURN count(*) AS total",
        a=a,
        b=b,
    )
    if result[0]["total"] != 1:
        raise ValueError(f"Missing or ambiguous {kind} endpoint")


def document(db, doc):
    node(db, "Publisher", {"id": doc["publisher"], "title": doc["publisher"]})
    node(db, "Document", doc)
    edge(db, "Document", doc["id"], "PUBLISHED_BY", "Publisher", doc["publisher"])


def passage(db, record, publisher, verified=True):
    props = {k: v for k, v in record.items() if k not in ("via", "reports")}
    node(db, "Passage", dict(props, publisher=publisher))
    edge(db, "Passage", props["id"], "IN_DOCUMENT", "Document", props["document"])
    edge(
        db,
        "Passage",
        props["id"],
        "EXPRESSES" if verified else "CANDIDATE_FOR",
        "Claim",
        props["claim"],
    )


def ingest(db, case):
    db.execute("CREATE INDEX claim_id IF NOT EXISTS FOR (c:Claim) ON (c.id)")
    db.execute(
        "CREATE FULLTEXT INDEX passage_text IF NOT EXISTS FOR (p:Passage) ON EACH [p.text]"
    )
    with transaction(db):
        owners = rows(db, "MATCH (i:Investigation) RETURN i.id AS id")
        if any(owner["id"] != case["id"] for owner in owners):
            raise ValueError("Import belongs to another investigation")
        node(db, "Investigation", {k: case[k] for k in ("id", "kind", "title")})
        for label, key in [
            ("Claim", "claims"),
            ("Origin", "origins"),
            ("Study", "studies"),
        ]:
            for record in case[key]:
                node(db, label, record)
        for study in case["studies"]:
            if study.get("related"):
                edge(db, "Claim", study["related"], "RELATED_TO", "Study", study["id"])
        for m in case["measurements"]:
            node(db, "Measurement", {"id": m["id"], "title": m["title"]})
            edge(db, "Measurement", m["id"], "FROM_STUDY", "Study", m["study"])
            for origin in m["origins"]:
                edge(db, "Measurement", m["id"], "USES", "Origin", origin)
        publishers = {}
        for d in case["documents"]:
            document(db, d)
            publishers[d["id"]] = d["publisher"]
        for p in case["passages"]:
            passage(db, p, publishers[p["document"]])
        scopes = {p["id"]: p["claim"] for p in case["passages"]}
        for p in case["passages"]:
            for target in p.get("via", []):
                if scopes[target] != p["claim"]:
                    raise ValueError("Attribution must address the same scoped claim")
                edge(db, "Passage", p["id"], "ATTRIBUTES_TO", "Passage", target)
            for target in p.get("reports", []):
                edge(db, "Passage", p["id"], "REPORTS", "Measurement", target)
        for quote in case.get("quote_posts", []):
            linked = rows(
                db,
                """MATCH (later:Passage {id:$later})-[:IN_DOCUMENT]->(post:Document)
                   MATCH (earlier:Passage {id:$earlier})-[:IN_DOCUMENT]->(original:Document)
                   WHERE post.quoted_uri = original.uri AND post.quoted_cid = original.cid
                     AND earlier.text CONTAINS $before_phrase AND later.text CONTAINS $after_phrase
                   MERGE (later)-[link:QUOTES_POST]->(earlier)
                   SET link.change=$change, link.note=$note,
                       link.before_phrase=$before_phrase, link.after_phrase=$after_phrase
                   RETURN later.id AS id""",
                **quote,
            )
            if len(linked) != 1:
                raise ValueError("Quote-post reference or annotated passage text did not match")


def build(path, case, importer=ingest):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as d:
        tmp = Path(d) / "case.rl"
        with connection(tmp) as db:
            importer(db, case)
        os.replace(tmp, path)


def fixture(name):
    return json.loads((ROOT / "fixtures" / (name + ".json")).read_text())


def filters(claim, **overrides):
    return dict(
        {
            "claim": claim,
            "passage": "",
            "documents": [],
            "publishers": [],
            "studies": [],
            "origins": [],
            "limit": 10,
        },
        **overrides,
    )


def counts(db, params):
    return {
        **rows(db, query("coverage"), **params)[0],
        **rows(db, query("count"), **params)[0],
    }


def catalog(db, label):
    return [
        r["item"]
        for r in rows(
            db, f"MATCH (n:{label}) RETURN properties(n) AS item ORDER BY n.id"
        )
    ]


def research_findings(db, claim, verified_origins, candidates):
    runs = rows(db, query("research_runs"), claim=claim)
    # An editor can compare reports. Only traced collections establish independence.
    if verified_origins >= 2:
        return runs
    passages = {row["passage"]["id"]: row["passage"] for row in candidates}
    plural_origins = re.compile(
        r"\b(?:multiple|several|two|three|four|five|[2-5]) independent (?:accounts|sources|studies|observations|reports|collections)\b",
        re.IGNORECASE,
    )
    for run in runs:
        if run["conclusion"] in ("supported", "qualified", "contradicted") and plural_origins.search(run["stop_reason"] or ""):
            expected = {"supported": "supports", "qualified": "qualifies", "contradicted": "contradicts"}[run["conclusion"]]
            cited = [passages[pid] for pid in run["passages"] if pid in passages]
            run["stop_reason"] = next(
                (p["explanation"] for p in cited if p.get("verdict") == expected and p.get("explanation")
                 and not plural_origins.search(p["explanation"])),
                "See the cited passages for the evidence behind this finding.",
            )
    return runs


def view(db, claim, **options):
    base = filters(claim)
    params = filters(claim, **options)
    claims = catalog(db, "Claim")
    selected = next((c for c in claims if c["id"] == claim), None)
    if not selected:
        raise KeyError("Unknown claim")
    before, after = counts(db, base), counts(db, params)
    passages = rows(db, query("passages"), claim=claim)
    supported = {r["id"] for r in rows(db, query("supported"), **base)}
    unresolved = [
        p["passage"]["id"] for p in passages if p["passage"]["id"] not in supported
    ]
    leads = rows(
        db,
        "MATCH (:Claim {id:$claim})<-[:LEAD_FOR]-(l:Lead)-[:DISCOVERED]->(d:Document) RETURN d {.*, status:l.status} AS doc ORDER BY d.id",
        claim=claim,
    )
    for lead in leads:
        doc = lead["doc"]
        status = doc.get("status") or ""
        if status.startswith("Pending review"):
            doc["status"] = status.replace("Pending review", "Earlier search · unassessed", 1)
    candidates = rows(
        db,
        "MATCH (p:Passage)-[:CANDIDATE_FOR]->(:Claim {id:$claim}) RETURN properties(p) AS passage ORDER BY p.id",
        claim=claim,
    )
    branches = rows(db, query("unresolved"), claim=claim)
    gap = rows(db, query("gap"), claim=claim, branches=len(branches))
    investigation = catalog(db, "Investigation")[0]
    source_map = None
    if investigation["kind"] == "Live":
        source_map = {
            "discoveries": rows(db, query("live_discoveries"), claim=claim),
            "matches": rows(db, query("live_map_passages"), claim=claim),
            "evidence": rows(db, query("live_passage_evidence"), **params),
            "links": rows(db, query("live_map_links"), claim=claim),
            "attributions": rows(db, query("live_map_attributions"), claim=claim),
        }
    return dict(
        investigation=investigation,
        source_map=source_map,
        claims=claims,
        claim=selected,
        before=before,
        after=after,
        paths=rows(db, query("trace"), **params),
        passages=passages,
        unresolved=unresolved,
        unresolved_paths=branches,
        leads=leads,
        candidates=candidates,
        wording=rows(db, query("wording"), claim=claim),
        gap=gap,
        frontier=rows(db, query("frontier"), **params),
        measurements=rows(
            db,
            query("eligible")
            + " RETURN DISTINCT m.id AS id, m.title AS title ORDER BY title",
            **base,
        ),
        studies=catalog(db, "Study"),
        origins=catalog(db, "Origin"),
        runs=research_findings(db, claim, before["origins"], candidates),
        related=rows(
            db,
            "MATCH (:Claim {id:$claim})-[:RELATED_TO]->(s) RETURN s.title AS title",
            claim=claim,
        ),
    )


def dependents(db, label, target):
    key = {"Study": "studies", "Origin": "origins"}[label]
    affected = rows(db, query("dependents"), label=label, target=target)
    for claim in affected:
        claim["before"] = counts(db, filters(claim["id"]))["origins"]
        claim["after"] = counts(db, filters(claim["id"], **{key: [target]}))["origins"]
    return affected

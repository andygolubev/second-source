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

from .provenance import clean_excerpt, dismissal_gap, norm, passage_rank
from .evidence_note import make_note
from .cloud_storage import checkpoint

ROOT = Path(__file__).resolve().parents[1]
LOCK = RLock()
SEEDS = ("metr", "synthetic", "social", "higgs", "m87")


@contextmanager
def connection(path, *, read_only=False):
    with LOCK:
        db = relate.connect(str(path), read_only=read_only)
        try:
            yield db
        finally:
            db.close()
            if not read_only:
                checkpoint(path)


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


def reporting_source(db, doc_id, reporter):
    node(db, "Publisher", {"id": reporter, "title": reporter})
    # A newly retrieved byline can replace an earlier publisher fallback.
    db.execute("MATCH (:Document {id:$doc})-[old:REPORTED_BY]->(p:Publisher) "
               "WHERE p.id <> $reporter DELETE old", {"doc": doc_id, "reporter": reporter})
    edge(db, "Document", doc_id, "REPORTED_BY", "Publisher", reporter)


def document(db, doc):
    node(db, "Publisher", {"id": doc["publisher"], "title": doc["publisher"]})
    node(db, "Document", doc)
    edge(db, "Document", doc["id"], "PUBLISHED_BY", "Publisher", doc["publisher"])
    if doc.get("reporter"):
        reporting_source(db, doc["id"], doc["reporter"])


def passage(db, record, publisher, verified=True):
    props = {k: v for k, v in record.items() if k not in ("via", "reports", "firsthand_origins")}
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
        # Reimporting an edited passage also replaces its firsthand attestations.
        db.execute("MATCH (p:Passage)-[r:FIRSTHAND_FOR]->(:Origin) WHERE p.id IN $ids DELETE r",
                   {"ids": list(scopes)})
        for p in case["passages"]:
            for target in p.get("via", []):
                if scopes[target] != p["claim"]:
                    raise ValueError("Attribution must address the same scoped claim")
                edge(db, "Passage", p["id"], "ATTRIBUTES_TO", "Passage", target)
            for target in p.get("reports", []):
                edge(db, "Passage", p["id"], "REPORTS", "Measurement", target)
            if origins := p.get("firsthand_origins"):
                attested = rows(db, """
                    MATCH (p:Passage {id:$id})-[:REPORTS]->(m:Measurement)-[:USES]->(o:Origin)
                    WHERE m.id IN $reports AND o.id IN $origins
                    WITH DISTINCT p, o
                    MERGE (p)-[:FIRSTHAND_FOR]->(o)
                    RETURN o.id AS id
                    """, id=p["id"], reports=p.get("reports", []), origins=origins)
                if {o["id"] for o in attested} != set(origins):
                    raise ValueError("Firsthand origins must belong to measurements reported directly by the passage")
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
        with LOCK:
            os.replace(tmp, path)
            checkpoint(path)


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


def research_findings(db, claim, question, candidates, traces):
    runs = rows(db, query("research_runs"), claim=claim)
    passages = {r["passage"]["id"]: r["passage"] for r in candidates}
    for run in runs:
        sources = {
            r["document"]: r["reporter"]
            for r in rows(db, query("cited_sources"), ids=run["passages"])
        }
        cited = [passages[pid] for pid in run["passages"] if pid in passages]
        relevant = [t for t in traces if t["document"] in sources]
        proofs = [t for t in relevant if t["evidence_document"] in sources]
        reporters = {
            v
            for k, v in sources.items()
            if k not in {t["evidence_document"] for t in proofs}
        }
        run.update(cited_documents=len(sources), reporting_sources=sorted(reporters))
        if not cited or run["stop_kind"] == "error":
            continue
        trace = next(
            (t for t in relevant if t["passage"] in run["passages"]),
            next(iter(relevant), None),
        )
        words = trace["words"] if trace else ""
        expected = {"supported": "supports", "qualified": "qualifies", "contradicted": "contradicts"}.get(run["conclusion"])
        # A planner can cite a caption on a page that also supplies the actual result.
        # Improve the quotation only within the already cited document and assessed scope.
        if expected and not trace:
            for doc_id in sources:
                cited_here = [p for p in cited if p["document"] == doc_id]
                checked = [p for p in passages.values() if p["document"] == doc_id and p.get("verdict") == expected]
                if cited_here and checked:
                    best = max(checked, key=lambda p: passage_rank(p["text"], question))
                    if passage_rank(best["text"], question) > max(passage_rank(p["text"], question) for p in cited_here):
                        cited.append(best)
                        run["passages"] = [best["id"], *run["passages"]]
        ranked = sorted(
            cited, key=lambda p: passage_rank(p["text"], question, words), reverse=True
        )
        if (
            any(dismissal_gap(question, p["text"]) for p in ranked)
            and not any(
                p.get("verdict") == "supports"
                and not dismissal_gap(question, p["text"])
                for p in ranked
            )
            and run["conclusion"] in ("supported", "qualified")
        ):
            run.update(
                conclusion="inconclusive",
                stop_reason="The sources describe a request to resign. They do not establish a dismissal.",
            )
        if run["conclusion"] not in ("supported", "qualified", "contradicted"):
            continue
        if trace:
            proofs = [t for t in proofs if t["id"] == trace["id"]]
            proof = next(
                (t for t in proofs if t["method"] == "direct"), next(iter(proofs), None)
            )
            # Lead and proof refer to exact passages on the displayed editions.
            # Promote the contextual quotation even for older stored findings.
            ids = [trace["passage"], *(t["evidence_passage"] for t in proofs)]
            run["passages"] = list(
                dict.fromkeys(
                    [
                        *ids,
                        *(
                            p["id"]
                            for p in ranked
                            if p["document"] != trace["document"]
                        ),
                    ]
                )
            )
            if run["conclusion"] == "supported":
                reporter = sources[trace["document"]]
                sentence = f"{reporter} attributes “{words}” to {trace['speaker']} on {trace['platform']}."
                if proof:
                    method = (
                        "The original post"
                        if proof["method"] == "direct"
                        else "An archive linking to the original post"
                    )
                    if trace["document"] == proof["evidence_document"]:
                        sentence = f"{trace['speaker']} wrote “{words}” on {trace['platform']}."
                    sentence += (
                        f" {method} gives the publication time as {proof['timestamp']}."
                    )
                    if proof["method"] == "archive":
                        sentence += " Direct verification remains open."
                else:
                    count = (
                        "one supporting document"
                        if len(sources) == 1
                        else f"{len(sources)} cited documents"
                    )
                    sentence += f" This investigation found {count} and has yet to verify the original post."
                run["stop_reason"] = sentence
                continue
        if (
            len(sources) == 1
            or len(reporters) < len(sources)
            or re.search(r"\bindependen(?:t|tly)\b", run["stop_reason"] or "", re.I)
        ):
            expected = {
                "supported": "supports",
                "qualified": "qualifies",
                "contradicted": "contradicts",
            }[run["conclusion"]]
            best = next((p for p in ranked if p.get("verdict") == expected), ranked[0])
            reason = best.get("explanation") or ""
            run["stop_reason"] = (
                reason
                if reason
                and not re.search(
                    r"independen|corroborat|multiple (?:outlets|reports|sources)",
                    reason,
                    re.I,
                )
                else f"{sources[best['document']]} reports “{clean_excerpt(best['text'])}”."
            )
            run["passages"] = [p["id"] for p in ranked]
            if len(reporters) == 1 and len(sources) > 1:
                run["stop_reason"] += (
                    f" The {len(sources)} cited documents credit one reporting source, {next(iter(reporters))}."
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
        "MATCH (:Claim {id:$claim})<-[:CANDIDATE_FOR]-(p:Passage)-[:IN_DOCUMENT]->(d:Document) "
        "RETURN properties(p) AS passage, properties(d) AS source ORDER BY p.id",
        claim=claim,
    )
    traces = rows(db, query("post_leads"), claim=claim)
    for row in candidates:
        row["passage"]["text"] = clean_excerpt(row["passage"]["text"])
    by_id = {row["passage"]["id"]: row["passage"] for row in candidates}
    titles = {row["doc"]["id"]: norm(row["doc"]["title"]) for row in leads}
    for trace in traces:
        selected_quote = by_id.get(trace["passage"])
        if selected_quote is None:
            continue
        # Legacy social pages sometimes stored contiguous sentences separately.
        # Show adjacent context only when the stored edition confirms that order.
        for other in by_id.values():
            if other["id"] != selected_quote["id"] and other["document"] == trace["document"]:
                if other["text"] + " " + selected_quote["text"] in titles.get(other["document"], ""):
                    selected_quote["context_before"] = other["text"]
                    break
    branches = rows(db, query("unresolved"), claim=claim)
    gap = rows(db, query("gap"), claim=claim, branches=len(branches))
    investigation = catalog(db, "Investigation")[0]
    evidence = rows(db, query("live_passage_evidence"), **params)
    reporting = rows(db, query("reporting_groups"), **params)
    records = [*passages, *candidates]
    runs = research_findings(db, claim, selected["title"], records, traces)
    statements = rows(db, query("statement_counts"), **params)[0]
    frontier = rows(db, query("frontier"), **params)
    source_map = None
    if investigation["kind"] == "Live":
        source_map = {
            "discoveries": rows(db, query("live_discoveries"), claim=claim),
            "matches": rows(db, query("live_map_passages"), claim=claim),
            "statement_traces": traces,
            "statement_counts": statements,
            "reporting_groups": reporting,
            "evidence": evidence,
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
        evidence_note=make_note(selected, params, records, evidence, after, reporting,
                                runs, traces, statements, frontier),
        paths=rows(db, query("trace"), **params),
        passages=passages,
        unresolved=unresolved,
        unresolved_paths=branches,
        leads=leads,
        candidates=candidates,
        wording=rows(db, query("wording"), claim=claim),
        gap=gap,
        frontier=frontier,
        measurements=rows(
            db,
            query("eligible")
            + " RETURN DISTINCT m.id AS id, m.title AS title ORDER BY title",
            **base,
        ),
        studies=catalog(db, "Study"),
        origins=catalog(db, "Origin"),
        runs=runs,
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

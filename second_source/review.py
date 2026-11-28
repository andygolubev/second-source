"""Human review of a matched quotation in a live case."""

from typing import Annotated, Literal

from flask import jsonify, request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from .graph import connection, edge, filters, node, query, rows, transaction
from .live import identity

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    passage: Short
    claim: Short
    reason: Short
    mode: Literal["existing", "analysis", "passage"]
    measurement: Short = ""
    via: Short = ""
    study: str = Field(default="", max_length=400)
    collection: str = Field(default="", max_length=400)
    separate: bool = False


def named(db, label, title, scope=""):
    title = title.strip()
    if not title:
        raise ValueError("Supply a study and an identifiable observation collection")
    matches = rows(
        db,
        f"MATCH (n:{label}) WHERE toLower(n.title)=toLower($title) RETURN n.id AS id",
        title=title,
    )
    if matches:
        return matches[0]["id"]
    key = identity(label, scope, title.casefold())
    node(db, label, dict(id=key, title=title))
    return key


def confirm(db, review):
    found = rows(
        db,
        "MATCH (p:Passage {id:$pid})-[r:CANDIDATE_FOR]->(c:Claim {id:$cid}) RETURN p.document AS doc",
        pid=review.passage,
        cid=review.claim,
    )
    if not found:
        raise ValueError("This candidate is unavailable or already reviewed")
    if review.mode == "passage":
        targets = rows(
            db,
            "MATCH (p:Passage {id:$via})-[:EXPRESSES]->(:Claim {id:$claim}) RETURN p.id AS id",
            via=review.via,
            claim=review.claim,
        )
        if not targets:
            raise ValueError("Choose a reviewed passage for this scoped claim")
        edge(db, "Passage", review.passage, "ATTRIBUTES_TO", "Passage", review.via)
    elif review.mode == "existing":
        known = rows(
            db,
            query("eligible") + " RETURN DISTINCT m.id AS id",
            **filters(review.claim),
        )
        if review.measurement not in {r["id"] for r in known}:
            raise ValueError("Choose an existing measurement supporting this claim")
        m = review.measurement
    else:
        if not review.measurement:
            raise ValueError("Name the measurement")
        study = named(db, "Study", review.study)
        collections = rows(db, "MATCH (o:Origin) RETURN o.id AS id,o.title AS title")
        existing = next(
            (
                r
                for r in collections
                if r["title"].casefold() == review.collection.strip().casefold()
            ),
            None,
        )
        if not existing and not review.separate:
            raise ValueError(
                "Confirm the source identifies a separately collected body of observations"
            )
        origin = named(db, "Origin", review.collection)
        m = identity("Measurement", study, review.measurement.casefold(), review.claim)
        node(db, "Measurement", dict(id=m, title=review.measurement))
        edge(db, "Measurement", m, "FROM_STUDY", "Study", study)
        edge(db, "Measurement", m, "USES", "Origin", origin)
    if review.mode != "passage":
        edge(db, "Passage", review.passage, "REPORTS", "Measurement", m)
    edge(db, "Passage", review.passage, "EXPRESSES", "Claim", review.claim)
    db.execute(
        "MATCH (p:Passage {id:$pid})-[r:CANDIDATE_FOR]->(:Claim {id:$cid}) DELETE r",
        dict(pid=review.passage, cid=review.claim),
    )
    node(
        db,
        "Passage",
        dict(id=review.passage, why=review.reason, status="Human reviewed"),
    )
    doc = found[0]["doc"]
    pending = rows(
        db,
        "MATCH (p:Passage {document:$doc})-[:CANDIDATE_FOR]->(:Claim {id:$cid}) RETURN count(p) AS n",
        doc=doc,
        cid=review.claim,
    )[0]["n"]
    if not pending:
        node(db, "Lead", dict(id=identity(review.claim, doc), status="Reviewed"))


def register_review(app, store, live):
    @app.post("/api/<case>/review")
    def review(case):
        if not live or not case.startswith("live-"):
            return jsonify(error="Review requires a live investigation"), 403
        if request.headers.get("Origin") not in (None, request.host_url.rstrip("/")):
            return jsonify(error="Cross-origin review request"), 403
        try:
            record = Review.model_validate(request.get_json())
            with connection(store(case)) as db, transaction(db):
                confirm(db, record)
        except ValidationError:
            return jsonify(
                error="Supply the passage, scoped claim and review decision"
            ), 400
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        return jsonify(status="Reviewed")

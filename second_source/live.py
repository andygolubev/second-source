"""Bounded discovery and source-grounded assessment of live claims."""

import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from flask import abort, jsonify, request

from .assessment import assess, excerpt_choices, judge_model, norm
from .graph import (
    LOCK,
    build,
    catalog,
    connection,
    counts,
    document,
    edge,
    filters,
    node,
    passage,
    query,
    rows,
    transaction,
)
from .planner import decide

BUSY = Lock()


class ResearchError(Exception):
    pass


class ResearchActivity:
    """Bounded, request-local progress for the browser while the POST is running."""

    def __init__(self):
        self.lock = Lock()
        self.steps = []

    def start(self, service, action, detail=""):
        with self.lock:
            self.steps.append(
                dict(
                    service=service,
                    action=action,
                    detail=detail,
                    state="running",
                    result="",
                )
            )

    def finish(self, result, state="done"):
        with self.lock:
            self.steps[-1].update(state=state, result=result)

    def snapshot(self):
        with self.lock:
            return [step.copy() for step in self.steps]


def identity(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[
        :32
    ]


def estimated_page_day(value):
    """Tavily may report either a publication date or a last update."""
    if not isinstance(value, str) or len(value) > 100:
        return None
    try:
        date = datetime.fromisoformat(value)
    except ValueError:
        try:
            date = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    return date.date().isoformat()


def urlkey(url):
    if not isinstance(url, str) or len(url) > 2048:
        return ""
    try:
        u = urlsplit(url)
        if (
            u.scheme not in ("http", "https")
            or not u.hostname
            or u.username
            or u.password
        ):
            return ""
        return urlunsplit((u.scheme, u.netloc.lower(), u.path or "/", u.query, ""))
    except ValueError:
        return ""


def limit(name, default, maximum):
    return max(1, min(maximum, int(os.environ.get(name, default))))


def keys():
    out = []
    for env, name in [
        ("TAVILY_KEY_FILE", "tavily_api_key"),
        ("NEBIUS_KEY_FILE", "nebius_token_factory_api_key"),
    ]:
        path = Path(os.environ.get(env, str(Path(".auth") / name)))
        try:
            value = path.read_text().strip()
        except OSError:
            value = ""
        if not value:
            raise ResearchError(
                "Live search needs both local key files. See the live research setup in the README."
            )
        out.append(value)
    return out


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post(url, key, payload):
    req = Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    try:
        with build_opener(NoRedirect).open(
            req, timeout=limit("RESEARCH_TIMEOUT", 35, 60)
        ) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ResearchError("Provider response exceeded size limit")
            result = json.loads(body)
            if not isinstance(result, dict):
                raise ResearchError("Invalid provider response")
            return result
    except HTTPError as exc:
        raise ResearchError("Provider HTTP " + str(exc.code)) from None
    except (OSError, ValueError) as exc:
        raise ResearchError(
            "Provider request failed (" + type(exc).__name__ + ")"
        ) from None


def calls_used(db, kind):
    return rows(
        db, "MATCH (u:Invocation {kind:$kind}) RETURN count(u) AS used", kind=kind
    )[0]["used"]


def consume(db, kind, maximum):
    if calls_used(db, kind) >= maximum:
        raise ResearchError(
            kind.capitalize() + " budget exhausted for this investigation"
        )
    node(db, "Invocation", {"id": uuid.uuid4().hex, "kind": kind})


def matched_links(quote, page_url):
    """Read explicit Markdown links in the verified quote without fetching their targets."""
    links = {}
    for label, target in re.findall(r"(?<!!)\[([^\]\n]{1,250})\]\(([^\s()]+)\)", quote):
        if target.startswith("#"):
            continue
        try:
            url = urlkey(urljoin(page_url, target))
        except ValueError:
            continue
        if url and url != urlkey(page_url):
            links[url] = label
    return links


def read_page(path, doc, claim, question, credentials, activity, send, model_limit):
    tv, nb = credentials
    docid = doc["id"]
    leadid = identity(claim, docid)
    source = f"{urlsplit(doc['url']).hostname} · {doc['title']}"
    activity.start("Tavily", "Reading the page", source)
    result = send(
        "https://api.tavily.com/extract",
        tv,
        {"urls": [doc["url"]], "extract_depth": "basic"},
    )
    extracted = next(
        (
            r
            for r in result.get("results", [])
            if isinstance(r, dict) and urlkey(r.get("url")) == urlkey(doc["url"])
        ),
        {},
    )
    raw = extracted.get("raw_content")
    if not isinstance(raw, str) or len(norm(raw)) < 40:
        raise ResearchError("Unresolved · insufficient page text")
    activity.finish("Page text retrieved")
    activity.start("Nebius", "Assessing the evidence", source)
    with connection(path) as db:
        consume(db, "model", model_limit)
    try:
        assessment, findings, rejected = assess(
            excerpt_choices(raw, question), doc, question, nb, send
        )
    except (ValueError, KeyError, TypeError, IndexError):
        raise ResearchError("Inconclusive · invalid passage assessment") from None
    status = "Assessed" if findings else "Inconclusive · no relevant passage"
    if rejected:
        status += f" · {rejected} invalid excerpt reference(s)"
    with connection(path) as db, transaction(db):
        node(
            db,
            "Document",
            dict(id=docid, content_group=identity(norm(raw))),
        )
        for c, quote in findings:
            p = dict(
                id=identity(claim, docid, norm(quote)),
                claim=claim,
                document=docid,
                text=quote,
                why=c.attribution,
                proposed_attribution=c.attribution,
                scope=c.scope,
                verdict=c.verdict,
                explanation=c.reason,
                source_role=assessment.role,
                assessor=judge_model(),
                fingerprint=identity(norm(quote)),
                status="Automatically assessed",
            )
            passage(db, p, doc["publisher"], verified=False)
            for url, label in matched_links(quote, doc["url"]).items():
                target = identity("WebReference", url)
                node(db, "WebReference", {"id": target, "url": url})
                db.execute(
                    "MATCH (p:Passage {id:$passage}), (u:WebReference {id:$target}) "
                    "MERGE (p)-[l:LINKS_TO]->(u) SET l.label=$label",
                    {"passage": p["id"], "target": target, "label": label},
                )
        node(
            db,
            "Lead",
            dict(id=leadid, status=status),
        )
    activity.finish(f"{len(findings)} passage(s) assessed")
    return assessment.followup_query.strip(), bool(findings)


def shortlist_pages(db, claim, results):
    known = {}
    for doc in catalog(db, "Document"):
        url = urlkey(doc["url"])
        known[url] = doc
        canonical = urlkey(doc.get("canonical"))
        if canonical and urlsplit(canonical).netloc == urlsplit(url).netloc:
            known[canonical] = doc
    completed = {
        r["document"]
        for r in rows(
            db,
            "MATCH (:Claim {id:$claim})<-[:LEAD_FOR]-(l:Lead)-[:DISCOVERED]->(d:Document) "
            "WHERE l.status STARTS WITH 'Assessed' OR l.status STARTS WITH 'Pending review' OR l.status STARTS WITH 'Reviewed' RETURN d.id AS document",
            claim=claim,
        )
    }
    pages = {}
    for item in results:
        if not isinstance(item, dict) or not (url := urlkey(item.get("url"))):
            continue
        canonical = urlkey(item.get("canonical_url"))
        edition = (
            canonical
            if canonical and urlsplit(url).netloc == urlsplit(canonical).netloc
            else url
        )
        doc = known.get(url) or known.get(edition)
        if not doc:
            doc = dict(
                id=identity(edition),
                url=item["url"],
                publisher=urlsplit(url).hostname,
                title=str(item.get("title") or url)[:400],
            )
        known[url] = known[edition] = doc
        if doc["id"] in completed:
            continue
        if canonical:
            doc["canonical"] = canonical
        estimated = estimated_page_day(item.get("published_date"))
        if estimated and not doc.get("date"):
            doc["estimated_page_date"] = estimated
        page = pages.setdefault(
            doc["id"],
            {"doc": doc, "urls": {}, "snippet": str(item.get("content") or "")[:500]},
        )
        page["urls"][item["url"]] = canonical
    return {f"S{i}": page for i, page in enumerate(pages.values(), 1)}


def admit_page(db, page, claim, run, page_limit, selection_reason):
    # Reserve the read and publish exactly one selected edition in the same transaction.
    consume(db, "page", page_limit)
    now = datetime.now(timezone.utc).isoformat()
    doc = page["doc"]
    doc.setdefault("retrieved", now)
    document(db, doc)
    for original, canonical in page["urls"].items():
        hit = identity(run, original)
        node(
            db,
            "Discovery",
            dict(
                id=hit,
                url=original,
                canonical=canonical,
                retrieved=now,
                selection_reason=selection_reason,
            ),
        )
        edge(db, "Run", run, "FOUND", "Discovery", hit)
        edge(db, "Discovery", hit, "IDENTIFIES", "Document", doc["id"])
    lead = identity(claim, doc["id"])
    node(
        db,
        "Lead",
        dict(id=lead, document=doc["id"], claim=claim, status="Awaiting extraction"),
    )
    edge(db, "Lead", lead, "LEAD_FOR", "Claim", claim)
    edge(db, "Lead", lead, "DISCOVERED", "Document", doc["id"])


def capacity(db, page_limit, model_limit):
    admitted = rows(
        db, "MATCH (:Lead)-[:DISCOVERED]->(d:Document) RETURN count(DISTINCT d.id) AS n"
    )[0]["n"]
    if admitted >= page_limit:
        return (
            0,
            f"This investigation reached its limit of {page_limit} live source{'s' if page_limit != 1 else ''}.",
        )
    reads = page_limit - calls_used(db, "page")
    if reads <= 0:
        return 0, "The page-read budget was used, including unsuccessful attempts."
    checks = model_limit - calls_used(db, "model")
    if checks <= 0:
        return 0, "The quotation-check budget was used."
    return min(page_limit - admitted, reads, checks), ""


def fda_device_scope(question):
    return (
        re.search(r"\b(clear(?:ed|ance)|authorized|approved)\b", question, re.IGNORECASE)
        and re.search(r"\b(FDA|U\.?S\.?|United States)\b", question, re.IGNORECASE)
        and re.search(r"\b(tests?|devices?|diagnos\w*)\b", question, re.IGNORECASE)
    )


def fda_record(url):
    parsed = urlsplit(url)
    return (
        parsed.hostname == "www.accessdata.fda.gov"
        and "/cdrh_docs/" in parsed.path.lower()
    )


def discover(
    path,
    claim,
    question,
    credentials,
    activity,
    send,
    page_limit,
    *,
    targeted=False,
    domains=(),
):
    activity.start(
        "Tavily",
        "Looking for the original record" if targeted else "Searching the web",
        question if targeted else "",
    )
    with connection(path) as db:
        consume(db, "search", limit("RESEARCH_SEARCHES", 2, 5))
    payload = dict(
        query=question[:400],
        max_results=page_limit,
        search_depth="basic",
        include_published_date=True,
    )
    if domains:
        payload["include_domains"] = list(domains)
    response = send("https://api.tavily.com/search", credentials[0], payload)
    results = response.get("results")
    if not isinstance(results, list):
        raise ResearchError("Invalid response from web search")
    with connection(path) as db:
        pool = shortlist_pages(db, claim, results[:page_limit])
    activity.finish(f"{len(pool)} candidate pages to consider")
    return pool


def research(path, claim, question, run, credentials, activity, send=post):
    page_limit = limit("RESEARCH_PAGES", 5, 5)
    model_limit = limit("RESEARCH_MODEL_CALLS", 5, 5)
    planner_limit = limit("RESEARCH_PLANNER_CALLS", 7, 10)
    with connection(path) as db:
        selected_claim = rows(
            db,
            "MATCH (c:Claim {id:$claim}) RETURN c.title AS title, c.scope AS scope",
            claim=claim,
        )[0]
        subject = selected_claim["title"]
        if selected_claim["scope"] and selected_claim["scope"] != subject:
            subject += " — " + selected_claim["scope"]
        existing = rows(
            db, "MATCH (r:Run {id:$run}) RETURN r.status AS status", run=run
        )
        if existing:
            return existing[0]["status"]
        node(
            db,
            "Run",
            dict(
                id=run,
                claim=claim,
                question=question,
                status="Searching",
                started=datetime.now(timezone.utc).isoformat(),
            ),
        )
    status = "Completed"
    stop_kind = "exhausted"
    stop_passages = []
    corrections = {}
    conclusion = "inconclusive"
    cap_reason = ""
    try:
        with connection(path) as db:
            slots, reason = capacity(db, page_limit, model_limit)
            if not slots:
                node(
                    db,
                    "Run",
                    dict(id=run, status=status, stop_reason=reason, stop_kind="limit"),
                )
                activity.start("Investigation", "Checking the investigation limit")
                activity.finish(reason)
                return status
        pool = discover(path, claim, question, credentials, activity, send, page_limit)
        shortlisted = {page["doc"]["id"] for page in pool.values()}
        with connection(path) as db:
            node(db, "Run", dict(id=run, shortlisted=len(shortlisted)))
        regulatory = bool(fda_device_scope(subject))
        attempted = set()
        official_lead = ""
        assessment_failures = 0
        refined = False
        followup = ""
        reason = "The search returned no new eligible pages."
        while True:
            with connection(path) as db:
                passages = rows(db, query("research_passages"), claim=claim, run=run)
                origins = counts(db, filters(claim))["origins"]
                outcomes = rows(
                    db,
                    "MATCH (:Claim {id:$claim})<-[:LEAD_FOR]-(l:Lead)-[:DISCOVERED]->(d:Document) "
                    "RETURN d.url AS url, l.status AS outcome ORDER BY url",
                    claim=claim,
                )
                search_available = calls_used(db, "search") < limit(
                    "RESEARCH_SEARCHES", 2, 5
                )
            has_record = any(
                fda_record(p["url"])
                and p["source_role"] == "formal_record"
                and p["verdict"] in ("supports", "qualifies", "contradicts")
                for p in passages
            )
            need_record = regulatory and not has_record
            records = [key for key, p in pool.items() if fda_record(p["doc"]["url"])]
            if (
                regulatory
                and has_record
                and any(p["source_role"] == "announcement" for p in passages)
            ):
                # Ask for a synthesis of both primary records before considering more coverage.
                pool = {}
                followup = ""
            secondary_only = bool(passages) and all(
                p["source_role"] in ("coverage", "unclear") for p in passages
            )
            if secondary_only and not refined and not followup:
                followup = "Original firsthand record " + question
            if (
                slots
                and not refined
                and search_available
                and (
                    followup
                    or (not pool and not passages)
                    or (need_record and attempted and not records)
                )
            ):
                refined = True
                search_terms = followup or question
                if need_record:
                    search_terms = (
                        "FDA 510(k) decision summary indications for use "
                        + search_terms
                    )[:400]
                elif not followup:
                    search_terms = ("original report evidence " + question)[:400]
                try:
                    fresh = discover(
                        path,
                        claim,
                        search_terms,
                        credentials,
                        activity,
                        send,
                        page_limit,
                        targeted=True,
                        domains=(
                            ["accessdata.fda.gov"]
                            if need_record
                            else ["nasa.gov"]
                            if re.search(r"\bNASA\b", question, re.IGNORECASE)
                            else []
                        ),
                    )
                except ResearchError as exc:
                    activity.finish(str(exc), state="unresolved")
                    status = "Completed with unresolved requests"
                    fresh = {}
                shortlisted.update(page["doc"]["id"] for page in fresh.values())
                with connection(path) as db:
                    node(db, "Run", dict(id=run, shortlisted=len(shortlisted)))
                if secondary_only and re.search(r"\bNASA\b", subject, re.IGNORECASE):
                    official_lead = next(
                        (
                            p["doc"]["id"]
                            for p in fresh.values()
                            if p["doc"]["id"] not in attempted
                            and (urlsplit(p["doc"]["url"]).hostname or "").endswith(
                                ".nasa.gov"
                            )
                        ),
                        "",
                    )
                merged = {
                    p["doc"]["id"]: p
                    for p in [*pool.values(), *fresh.values()]
                    if p["doc"]["id"] not in attempted
                }
                pool = {f"S{i}": p for i, p in enumerate(merged.values(), 1)}
                followup = ""
                continue
            if not pool and not passages:
                if cap_reason:
                    reason, stop_kind = cap_reason, "limit"
                break
            if need_record and attempted and records:
                selected = records[0]
                selection_reason = (
                    "Check the FDA decision for the device’s authorized use."
                )
            elif official_lead and any(
                p["doc"]["id"] == official_lead for p in pool.values()
            ):
                selected = next(
                    k for k, p in pool.items() if p["doc"]["id"] == official_lead
                )
                selection_reason = (
                    "Compare the coverage with the mission agency’s account."
                )
                official_lead = ""
            elif not pool and need_record:
                reason = "The formal FDA record could not be established. The authorized population remains unresolved."
                stop_kind = "no_useful_lead"
                break
            elif len(pool) == 1 and not passages:
                selected = next(iter(pool))
                selection_reason = "The search returned one eligible page to check."
            else:
                activity.start("Nebius", "Choosing the next research step")
                with connection(path) as db:
                    consume(db, "planner", planner_limit)
                leads = {
                    k: {
                        "url": p["doc"]["url"],
                        "title": p["doc"]["title"],
                        "snippet": p["snippet"],
                    }
                    for k, p in pool.items()
                }
                try:
                    choice, cited, amendments = decide(
                        question,
                        leads,
                        passages,
                        outcomes,
                        origins,
                        slots,
                        credentials[1],
                        send,
                        subject=subject,
                        allow_fallback=not attempted,
                    )
                except ValueError as exc:
                    raise ResearchError(str(exc)) from exc
                activity.finish(choice.reason)
                if (
                    choice.action != "read"
                    and need_record
                    and not refined
                    and search_available
                ):
                    followup = question
                    continue
                if choice.action != "read":
                    corrections = amendments
                    if need_record:
                        reason = "The formal FDA record could not be established. The authorized population remains unresolved."
                        stop_kind, stop_passages = "no_useful_lead", cited
                        break
                    reason, stop_passages = choice.reason, cited
                    conclusion = choice.conclusion
                    stop_kind = choice.action
                    if cap_reason:
                        reason += " " + cap_reason
                        stop_kind = "limit"
                    break
                selected = choice.source
                selection_reason = choice.reason
            page = pool.pop(selected)
            attempted.add(page["doc"]["id"])
            with connection(path) as db, transaction(db):
                admit_page(db, page, claim, run, page_limit, selection_reason)
            try:
                suggestion, found = read_page(
                    path,
                    page["doc"],
                    claim,
                    subject,
                    credentials,
                    activity,
                    send,
                    model_limit,
                )
                assessment_failures = 0
                followup = suggestion or (question if not found else "")
            except (ResearchError, TypeError, ValueError) as exc:
                error = (
                    str(exc)
                    if isinstance(exc, ResearchError)
                    else "Invalid provider payload"
                )
                if error == "Inconclusive · invalid passage assessment":
                    assessment_failures += 1
                followup = question
                status = "Completed with unresolved requests"
                activity.finish(error, state="unresolved")
                with connection(path) as db:
                    node(
                        db,
                        "Lead",
                        dict(id=identity(claim, page["doc"]["id"]), status=error),
                    )
            if assessment_failures >= 2:
                reason = "Two passage assessments failed validation. The search stopped with the results saved so far."
                stop_kind = "error"
                break
            with connection(path) as db:
                slots, limit_reason = capacity(db, page_limit, model_limit)
            if not slots:
                cap_reason = limit_reason
                pool = {}
                followup = ""
            reason = "There were no more candidate pages to check in this search."
    except ResearchError as exc:
        status = reason = str(exc)
        stop_kind = "error"
        activity.finish(reason, state="unresolved")
    with connection(path) as db, transaction(db):
        node(
            db,
            "Run",
            dict(
                id=run,
                status=status,
                stop_reason=reason,
                stop_kind=stop_kind,
                conclusion=conclusion,
            ),
        )
        for pid, change in corrections.items():
            db.execute(
                "MATCH (p:Passage {id:$pid}) "
                "SET p.initial_verdict=coalesce(p.initial_verdict,p.verdict), "
                "p.initial_explanation=coalesce(p.initial_explanation,p.explanation), "
                "p.verdict=$verdict, p.explanation=$reason, p.crosscheck_run=$run",
                dict(pid=pid, verdict=change.verdict, reason=change.reason, run=run),
            )
        for pid in stop_passages:
            edge(db, "Run", run, "CITES_PASSAGE", "Passage", pid)
    return status


def register_live(app, data, store, live):
    # A process restart can interrupt a page between discovery and atomic import.
    for path in data.glob("live-*.rl"):
        with connection(path) as db, transaction(db):
            db.execute("MATCH (r:Run {status:'Searching'}) SET r.status='Interrupted'")
            db.execute(
                "MATCH (l:Lead {status:'Awaiting extraction'}) SET l.status='Interrupted before extraction'"
            )

    active = {}
    active_lock = Lock()

    @app.get("/api/research/<run>/activity")
    def research_activity(run):
        if not live or not re.fullmatch("[0-9a-f]{32}", run):
            abort(404)
        with active_lock:
            activity = active.get(run)
        response = jsonify(activity=activity.snapshot() if activity else [])
        response.cache_control.no_store = True
        return response

    @app.post("/api/<case>/assess")
    def assess_saved(case):
        if not live or not case.startswith("live-"):
            abort(403)
        if request.headers.get("Origin") not in (None, request.host_url.rstrip("/")):
            abort(403)
        path = store(case)
        body = request.get_json()
        if not isinstance(body, dict) or not isinstance(body.get("claim"), str):
            abort(400)
        claim = body["claim"]
        if not BUSY.acquire(blocking=False):
            return jsonify(error="Another bounded search is running"), 409
        try:
            with connection(path) as db:
                saved = rows(
                    db,
                    """
                    MATCH (c:Claim {id:$claim})<-[:CANDIDATE_FOR]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
                    WHERE p.verdict IS NULL AND p.assessment_error IS NULL
                    RETURN d.id AS id, d.url AS url, d.title AS title, c.title AS question,
                           p.id AS passage, p.text AS quote ORDER BY id, passage
                """,
                    claim=claim,
                )
            if not saved:
                return jsonify(status="No saved passages need an assessment.")
            credential = keys()[1]
            grouped = {}
            for row in saved:
                grouped.setdefault(row["id"], []).append(row)
            checked = 0
            failed = 0
            for records in grouped.values():
                with connection(path) as db:
                    consume(db, "saved assessment", 5)
                doc = records[0]
                refs = {f"E{i}": row for i, row in enumerate(records, 1)}
                excerpts = {key: row["quote"] for key, row in refs.items()}
                try:
                    result, findings, _ = assess(
                        excerpts,
                        doc,
                        doc["question"],
                        credential,
                        app.config.get("PROVIDER_TRANSPORT", post),
                    )
                    answers = {c.excerpt: c for c, _ in findings}
                    error = ""
                except (ResearchError, ValueError, KeyError, TypeError, IndexError):
                    answers = {}
                    error = "The automatic assessment could not be completed."
                with connection(path) as db, transaction(db):
                    for key, row in refs.items():
                        props = dict(id=row["passage"])
                        if answer := answers.get(key):
                            props.update(
                                verdict=answer.verdict,
                                explanation=answer.reason,
                                source_role=result.role,
                                assessor=judge_model(),
                                status="Automatically assessed",
                            )
                            checked += 1
                        elif error:
                            props.update(assessment_error=error, status="Inconclusive")
                            failed += 1
                        else:
                            props.update(
                                verdict="insufficient",
                                explanation="The saved quotation did not establish a material detail of this claim.",
                                assessor=judge_model(),
                                source_role=result.role,
                                status="Automatically assessed",
                            )
                            failed += 1
                        node(db, "Passage", props)
                    node(
                        db,
                        "Lead",
                        dict(
                            id=identity(claim, doc["id"]),
                            status="Assessed" if answers else "Inconclusive",
                        ),
                    )
            return jsonify(
                status=f"{checked} passage(s) assessed · {failed} inconclusive."
            )
        except ResearchError as exc:
            return jsonify(error=str(exc)), 400
        finally:
            BUSY.release()

    @app.post("/api/research")
    def start():
        if not live:
            return jsonify(error="Prepared mode is offline"), 403
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            abort(403)
        obj = request.get_json()
        if not isinstance(obj, dict):
            abort(400)
        q = obj.get("question")
        if not isinstance(q, str) or not 1 <= len(q.strip()) <= 400:
            return jsonify(error="Enter a scoped question of 1–400 characters"), 400
        run = obj.get("request_id") or uuid.uuid4().hex
        if not isinstance(run, str) or not re.fullmatch("[0-9a-f]{32}", run):
            abort(400)
        if not BUSY.acquire(blocking=False):
            return jsonify(error="Another bounded search is running"), 409
        try:
            credential = keys()
            source = obj.get("case")
            claim = obj.get("claim", "claim")
            target = "live-" + run
            if source:
                original = store(source)
                with connection(original) as db:
                    if claim not in {c["id"] for c in catalog(db, "Claim")}:
                        abort(400)
                if source.startswith("live-"):
                    target = source
                elif not (data / (target + ".rl")).exists():
                    with LOCK, tempfile.TemporaryDirectory(dir=data) as tmp:
                        copy = Path(tmp) / "copy.rl"
                        shutil.copyfile(original, copy)
                        with connection(copy) as db:
                            db.execute(
                                "MATCH (i:Investigation) SET i.id=$id, i.kind='Live', i.title=$title",
                                dict(id=target, title="Research · " + q[:65]),
                            )
                        os.replace(copy, data / (target + ".rl"))
            elif not (data / (target + ".rl")).exists():
                case = dict(
                    id=target,
                    kind="Live",
                    title=q[:70],
                    claims=[
                        dict(id="claim", kind="Research question", title=q, scope=q)
                    ],
                    studies=[],
                    origins=[],
                    measurements=[],
                    documents=[],
                    passages=[],
                )
                claim = "claim"
                build(data / (target + ".rl"), case)
            activity = ResearchActivity()
            with active_lock:
                active[run] = activity
            status = research(
                store(target),
                claim,
                q,
                run,
                credential,
                activity,
                send=app.config.get("PROVIDER_TRANSPORT", post),
            )
            return jsonify(
                case=target, claim=claim, status=status, activity=activity.snapshot()
            )
        except ResearchError as exc:
            return jsonify(error=str(exc)), 400
        finally:
            with active_lock:
                active.pop(run, None)
            BUSY.release()

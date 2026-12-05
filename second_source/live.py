"""Bounded discovery and source-grounded assessment of live claims."""

import hashlib
import ipaddress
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
from .cloud_storage import checkpoint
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
    reporting_source,
    research_findings,
    rows,
    transaction,
)
from .planner import decide
from .provenance import (
    PLATFORMS, ArchiveTable, attribution, original_link, passage_rank, permalink, post_date, post_proof,
    reporting_credit, search_terms, terms,
)

BUSY = Lock()
SEARCH_CANDIDATES = 10
SOCIAL_DOMAINS = ("x.com", "twitter.com", "truthsocial.com", "bsky.app", "facebook.com",
                  "instagram.com", "threads.net", "threads.com", "tiktok.com", "reddit.com")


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
    """Find literal URLs and Markdown links within an assessed passage."""
    links = {}
    markup = re.compile(r"(!?)\[([^\]\n]{0,250})\]\(([^\s()]+)\)")
    targets = [(url, label) for image, label, url in markup.findall(quote) if not image]
    for url in re.findall(r"""https?://[^\s<>"'\[\]]+""", markup.sub(" ", quote)):
        url = url.rstrip(".,;:!?“”’")
        while url.endswith(")") and url.count(")") > url.count("("):
            url = url[:-1]
        targets.append((url, url))
    for target, label in targets:
        if target.startswith("#"):
            continue
        try:
            url = urlkey(urljoin(page_url, target))
        except ValueError:
            continue
        if url and url != urlkey(page_url):
            links.setdefault(url, label)
    return links


def record_provenance(db, doc, claim, question, passages, raw="", proposed=None):
    reporter, credit = reporting_credit(doc, raw)
    if not credit:
        saved = rows(db, "MATCH (d:Document {id:$id}) WHERE coalesce(d.wire_credit,'') <> '' "
                     "RETURN d.reporter AS reporter, d.wire_credit AS credit", id=doc["id"])
        if saved:
            reporter, credit = saved[0]["reporter"], saved[0]["credit"]
    reporting_source(db, doc["id"], reporter)
    node(
        db,
        "Document",
        dict(id=doc["id"], reporter=reporter, wire_credit=credit, provenance_version=1),
    )
    if not passages:
        return
    words = proposed.words if proposed else ""
    ordered = sorted(
        passages, key=lambda p: passage_rank(p["text"], question, words), reverse=True
    )
    context = raw or " ".join([doc["title"], *(p["text"] for p in ordered)])
    for p in ordered:
        lead = attribution(p["text"], context, proposed)
        if lead:
            lid = identity(
                claim,
                lead["platform"],
                lead["speaker"].casefold(),
                lead["words"].casefold(),
            )
            urls = [
                url
                for url in matched_links(p["text"], doc["url"])
                if permalink(url)
                and urlsplit(url).hostname in PLATFORMS[lead["platform"]]
            ]
            node(
                db,
                "PostLead",
                dict(id=lid, **lead, original_url=urls[0] if len(urls) == 1 else ""),
            )
            edge(db, "Passage", p["id"], "SEEKS_POST", "PostLead", lid)
            break
    if not raw:
        return
    leads = rows(db, query("post_leads"), claim=claim)
    # A search can discover the archive or original before any reporting edition.
    key = permalink(original_link(raw) or doc["url"])
    if key and proposed and not leads:
        platform = next(
            (
                name
                for name, domains in PLATFORMS.items()
                if urlsplit(key).hostname in domains
            ),
            "",
        )
        if platform:
            candidate = dict(
                platform=platform,
                speaker=proposed.speaker,
                words=proposed.words.strip(' “"”.,'),
            )
            proof = post_proof(
                doc, raw, candidate, [p["text"] for p in ordered], question
            )
            if proof:
                lid = identity(
                    claim,
                    platform,
                    candidate["speaker"].casefold(),
                    candidate["words"].casefold(),
                )
                pid = next(p["id"] for p in ordered if p["text"] == proof["quote"])
                node(db, "PostLead", dict(id=lid, **candidate))
                edge(db, "Passage", pid, "SEEKS_POST", "PostLead", lid)
                leads = [dict(id=lid, **candidate)]
    for lead in leads:
        linked_url = original_link(raw)
        if (
            linked_url
            and urlsplit(permalink(linked_url)).hostname in PLATFORMS[lead["platform"]]
            and any(lead["words"].casefold() in p["text"].casefold() for p in ordered)
        ):
            # A labeled URL is a discovery lead even if the archive omitted its timestamp.
            node(db, "PostLead", dict(id=lead["id"], original_url=linked_url))
        proof = post_proof(doc, raw, lead, [p["text"] for p in ordered], question)
        if proof:
            pid = next(p["id"] for p in ordered if p["text"] == proof["quote"])
            node(db, "PublicPost", dict(id=proof["key"], url=proof["url"]))
            edge(db, "PostLead", lead["id"], "RESOLVED_TO", "PublicPost", proof["key"])
            db.execute(
                "MATCH (p:Passage {id:$pid}), (s:PublicPost {id:$key}) "
                "MERGE (p)-[r:RECORDS_POST]->(s) SET r.method=$method, r.timestamp=$timestamp",
                dict(
                    pid=pid,
                    key=proof["key"],
                    method=proof["method"],
                    timestamp=proof["timestamp"],
                ),
            )


def archive_metadata(url, original):
    # This provider sometimes drops the contents of <time> from extracted tables.
    # Only a public archive in our platform directory may receive this keyless GET.
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.netloc.lower().removeprefix("www.") != "trumpstruth.org"
    ):
        return ""
    try:
        req = Request(
            url, headers={"User-Agent": "SecondSource/1.0", "Accept": "text/html"}
        )
        with build_opener(NoRedirect).open(
            req, timeout=limit("RESEARCH_TIMEOUT", 10, 15)
        ) as response:
            html = response.read(512_001)
        if len(html) > 512_000:
            return ""
        table = ArchiveTable()
        table.feed(html.decode("utf-8", errors="replace"))
        if permalink(table.metadata.get("original url", "")) != permalink(original):
            return ""
        return table.metadata.get("original post date", "")
    except (OSError, ValueError):
        return ""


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
    original = original_link(raw)
    if original and not post_date(raw) and urlsplit(doc["url"]).netloc.lower().removeprefix("www.") == "trumpstruth.org":
        activity.start("Archive", "Checking the original publication time", doc["url"])
        with connection(path) as db:
            consume(db, "archive metadata", limit("RESEARCH_PAGES", 5, 5))
        stamp = archive_metadata(doc["url"], original)
        if stamp:
            raw += f"\n| Original Post Date | {stamp} |"
        activity.finish("Publication time confirmed" if stamp else "Publication time unavailable",
                        state="done" if stamp else "unresolved")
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
        saved = []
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
            saved.append(p)
            passage(db, p, doc["publisher"], verified=False)
            for url, label in matched_links(quote, doc["url"]).items():
                target = identity("WebReference", url)
                node(db, "WebReference", {"id": target, "url": url})
                db.execute(
                    "MATCH (p:Passage {id:$passage}), (u:WebReference {id:$target}) "
                    "MERGE (p)-[l:LINKS_TO]->(u) SET l.label=$label",
                    {"passage": p["id"], "target": target, "label": label},
                )
        record_provenance(db, doc, claim, question, saved, raw, assessment.quotation)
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
        if key := permalink(url):
            known[key] = doc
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
        doc = known.get(url) or known.get(edition) or known.get(permalink(edition))
        if not doc:
            doc = dict(
                id=identity(edition),
                url=item["url"],
                publisher=urlsplit(url).hostname,
                title=str(item.get("title") or url)[:400],
            )
        known[url] = known[edition] = doc
        if key := permalink(edition):
            known[key] = doc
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


def public_web_link(url):
    """Only ordinary public HTTP(S) links qualify for a provider page read."""
    address = urlkey(url)
    if not address:
        return False
    parsed = urlsplit(address)
    host = parsed.hostname.rstrip(".")
    try:
        if parsed.port not in (None, 80, 443):
            return False
    except ValueError:
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global and not ip.is_multicast
    except ValueError:
        return ("." in host and re.fullmatch(r"[a-z0-9.-]+", host) is not None
                and host.rsplit(".", 1)[-1].isalpha()
                and not host.endswith((".localhost", ".local", ".internal", ".onion")))


def add_cited_pages(db, claim, pool, attempted):
    """Offer links in assessed passages to the same planner as Tavily results."""
    links = {row["url"]: row for row in rows(db, query("cited_web_leads"), claim=claim)
             if public_web_link(row["url"])}
    if not links:
        return
    targets = shortlist_pages(db, claim, [
        dict(url=url, title=ref["label"] or url) for url, ref in links.items()
    ])
    by_document = {p["doc"]["id"]: p for p in pool.values()}
    for page in targets.values():
        docid = page["doc"]["id"]
        if docid in attempted:
            continue
        ref = links[next(iter(page["urls"]))]
        candidate = by_document.setdefault(docid, page)
        candidate["citing_passage"] = ref["passage"]
        candidate["referrer"] = ref["referrer"]
        candidate["citation_context"] = ref["context"]
    pool.clear()
    pool.update({f"S{i}": page for i, page in enumerate(by_document.values(), 1)})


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
                citing_passage=page.get("citing_passage", ""),
                referrer=page.get("referrer", ""),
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


def is_social_page(url):
    host = urlsplit(url).hostname or ""
    return any(host == domain or host.endswith("." + domain) for domain in SOCIAL_DOMAINS)


def discover(
    path,
    claim,
    question,
    credentials,
    activity,
    send,
    *,
    targeted=False,
    post_lookup=False,
    domains=(),
    exclude_social=False,
):
    activity.start(
        "Tavily",
        "Looking for the attributed post" if post_lookup else
        "Searching beyond social posts" if exclude_social else
        "Looking for the original record" if targeted else "Searching the web",
        question,
    )
    with connection(path) as db:
        consume(db, "search", limit("RESEARCH_SEARCHES", 2, 5))
    payload = dict(
        query=question[:400],
        topic="general",
        max_results=SEARCH_CANDIDATES,
        search_depth="advanced" if targeted else "basic",
    )
    if not post_lookup:
        payload["include_published_date"] = True
    if domains:
        payload["include_domains"] = list(domains)
    elif exclude_social:
        payload["exclude_domains"] = list(SOCIAL_DOMAINS)
    response = send("https://api.tavily.com/search", credentials[0], payload)
    results = response.get("results")
    if not isinstance(results, list):
        raise ResearchError("Invalid response from web search")
    with connection(path) as db:
        pool = shortlist_pages(db, claim, results[:SEARCH_CANDIDATES])
    activity.finish(f"{len(pool)} candidate pages to consider")
    return pool


def post_candidates(pool, lead):
    if not lead:
        return []
    words = terms(lead["words"])
    matches = []
    for item in pool.values():
        doc = item["doc"]
        overlap = words & terms(doc["title"] + " " + item["snippet"])
        host = urlsplit(doc["url"]).hostname.removeprefix("www.")
        if host in PLATFORMS[lead["platform"]] and len(overlap) >= min(3, len(words)):
            matches.append(doc["id"])
    return matches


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
        web_query = question
        if subject.casefold() not in question.casefold():
            web_query = f"{question[:235]} {subject}"[:400]
        with connection(path) as db:
            can_search = calls_used(db, "search") < limit("RESEARCH_SEARCHES", 2, 5)
        pool = discover(path, claim, web_query, credentials, activity, send) if can_search else {}
        shortlisted = {page["doc"]["id"] for page in pool.values()}
        with connection(path) as db:
            node(db, "Run", dict(id=run, shortlisted=len(shortlisted)))
        regulatory = bool(fda_device_scope(subject))
        attempted = set()
        official_lead = ""
        post_queue = []
        assessment_failures = 0
        refined = False
        followup = ""
        reason = "The search returned no new eligible pages."
        while True:
            with connection(path) as db:
                passages = rows(db, query("research_passages"), claim=claim, run=run)
                origins = counts(db, filters(claim))["origins"]
                traces = rows(db, query("post_leads"), claim=claim)
                unresolved = next((t for t in traces if not t["post"]), None)
                if slots:
                    add_cited_pages(db, claim, pool, attempted)
                # An archive can reveal an original URL absent from the search shortlist.
                known_urls = {permalink(doc["url"]) for doc in catalog(db, "Document")}
                for t in traces if slots else ():
                    if pool and t["document"] not in attempted and t["evidence_document"] not in attempted:
                        continue
                    url = t["url"] or t["original_url"]
                    if url and permalink(url) not in known_urls:
                        linked = shortlist_pages(db, claim, [dict(url=url, title=f'{t["speaker"]} · original post')])
                        for page in linked.values():
                            docid = page["doc"]["id"]
                            if docid not in attempted:
                                if not any(p["doc"]["id"] == docid for p in pool.values()):
                                    pool["linked-" + docid] = page
                                post_queue.insert(0, docid)
                        break
                added = {p["doc"]["id"] for p in pool.values()} - shortlisted
                if added:
                    shortlisted.update(added)
                    node(db, "Run", dict(id=run, shortlisted=len(shortlisted)))
                if not can_search and not pool and not attempted:
                    reason, stop_kind = "The web search budget was used and there are no new cited pages to check.", "limit"
                    break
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
            lookup_post = next((t for t in traces if not t["post"] and t["document"] in attempted),
                               unresolved if not pool else None)
            if lookup_post and not refined:
                followup = search_terms(lookup_post, subject)
            linked = any(p.get("citing_passage") for p in pool.values())
            only_social = (
                bool(attempted) and not lookup_post and not any(t["post"] for t in traces)
                and all(is_social_page(row["url"]) for row in outcomes)
                and all(is_social_page(p["doc"]["url"]) for p in pool.values())
            )
            if (secondary_only or only_social) and (attempted or not pool) and not refined and not followup and not linked:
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
                search_query = followup or question
                if need_record:
                    search_query = (
                        "FDA 510(k) decision summary indications for use "
                        + search_query
                    )[:400]
                elif not followup:
                    search_query = ("original report evidence " + question)[:400]
                try:
                    fresh = discover(
                        path,
                        claim,
                        search_query,
                        credentials,
                        activity,
                        send,
                        targeted=True,
                        post_lookup=bool(lookup_post) and not need_record,
                        domains=(
                            ["accessdata.fda.gov"]
                            if need_record
                            else PLATFORMS[lookup_post["platform"]] if lookup_post
                            else []
                        ),
                        exclude_social=only_social and not need_record,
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
                if lookup_post:
                    # Read likely originals and matching archives before the planner
                    # may stop on a secondary quote. Deduplicate platform URL aliases.
                    post_queue.extend(post_candidates(fresh, lookup_post))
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
            if traces and not unresolved and attempted:
                originals = {t["post"] for t in traces}
                post_queue = [p["doc"]["id"] for p in pool.values()
                              if permalink(p["doc"]["url"]) in originals]
            queued = next((k for docid in post_queue for k, page in pool.items()
                           if page["doc"]["id"] == docid and docid not in attempted), None)
            if queued and slots:
                selected = queued
                selection_reason = "Check the attributed statement against its original post or a dated archive."
            elif need_record and attempted and records:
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
                        **({"linked_from": p["referrer"], "link_context": p["citation_context"]}
                           if p.get("citing_passage") else {}),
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
                activity.finish(choice.reason if choice.action == "read" else "Comparing the cited passages with the saved source records.")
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
            pool = {k: p for k, p in pool.items() if p["doc"]["id"] not in attempted}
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
        traces = rows(db, query("post_leads"), claim=claim)
        if stop_passages and stop_kind != "error":
            # Persist inspectable lead/proof citations, even if the planner elected
            # to cite only another excerpt of the same reporting document.
            cited_docs = {r["doc"] for r in rows(db,
                "MATCH (p:Passage) WHERE p.id IN $ids RETURN DISTINCT p.document AS doc", ids=stop_passages)}
            for t in traces:
                if t["document"] in cited_docs or t["evidence_document"] in cited_docs:
                    stop_passages.append(t["passage"])
                    if t["evidence_passage"]:
                        stop_passages.append(t["evidence_passage"])
        if stop_passages:
            node(db, "Run", dict(id=run, planner_citations=list(dict.fromkeys(stop_passages))))
            save_finding(db, claim, subject, run)
    return status


def save_finding(db, claim, subject, run_id):
    candidates = rows(db,
        "MATCH (p:Passage)-[:CANDIDATE_FOR|EXPRESSES]->(:Claim {id:$claim}) RETURN properties(p) AS passage",
        claim=claim)
    findings = research_findings(db, claim, subject, candidates, rows(db, query("post_leads"), claim=claim))
    run = next(r for r in findings if r["id"] == run_id)
    if not run["passages"]:
        return
    db.execute(
        "MATCH (r:Run {id:$id}) SET r.planner_reason=coalesce(r.planner_reason, r.stop_reason), "
        "r.stop_reason=$reason, r.conclusion=$conclusion, r.citation_order=$ids",
        dict(id=run_id, reason=run["stop_reason"], conclusion=run["conclusion"], ids=run["passages"]),
    )
    for pid in run["passages"]:
        edge(db, "Run", run_id, "CITES_PASSAGE", "Passage", pid)


def register_live(app, data, store, live):
    # A process restart can interrupt a page between discovery and atomic import.
    for path in data.glob("live-*.rl"):
        with connection(path) as db, transaction(db):
            legacy = rows(db,
                "MATCH (p:Passage)-[:CANDIDATE_FOR]->(c:Claim), (p)-[:IN_DOCUMENT]->(d:Document) "
                "WHERE d.provenance_version IS NULL RETURN properties(d) AS doc, c.id AS claim, "
                "c.title AS question, collect(properties(p)) AS passages")
            for item in legacy:
                record_provenance(db, item["doc"], item["claim"], item["question"], item["passages"])
            for claim, subject in {(item["claim"], item["question"]) for item in legacy}:
                for run in rows(db, query("research_runs"), claim=claim):
                    save_finding(db, claim, subject, run["id"])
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
                with connection(original, read_only=True) as db:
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
                        destination = data / (target + ".rl")
                        os.replace(copy, destination)
                        checkpoint(destination)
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

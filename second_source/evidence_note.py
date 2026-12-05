"""An editorial note derived from the current graph selection."""

import re
from urllib.parse import urlsplit

from .provenance import passage_rank


def amount(n, label):
    return f"{n} {label}{'' if n == 1 else 's'}"


def make_note(claim, filters, records, evidence, counts, reporting, runs, traces, statements, frontier):
    selected = {
        p["id"]: (p, doc) for p, doc in ((r["passage"], r["source"]) for r in records)
        if doc["id"] not in filters["documents"] and doc["publisher"] not in filters["publishers"]
        and (not filters["passage"] or p["id"] == filters["passage"])
    }
    reporters = {doc: group["reporter"] for group in reporting for doc in group["documents"]}
    traced = {row["passage"] for row in evidence if row["origin"]}
    direct = {row["passage"] for row in evidence if row["origin"] and row["direct_report"]}
    nr = counts["origins"]
    run = runs[0] if runs else {}
    cited = set(run.get("passages") or []) & selected.keys()
    proofs = [t for t in traces if t["evidence_passage"] in selected]
    leads = [t for t in traces if t["passage"] in selected]
    words = {t[key]: t["words"] for t in leads + proofs for key in ("passage", "evidence_passage")}
    filtered = any(filters[key] for key in ("documents", "publishers", "studies", "origins", "passage"))
    retained = set(selected)
    sentence = "The available passages do not establish this claim."
    verdict = {"supported": "supports", "qualified": "qualifies", "contradicted": "contradicts"}.get(run.get("conclusion"))
    if nr:
        sentence = claim.get("scoped_finding") or claim["title"]
        retained = traced
        if not claim.get("scoped_finding") and claim.get("scope") and claim["scope"] != sentence:
            sentence += " " + claim["scope"]
    elif filters["studies"] or filters["origins"]:
        sentence = "Setting this evidence aside leaves no verified measurement origin for the claim."
        retained = set()
    elif run.get("stop_kind") == "error":
        sentence = "The search was interrupted after it saved matching text." if selected else "The search was interrupted before it saved a matching passage."
    elif not selected:
        sentence = "This investigation has no matching passage in the current selection."
    elif run:
        # A run's conclusion is scoped to its cited evidence. Exclusions can invalidate it.
        applicable = cited if not filtered or cited == set(run.get("passages") or []) else set()
        checked = {pid for pid in applicable if verdict and selected[pid][0].get("verdict") == verdict}
        if checked:
            retained = checked
            sentence = f"The checked reporting {verdict} the claim."
        elif run.get("conclusion") == "inconclusive" and cited:
            retained = cited
    elif selected:
        sentence = "The wording appears in this investigation. Its attribution does not establish the claim."

    def rank(pid):
        passage = selected[pid][0]
        return (pid in direct and bool(selected[pid][1].get("primary_report")),
                pid in direct, *passage_rank(passage["text"], claim["title"], words.get(pid)), pid)

    citation = None
    if retained:
        pid = max(retained, key=rank)
        passage, doc = selected[pid]
        quote = " ".join(filter(None, [passage.get("context_before"), passage["text"]]))
        quote = re.sub(r"\s*\((?:photo|image) (?:by|credit)[^()]+\)\s*$", "", quote, flags=re.I)
        publisher = doc["publisher"]
        url = doc.get("url", "")
        try:
            parsed = urlsplit(url)
            public_url = parsed.scheme in ("http", "https") and parsed.hostname
        except ValueError:
            public_url = False
        if public_url:
            citation = dict(id=pid, quote=quote, source=publisher, url=url, title=doc["title"])
        # Name the party whose reporting the assessment used.
        if sentence.startswith("The checked reporting "):
            reporter = reporters.get(doc["id"], publisher)
            lead = next((t for t in leads if t["passage"] == pid), None)
            if verdict == "supports" and lead:
                sentence = f"{reporter} attributes “{lead['words']}” to {lead['speaker']} on {lead['platform']}."
            elif verdict == "supports" and claim["title"].endswith(".") and "?" not in claim["title"]:
                sentence = f"{reporter} reports this finding — {claim['title']}"
            else:
                sentence = f"The passage from {reporter} {verdict} the claim."

    if statements["statements"]:
        total, original = statements["statements"], statements["direct"]
        if total == original:
            limitation = f"Verified directly against {amount(original, 'original statement')}."
        elif not original:
            limitation = "Verified through an archive linking to the original. Direct verification remains open."
        else:
            limitation = f"{amount(original, 'original statement')} verified directly. The remaining statements were verified through archives."
    elif nr:
        limitation = ("All verified measurement paths reach the same collection. Separate replication remains open."
                      if nr == 1 else f"The eligible paths reach {amount(nr, 'verified origin')}.")
    else:
        limitation = "No verified origin found in this investigation."
        if leads:
            limitation += " The attributed original post has yet to be verified."
        elif run and selected:
            limitation += " These passages document reporting. The underlying evidence has yet to be traced."
    if frontier:
        limitation += " Some attribution continues past the six-hop trace limit."

    n_docs = len({doc["id"] for _, doc in selected.values()})
    credit = amount(len(reporting), "reporting source")
    if len(reporting) == 1:
        credit += " (" + reporting[0]["reporter"] + ")"
    coverage = f"{amount(n_docs, 'document')} with matched passages · {credit} · {amount(nr, 'verified measurement origin')}."
    selection = []
    for key, unit in (("documents", "document"), ("publishers", "publisher"), ("studies", "study"), ("origins", "origin")):
        selection.extend(f"{unit} {value}" for value in filters[key])
    context = "Set aside — " + ", ".join(selection) if selection else ""
    if filters["passage"]:
        context += (" · " if context else "") + "Selected passage " + filters["passage"]
    return dict(claim=claim["title"], sentence=sentence, citation=citation, coverage=coverage,
                limitation=limitation, selection=context, documents=n_docs, reporting_sources=len(reporting))

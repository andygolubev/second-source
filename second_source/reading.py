"""Rank the documents already in one investigation against a reversible reading list."""

from collections import defaultdict

from .graph import filters, query, rows


def next_sources(db, claim, read=(), goal="datasets"):
    if goal not in ("datasets", "firsthand"):
        raise ValueError("Choose datasets or firsthand accounts")
    claims = rows(db, "MATCH (c:Claim {id:$claim}) RETURN properties(c) AS claim", claim=claim)
    if not claims:
        raise KeyError("Unknown claim")
    scoped_claim = claims[0]["claim"]
    documents = {d["id"]: d for d in rows(db, query("next_source_documents"), claim=claim)}
    read = list(dict.fromkeys(read))
    if any(key not in documents for key in read):
        raise KeyError("Document does not belong to this claim")

    params = filters(claim)
    ranked = rows(db, query("next_source_gains"), **params, read=read, goal=goal)
    trails = {pid for r in ranked for proof in r["proofs"] for pid in proof["trail"]}
    steps = {p["id"]: p for p in rows(db, query("compare_steps"), ids=sorted(trails))}
    gains = {r["document"]: r for r in ranked}
    collections = {}
    supported = {r["id"] for r in rows(db, query("supported"), **params)}
    problems = defaultdict(set)
    for branch in rows(db, query("unresolved"), claim=claim):
        problems[branch["start"]].add(branch["reason"])
    for row in rows(db, query("frontier"), **params):
        problems[row["id"]].add("Attribution continues beyond six hops")

    for key, doc in documents.items():
        gain = gains.get(key)
        doc.update(proofs=[], gaps=[], new_datasets=None, new_firsthand=None)
        if gain:
            doc.update(new_datasets=gain["new_datasets"], new_firsthand=gain["new_firsthand"])
            for proof in gain["proofs"]:
                proof["path"] = [steps[pid] for pid in proof.pop("trail")]
                doc["proofs"].append(proof)
                if key in read:
                    collections[proof["id"]] = {
                        field: proof[field] for field in ("id", "title", "readers", "firsthand_readers")
                    }
        for passage in doc.pop("passages"):
            reasons = problems[passage["id"]]
            if not passage["verified"]:
                reasons.add("The matched passage has no verified measurement attribution")
            elif passage["id"] not in supported and not reasons:
                reasons.add("No verified route to observations for this claim")
            if reasons:
                doc["gaps"].append(dict(passage, reason=" · ".join(sorted(reasons))))
        if not gain and not doc["gaps"]:
            doc["gaps"].append(dict(reason="No supporting passage was retrieved for this page"))

    # Relate orders all traced candidates by gain. Untraced leads follow in stable catalog order.
    order = [*gains, *(key for key in documents if key not in gains)]
    summary = ranked[0] if ranked else {}
    scope = scoped_claim.get("search_scope") or scoped_claim.get("scope") or scoped_claim["title"]
    if not scoped_claim.get("search_scope") and scope != scoped_claim["title"]:
        scope = scoped_claim["title"] + " " + scope
    prompt = ("Find an original report identifying who collected the observations for "
              if not ranked else "Find a separately collected dataset testing ")
    return dict(claim=scoped_claim, goal=goal, read_ids=read,
                collections=sorted(collections.values(), key=lambda o: (o["title"], o["id"])),
                read=[documents[key] for key in read],
                candidates=[documents[key] for key in order if key not in read],
                available=summary.get("available", 0), datasets=summary.get("baseline", 0),
                firsthand=summary.get("baseline_firsthand", 0), search=(prompt + scope)[:400])

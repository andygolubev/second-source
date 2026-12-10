"""What does the next document add to the first for this scoped claim?"""

from .graph import filters, query, rows


def compare_sources(db, claim, first=None, second=None):
    claims = rows(db, "MATCH (c:Claim {id:$claim}) RETURN properties(c) AS claim", claim=claim)
    if not claims:
        raise KeyError("Unknown claim")
    records = rows(db, query("compare_passages"), claim=claim)
    documents = {}
    for record in records:
        documents.setdefault(record["document"], {
            "id": record["document"], "title": record["title"], "label": record["label"],
            "publisher": record["publisher"], "url": record["url"],
        })

    if any(key is not None and key not in documents for key in (first, second)):
        raise KeyError("Document has no passage for this claim")
    if first is not None and first == second:
        raise ValueError("Choose two different documents")
    result = dict(claim=claims[0]["claim"], documents=list(documents.values()), pair=[])
    if len(documents) < 2:
        return result
    first = first or next(key for key in documents if key != second)
    second = second or next(key for key in documents if key != first)
    params = filters(claim)
    origins = rows(db, query("compare_origins"), **params, first=first, second=second)
    incomplete = {row["start"] for row in rows(db, query("unresolved"), claim=claim)}
    frontier = {row["id"] for row in rows(db, query("frontier"), **params)}
    warnings = []
    for key in (first, second):
        doc = documents[key]
        source_passages = [p for p in records if p["document"] == key]
        if any(p["id"] in frontier for p in source_passages):
            warnings.append(f"{doc['label']} has attribution beyond the six-hop search limit.")
        if any(p["id"] in incomplete or "EXPRESSES" not in p["relationships"] for p in source_passages):
            warnings.append(f"{doc['label']} has passages without fully traced measurement evidence.")
    passage_ids = sorted({pid for origin in origins for proof in origin["proofs"]
                          for pid in proof["example"]["trail"]})
    steps = rows(db, query("compare_steps"), ids=passage_ids)
    passages = {step["id"]: step for step in steps}
    for origin in origins:
        for proof in origin["proofs"]:
            example = proof.pop("example")
            proof["measurement"] = example["measurement"]
            proof["path"] = [passages[pid] for pid in example["trail"]]
    added = sum(o["membership"] == "added" for o in origins)
    shared = sum(o["membership"] == "shared" for o in origins)
    result.update(pair=[documents[first], documents[second]], origins=origins,
                  added=added, shared=shared, total=len(origins), baseline=len(origins)-added,
                  next_count=added+shared, warnings=warnings)
    return result

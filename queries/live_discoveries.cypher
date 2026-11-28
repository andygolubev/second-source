// Keep repeated discoveries in separate runs and show their actual retrieval times.
MATCH (r:Run {claim:$claim})-[:FOUND]->(hit:Discovery)-[:IDENTIFIES]->(d:Document)
RETURN r.id AS run, r.question AS question, d.id AS document, min(hit.retrieved) AS found
ORDER BY found, document

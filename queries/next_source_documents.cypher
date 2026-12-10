// A failed read can be a scoped lead even when no passage was extracted.
MATCH (d:Document)
WHERE EXISTS { MATCH (:Claim {id:$claim})<-[:EXPRESSES|CANDIDATE_FOR]-(:Passage)-[:IN_DOCUMENT]->(d) }
   OR EXISTS { MATCH (:Claim {id:$claim})<-[:LEAD_FOR]-(:Lead)-[:DISCOVERED]->(d) }
   OR EXISTS { MATCH (:Run {claim:$claim})-[:FOUND]->(:Discovery)-[:IDENTIFIES]->(d) }
OPTIONAL MATCH (:Claim {id:$claim})<-[r:EXPRESSES|CANDIDATE_FOR]-(p:Passage)-[:IN_DOCUMENT]->(d)
WITH d, p, collect(DISTINCT type(r)) AS kinds ORDER BY p.id
RETURN d.id AS id, d.title AS title, coalesce(d.short_title,d.publisher) AS label,
       d.publisher AS publisher, d.url AS url, coalesce(d.date,d.published_at) AS published,
       collect(CASE WHEN p IS NOT NULL THEN {id:p.id, text:p.text, why:p.why,
               verified:'EXPRESSES' IN kinds} END) AS passages
ORDER BY label, id

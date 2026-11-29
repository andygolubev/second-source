// The planner sees only the selected claim's stored, attributed text.
MATCH (:Claim {id:$claim})<-[r:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
OPTIONAL MATCH (:Run {id:$run})-[:FOUND]->(hit:Discovery)-[:IDENTIFIES]->(d)
RETURN DISTINCT p.id AS id, p.text AS quote, p.why AS attribution, p.scope AS scope,
       p.verdict AS verdict, p.explanation AS explanation, p.source_role AS source_role,
       d.id AS document, coalesce(d.reporter,d.publisher) AS reporting_source, d.title AS title, d.url AS url, type(r) AS review_state, hit IS NOT NULL AS read_this_run
ORDER BY id LIMIT 40

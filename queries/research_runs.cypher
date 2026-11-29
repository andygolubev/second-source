MATCH (r:Run {claim:$claim})
OPTIONAL MATCH (r)-[:CITES_PASSAGE]->(p:Passage)
WITH r, collect(DISTINCT p.id) AS passages
OPTIONAL MATCH (r)-[:FOUND]->(:Discovery)-[:IDENTIFIES]->(d:Document)
RETURN r.id AS id, r.question AS question, r.status AS status, r.started AS started,
       r.conclusion AS conclusion, r.stop_kind AS stop_kind, r.stop_reason AS stop_reason,
       coalesce(r.citation_order, r.planner_citations, passages) AS passages,
       r.shortlisted AS shortlisted, count(DISTINCT d.id) AS opened
ORDER BY coalesce(r.started, '') DESC, r.id

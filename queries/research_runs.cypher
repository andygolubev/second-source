MATCH (r:Run {claim:$claim})
OPTIONAL MATCH (r)-[:CITES_PASSAGE]->(p:Passage)
RETURN r.id AS id, r.question AS question, r.status AS status, r.started AS started,
       r.conclusion AS conclusion, r.stop_kind AS stop_kind, r.stop_reason AS stop_reason, collect(DISTINCT p.id) AS passages
ORDER BY coalesce(r.started, '') DESC, r.id

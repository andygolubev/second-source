// Include eligible.cypher
WITH p, count(DISTINCT o.id) AS origins WHERE origins > 0
RETURN DISTINCT p.id AS id

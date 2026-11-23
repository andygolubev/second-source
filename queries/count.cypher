// Include eligible.cypher
RETURN count(DISTINCT m.id) AS measurements, count(DISTINCT o.id) AS origins

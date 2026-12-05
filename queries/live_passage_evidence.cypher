// Include eligible.cypher
RETURN DISTINCT p.id AS passage, m.id AS measurement, m.title AS result,
       s.title AS study, o.id AS origin, o.title AS collection, p.id = q.id AS direct_report
ORDER BY passage, measurement, origin

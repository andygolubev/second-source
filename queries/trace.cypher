// Include eligible.cypher
RETURN [n IN nodes(route) WHERE n.document IS NOT NULL | n.id] AS passages,
       p.document AS document, m.id AS measurement, m.title AS result,
       s.title AS study, o.id AS origin, o.title AS collection
ORDER BY document, measurement, origin LIMIT $limit

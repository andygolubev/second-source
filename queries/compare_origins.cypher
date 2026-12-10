// Include eligible.cypher
WITH p, m, o, route
WHERE o IS NOT NULL AND p.document IN [$first, $second]
WITH o, p.document AS document, m,
     [n IN nodes(route) WHERE n.document IS NOT NULL | n.id] AS trail
ORDER BY size(trail), trail, m.id
WITH o, document, head(collect({trail:trail, measurement:m.title})) AS example
ORDER BY document
WITH o, collect(document) AS documents, collect({document:document, example:example}) AS proofs
RETURN o.id AS id, o.title AS title, proofs,
       CASE WHEN $first IN documents AND $second IN documents THEN 'shared'
            WHEN $second IN documents THEN 'added' ELSE 'first_only' END AS membership
ORDER BY title, id

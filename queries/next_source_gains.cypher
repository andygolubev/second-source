// Include eligible.cypher
WITH p, q, m, o, s, route WHERE o IS NOT NULL
WITH o, p.document AS document, m, s,
     [n IN nodes(route) WHERE n.document IS NOT NULL | n.id] AS trail,
     p.id = q.id AND EXISTS { MATCH (p)-[:FIRSTHAND_FOR]->(o) } AS firsthand
// Each document gets a single proof per origin. Keep a firsthand passage if available.
ORDER BY firsthand DESC, size(trail), trail, m.id
WITH o, document, head(collect({trail:trail, measurement:m.title, study:s.title,
                                firsthand:firsthand})) AS proof
ORDER BY document
WITH o, collect({document:document, proof:proof}) AS sources
WITH o, sources, [x IN sources WHERE x.document IN $read | x.document] AS readers,
     [x IN sources WHERE x.document IN $read AND x.proof.firsthand | x.document] AS firsthand_readers
WITH collect({id:o.id, title:o.title, sources:sources,
              readers:readers, firsthand_readers:firsthand_readers}) AS origins
WITH origins, size([x IN origins WHERE size(x.readers) > 0]) AS baseline,
     size([x IN origins WHERE size(x.firsthand_readers) > 0]) AS baseline_firsthand
UNWIND origins AS origin
UNWIND origin.sources AS source
// For unread sources compare with the whole list. For a source already read,
// excluding itself gives its contribution relative to the rest of the list.
WITH size(origins) AS available, baseline, baseline_firsthand, origin, source.document AS document,
     source.proof AS proof, any(d IN origin.readers WHERE d <> source.document) AS covered,
     any(d IN origin.firsthand_readers WHERE d <> source.document) AS read_firsthand
ORDER BY CASE WHEN $goal = 'firsthand' AND proof.firsthand AND NOT read_firsthand THEN 0
              WHEN NOT covered THEN 1 WHEN proof.firsthand AND NOT read_firsthand THEN 2 ELSE 3 END,
         origin.title, origin.id
WITH document, available, baseline, baseline_firsthand,
     sum(CASE WHEN NOT covered THEN 1 ELSE 0 END) AS new_datasets,
     sum(CASE WHEN proof.firsthand AND NOT read_firsthand THEN 1 ELSE 0 END) AS new_firsthand,
     sum(CASE WHEN proof.firsthand AND covered AND NOT read_firsthand THEN 1 ELSE 0 END) AS upgrades,
     collect({id:origin.id, title:origin.title, readers:origin.readers, firsthand_readers:origin.firsthand_readers, covered:covered,
              read_firsthand:read_firsthand, firsthand:proof.firsthand,
              measurement:proof.measurement, study:proof.study, trail:proof.trail}) AS proofs
RETURN document, available, baseline, baseline_firsthand, new_datasets, new_firsthand, upgrades, proofs
ORDER BY CASE WHEN $goal = 'firsthand' THEN new_firsthand ELSE new_datasets END DESC,
         CASE WHEN $goal = 'firsthand' THEN upgrades ELSE 0 END DESC,
         CASE WHEN $goal = 'firsthand' THEN new_datasets ELSE new_firsthand END DESC, document

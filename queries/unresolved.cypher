MATCH (:Claim {id:$claim})<-[:EXPRESSES]-(p:Passage)
MATCH chain=(p)-[:ATTRIBUTES_TO*0..6]->(q:Passage)
WITH p, q, [n IN nodes(chain) | n.id] AS ids
WHERE (NOT EXISTS { MATCH (q)-[:REPORTS|ATTRIBUTES_TO]->() })
   OR q.id IN ids[0..-1]
   OR EXISTS { MATCH (q)-[:REPORTS]->(m:Measurement) WHERE NOT EXISTS { MATCH (m)-[:USES]->(:Origin) } }
RETURN DISTINCT p.id AS start, ids AS passages,
       CASE WHEN q.id IN ids[0..-1] THEN 'Citation cycle'
            ELSE 'Unestablished evidence origin' END AS reason
ORDER BY start, passages

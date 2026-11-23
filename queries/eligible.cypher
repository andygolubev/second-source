MATCH (c:Claim {id:$claim})<-[:EXPRESSES]-(p:Passage)
MATCH route=(p)-[:ATTRIBUTES_TO*0..6]->(q:Passage)-[:REPORTS]->(m:Measurement)
MATCH (m)-[:FROM_STUDY]->(s:Study)
WHERE ($passage = '' OR p.id = $passage)
  AND none(n IN nodes(route) WHERE coalesce(n.document,'') IN $documents OR coalesce(n.publisher,'') IN $publishers)
  AND all(n IN nodes(route) WHERE n.document IS NULL OR n.claim = $claim)
  AND NOT s.id IN $studies
OPTIONAL MATCH (m)-[:USES]->(o:Origin)
WHERE NOT o.id IN $origins

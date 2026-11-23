MATCH (x)<-[:USES|FROM_STUDY]-(m:Measurement)<-[:REPORTS]-(q:Passage)
MATCH (q)<-[:ATTRIBUTES_TO*0..6]-(p:Passage)-[:EXPRESSES]->(c:Claim)
WHERE x.id=$target AND $label IN labels(x)
RETURN DISTINCT c.id AS id, c.title AS title ORDER BY id

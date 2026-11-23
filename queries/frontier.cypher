MATCH (:Claim {id:$claim})<-[:EXPRESSES]-(p:Passage)
MATCH path=(p)-[:ATTRIBUTES_TO*7]->(:Passage)
WHERE none(n IN nodes(path) WHERE n.document IN $documents OR n.publisher IN $publishers)
RETURN DISTINCT p.id AS id

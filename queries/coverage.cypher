MATCH (:Claim {id:$claim})<-[:EXPRESSES]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
WHERE ($passage = '' OR p.id = $passage) AND NOT d.id IN $documents AND NOT p.publisher IN $publishers
RETURN count(DISTINCT d.id) AS documents

// A credited news agency counts once even when multiple publishers carry its report.
MATCH (c:Claim {id:$claim})<-[:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
WHERE NOT EXISTS { MATCH (:PublicPost)<-[:RECORDS_POST]-(q:Passage)-[:IN_DOCUMENT]->(d), (q)-[:CANDIDATE_FOR|EXPRESSES]->(c) }
OPTIONAL MATCH (d)-[:REPORTED_BY]->(outlet:Publisher)
RETURN coalesce(outlet.title,d.publisher) AS reporter, collect(DISTINCT d.id) AS documents
ORDER BY reporter

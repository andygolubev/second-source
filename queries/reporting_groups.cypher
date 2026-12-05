// A credited news agency counts once even when multiple publishers carry its report.
MATCH (c:Claim {id:$claim})<-[:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
WHERE NOT d.id IN $documents AND NOT d.publisher IN $publishers
  AND ($passage = '' OR p.id = $passage)
  AND NOT EXISTS { MATCH (:PublicPost)<-[:RECORDS_POST]-(q:Passage)-[:IN_DOCUMENT]->(d), (q)-[:CANDIDATE_FOR|EXPRESSES]->(c) }
OPTIONAL MATCH (d)-[:REPORTED_BY]->(outlet:Publisher)
RETURN coalesce(d.reporter,outlet.title,d.publisher) AS reporter, collect(DISTINCT d.id) AS documents
ORDER BY reporter

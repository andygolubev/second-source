// A quotation match exists before a reviewer decides whether it supports the claim.
MATCH (c:Claim {id:$claim})<-[review:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
MATCH (c)<-[:LEAD_FOR]-(:Lead)-[:DISCOVERED]->(d)
RETURN DISTINCT d.id AS document, p.id AS passage, type(review) AS relation
ORDER BY document, passage

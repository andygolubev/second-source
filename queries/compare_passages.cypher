MATCH (:Claim {id:$claim})<-[r:EXPRESSES|CANDIDATE_FOR]-(p:Passage)-[:IN_DOCUMENT]->(d:Document)
RETURN p.id AS id, d.id AS document, d.title AS title,
       d.publisher AS publisher, d.url AS url, coalesce(d.short_title, d.publisher) AS label,
       collect(DISTINCT type(r)) AS relationships
ORDER BY label, document, id

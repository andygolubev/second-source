// One edition per cited document. Separate publications can credit the same newsroom.
MATCH (p:Passage)-[:IN_DOCUMENT]->(d:Document) WHERE p.id IN $ids
OPTIONAL MATCH (d)-[:REPORTED_BY]->(newsroom:Publisher)
RETURN DISTINCT d.id AS document, coalesce(d.reporter, newsroom.title, d.publisher) AS reporter
ORDER BY document

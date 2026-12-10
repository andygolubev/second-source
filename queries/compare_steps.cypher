MATCH (p:Passage)-[:IN_DOCUMENT]->(d:Document)
WHERE p.id IN $ids
RETURN p.id AS id, p.text AS text, p.why AS why, d.id AS document,
       coalesce(d.short_title, d.publisher) AS label, d.url AS url

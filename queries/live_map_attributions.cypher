// A reviewer identified this other passage as the source of the selected words.
MATCH (:Claim {id:$claim})<-[:EXPRESSES]-(p:Passage)-[:ATTRIBUTES_TO]->(source:Passage)
MATCH (source)-[:IN_DOCUMENT]->(d:Document)
RETURN DISTINCT p.id AS passage, source.id AS target, d.id AS document, d.publisher AS publisher,
       d.title AS title, d.url AS url
ORDER BY passage, document, target

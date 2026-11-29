// A page can be found in several searches. Count it once across the saved investigation.
MATCH (:Claim {id:$claim})<-[:LEAD_FOR]-(:Lead)-[:DISCOVERED]->(d:Document)
WITH DISTINCT d
OPTIONAL MATCH (d)<-[:IN_DOCUMENT]-(p:Passage)-[:CANDIDATE_FOR|EXPRESSES]->(:Claim {id:$claim})
OPTIONAL MATCH (p)-[:LINKS_TO]->(u:WebReference)
RETURN count(DISTINCT d.id) AS pages, count(DISTINCT p.id) AS passages,
       count(DISTINCT u.url) AS links,
       collect(DISTINCT coalesce(d.date, d.published_at, d.estimated_page_date)) AS dates

// Only links actually present in a matched passage can suggest another page.
MATCH (:Claim {id:$claim})<-[:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[l:LINKS_TO]->(u:WebReference),
      (p)-[:IN_DOCUMENT]->(d:Document)
RETURN DISTINCT p.id AS passage, d.url AS referrer, p.text AS context, u.url AS url, l.label AS label
ORDER BY passage, url LIMIT 20

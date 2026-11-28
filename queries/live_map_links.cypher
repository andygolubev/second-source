// Only explicit links inside matched text; a hyperlink is not a support edge.
MATCH (:Claim {id:$claim})<-[:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[l:LINKS_TO]->(u:WebReference)
RETURN p.id AS passage, u.url AS url, l.label AS label ORDER BY passage, url

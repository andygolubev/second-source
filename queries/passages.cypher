MATCH (p:Passage)-[:EXPRESSES]->(:Claim {id:$claim})
MATCH (p)-[:IN_DOCUMENT]->(d:Document)
RETURN properties(p) AS passage, properties(d) AS source ORDER BY p.id

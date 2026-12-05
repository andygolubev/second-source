// Multiple captures or a direct read of the same permalink still document one utterance.
MATCH (:Claim {id:$claim})<-[:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[r:RECORDS_POST]->(s:PublicPost),
      (p)-[:IN_DOCUMENT]->(d:Document)
WHERE NOT d.id IN $documents AND NOT d.publisher IN $publishers
  AND ($passage = '' OR p.id = $passage)
RETURN count(DISTINCT s.id) AS statements,
       count(DISTINCT CASE WHEN r.method='direct' THEN s.id END) AS direct

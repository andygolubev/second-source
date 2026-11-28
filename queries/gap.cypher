MATCH (c:Claim {id:$claim})
OPTIONAL MATCH (c)<-[:EXPRESSES]-(p:Passage)
OPTIONAL MATCH (p)-[:ATTRIBUTES_TO*0..6]->(:Passage)-[:REPORTS]->(:Measurement)-[:USES]->(o:Origin)
WITH c, count(DISTINCT p.id) AS reports,
     count(DISTINCT CASE WHEN o IS NOT NULL THEN p.id ELSE null END) AS resolved,
     count(DISTINCT o.id) AS origins
OPTIONAL MATCH (c)<-[:LEAD_FOR]-(l:Lead)
WHERE l.status <> 'Reviewed'
WITH c, origins, reports, resolved, count(DISTINCT l.id) AS leads
WITH c, origins, reports - resolved + leads + $branches AS unresolved
WHERE origins <= 1 OR unresolved > 0
RETURN CASE WHEN unresolved > 0 THEN 'An evidence origin remains unresolved'
            WHEN origins = 1 THEN 'One verified collection supports this claim'
            ELSE 'No collection has been verified' END AS reason,
       left(CASE WHEN unresolved > 0 THEN 'Find the original report or observation collection for '
                 ELSE 'Find an independent replication with a separate cohort studying ' END
            + coalesce(c.search_scope, CASE WHEN c.scope = c.title THEN c.title ELSE c.title + ' ' + c.scope END), 400) AS search

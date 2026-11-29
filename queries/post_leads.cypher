// An attributed utterance stays a lead until a retrieved passage records the same post.
MATCH (c:Claim {id:$claim})<-[:CANDIDATE_FOR|EXPRESSES]-(p:Passage)-[:SEEKS_POST]->(l:PostLead)
OPTIONAL MATCH (l)-[:RESOLVED_TO]->(s:PublicPost)<-[r:RECORDS_POST]-(q:Passage)-[:CANDIDATE_FOR|EXPRESSES]->(c)
RETURN DISTINCT l.id AS id, p.id AS passage, p.document AS document,
       l.platform AS platform, l.speaker AS speaker, l.words AS words, l.original_url AS original_url,
       s.id AS post, s.url AS url, r.method AS method, r.timestamp AS timestamp,
       q.document AS evidence_document, q.id AS evidence_passage
ORDER BY id, method, passage

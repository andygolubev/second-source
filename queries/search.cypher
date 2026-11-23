MATCH (p:Passage)
SEARCH p IN (FULLTEXT INDEX passage_text FOR $query LIMIT 20) SCORE AS score
RETURN p.id AS id, p.text AS text, p.claim AS claim, p.publisher AS publisher, score
ORDER BY score DESC, id

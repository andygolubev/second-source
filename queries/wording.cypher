// Recorded quote-post links near passages expressing the selected claim.
// Social attribution is independent of the support and exclusion queries.
MATCH (:Claim {id:$claim})<-[:EXPRESSES]-(anchor:Passage)
MATCH (anchor)-[:QUOTES_POST*0..4]-(later:Passage)
MATCH (later)-[link:QUOTES_POST]->(earlier:Passage)
MATCH (earlier)-[:IN_DOCUMENT]->(original:Document)
MATCH (later)-[:IN_DOCUMENT]->(repost:Document)
RETURN DISTINCT earlier.text AS before, original.publisher AS author,
       original.url AS original_url, original.date AS original_date,
       later.text AS after, later.claim AS claim, repost.publisher AS writer,
       repost.url AS repost_url, repost.published_at AS published,
       earlier.context_excerpt AS context, link.before_phrase AS before_phrase,
       link.after_phrase AS after_phrase, link.change AS change, link.note AS note
ORDER BY published

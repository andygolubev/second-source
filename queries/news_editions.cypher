// A syndicated edition belongs to the report named by its credit.
MATCH (edition:Source)-[:REPUBLISHES]->(report:Source)
WHERE edition.day <= $day AND report.day <= $day
RETURN report.id AS report, count(DISTINCT edition.id) AS copies,
       collect(DISTINCT edition.id) AS editions
ORDER BY report.id

// Inclusive publication day. Count documents independently of citation fan-out.
MATCH (s:Source)
WHERE s.day <= $day
RETURN count(s) AS total,
       sum(CASE WHEN s.kind = 'tweet' THEN 1 ELSE 0 END) AS posts,
       sum(CASE WHEN s.kind = 'report' THEN 1 ELSE 0 END) AS reports,
       count(DISTINCT CASE WHEN s.kind = 'report' THEN s.pub END) AS reporters,
       sum(CASE WHEN s.kind = 'copy' THEN 1 ELSE 0 END) AS copies

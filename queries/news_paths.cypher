// Source roles limit a chain to edition -> newsroom report -> social post.
MATCH path=(s:Source)-[:CITES_POST|REPUBLISHES*0..2]->(:Source)
RETURN s.id AS source, [item IN nodes(path) | item.id] AS trail
ORDER BY source

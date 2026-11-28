MATCH (child:Source)-[link]->(parent:Source)
RETURN child.id AS child, parent.id AS parent, type(link) AS kind, link.proof AS proof
ORDER BY child.id, parent.id

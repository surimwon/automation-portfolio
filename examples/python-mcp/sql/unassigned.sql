SELECT t.id, i.category, t.state, :now-i.created_at AS age_seconds
FROM tickets AS t JOIN intake AS i ON t.id=i.id
WHERE t.owner IS NULL AND t.state != 'done'
ORDER BY i.created_at, t.id;

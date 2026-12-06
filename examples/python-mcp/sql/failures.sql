SELECT channel, state, COUNT(*) AS count, SUM(attempts) AS attempts
FROM outbox WHERE state != 'sent'
GROUP BY channel, state ORDER BY channel, state;

-- 재현용 기준: 접수 후 24시간이 지난 미완료 요청. 영업일 SLA가 아님.
SELECT t.id, t.owner, t.state, :now-i.created_at AS age_seconds
FROM tickets AS t JOIN intake AS i ON t.id=i.id
WHERE t.state != 'done' AND i.created_at <= :now - :sla
ORDER BY i.created_at, t.id;

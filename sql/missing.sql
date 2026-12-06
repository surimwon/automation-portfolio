-- 접수 원장과 처리 테이블을 대조한다. 유예 시간 이내는 누락 후보에서 제외.
-- Parameters: :now (Unix UTC seconds), :grace (seconds).
SELECT i.id, i.category, :now - i.created_at AS age_seconds
FROM intake AS i LEFT JOIN tickets AS t ON t.id = i.id
WHERE t.id IS NULL AND i.created_at <= :now - :grace
ORDER BY i.created_at, i.id;

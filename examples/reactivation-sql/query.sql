-- 제출용 가상 데이터 재현 예제. 당시 Sigma 원본 쿼리가 아님.
-- users 및 동의 테이블은 기준일 스냅샷을 가정. 환불·성공결제 제외조건은 데모 검증 규칙.
WITH paid_before AS (
  SELECT DISTINCT user_id FROM payments
  WHERE status = 'succeeded' AND amount > 0
    AND refunded = 0 AND paid_at < '2026-06-17'
)
SELECT u.user_id, u.email
FROM users u
JOIN paid_before p ON p.user_id = u.user_id
JOIN marketing_consent c ON c.user_id = u.user_id
WHERE u.current_plan = 'free'
  AND c.email_opt_in = 1
  AND u.country = 'US'
ORDER BY u.user_id;
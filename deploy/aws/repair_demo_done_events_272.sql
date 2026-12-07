-- #272: 배포 뒤 별도 승인받은 staging DB에서만 수동 실행. seed/undo 불필요.
-- 역사 고객 h001~h600 및 시연 업체 01~12의 누락 이력만 추가.
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT pg_advisory_xact_lock(hashtext('mitjip:demo-vendors:done-events:272'));

WITH missing AS (
    SELECT d.id AS deal_id, p.owner_id, d.done_posted_at
    FROM deals d
    JOIN projects p ON p.id = d.project_id
    JOIN users c ON c.id = p.owner_id AND c.role = 'customer'
    JOIN users v ON v.id = d.vendor_id AND v.role = 'vendor'
    JOIN visits vi ON vi.id = d.visit_id AND vi.project_id = p.id
                  AND vi.vendor_id = d.vendor_id AND vi.trade = d.trade
    WHERE d.status = 'done' AND d.done_posted_at IS NOT NULL
      AND d.work_done_on IS NOT NULL AND p.source = 'member' AND vi.status = 'chosen'
      AND c.email IN (
          SELECT 'v4m-h' || lpad(n::text, 3, '0') || '@mitjip.test'
          FROM generate_series(1, 600) AS g(n)
      )
      AND v.email IN (
          SELECT 'v4m-' || lpad(n::text, 2, '0') || '@mitjip.test'
          FROM generate_series(1, 12) AS g(n)
      )
      AND NOT EXISTS (
          SELECT 1 FROM deal_events e WHERE e.deal_id = d.id AND e.to_status = 'done'
      )
), inserted AS (
    INSERT INTO deal_events (id, deal_id, from_status, to_status, by_id, code, at)
    SELECT gen_random_uuid(), deal_id, 'checking', 'done', owner_id, 'checked', done_posted_at
    FROM missing
    RETURNING deal_id
)
SELECT count(*) AS inserted_events FROM inserted;

COMMIT;

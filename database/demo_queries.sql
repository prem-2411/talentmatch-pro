-- Handy queries for demonstrating the DBMS features (viva / report screenshots)
USE talentmatch;

-- 1. Views
SELECT * FROM vw_hiring_funnel;
SELECT * FROM vw_skill_demand ORDER BY open_jobs DESC LIMIT 10;
SELECT * FROM vw_monthly_applications;

-- 2. Stored procedures
CALL sp_hiring_funnel(NULL);
-- CALL sp_update_application_status(1, 'shortlisted', 2);
-- CALL sp_schedule_interview(1, 2, '2026-12-20 10:00:00', 45, 'online', 'https://meet.example.com/abc', @iid);

-- 3. Audit trail written by triggers
SELECT audit_id, table_name, record_id, action, new_values, changed_by, changed_at
FROM audit_log ORDER BY audit_id DESC LIMIT 20;
SELECT * FROM application_status_history ORDER BY history_id DESC LIMIT 20;

-- 4. Index usage (should show idx_app_job_status)
EXPLAIN SELECT * FROM applications WHERE job_id = 1 AND status = 'shortlisted';

-- 5. Full-text job search
SELECT job_id, title FROM jobs WHERE MATCH(title, description) AGAINST('python backend' IN NATURAL LANGUAGE MODE);

-- 6. Illegal transition is blocked by trigger (expected error 1644)
-- UPDATE applications SET status = 'selected' WHERE status = 'applied' LIMIT 1;

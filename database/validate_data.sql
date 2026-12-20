-- Run in SSMS after the generator's transactional load.
SELECT COUNT(*) AS employee_count, COUNT(DISTINCT employee_id) AS unique_ids,
       COUNT(DISTINCT dataset_version) AS versions, MIN(dataset_version) AS version,
       SUM(CASE WHEN available_capacity_pct IS NOT NULL OR availability_as_of IS NOT NULL THEN 1 ELSE 0 END) AS invalid_availability
FROM dbo.emp_normalized;
SELECT employee_id, employee_name, current_role_code, total_experience_months,
       skills_json, projects_json, domains_json, competencies_json
FROM dbo.emp_normalized
WHERE employee_id IN ('EMP001','EMP002','EMP003','EMP004','EMP005','EMP008','EMP009','EMP010','EMP011','EMP014')
ORDER BY employee_id;
-- The exact SQL gold query is database/reference_queries.sql.

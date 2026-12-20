-- Only this employee-level projection is consumed by the RAG application.
-- JSON arrays retain the adopted 06_Data_Specification.md contract.
CREATE VIEW dbo.emp_normalized AS
SELECT
    m.employee_id, m.employee_name, m.current_role_code, m.total_experience_months,
    COALESCE((
        SELECT x.skill_code, x.evidence_status, x.level,
            JSON_QUERY(CONCAT(N'[', (
                SELECT STRING_AGG(CONVERT(NVARCHAR(MAX),
                    N'"PROJECT:' + r.project_id + N'/EVIDENCE:' + r.evidence_id + N'"'), N',')
                    WITHIN GROUP (ORDER BY r.project_id, r.evidence_id)
                FROM dbo.emp_skill_evidence AS r
                WHERE r.employee_id=x.employee_id AND r.skill_code=x.skill_code
            ), N']')) AS evidence_refs
        FROM dbo.emp_skills AS x
        WHERE x.employee_id=m.employee_id
        ORDER BY x.skill_code
        FOR JSON PATH, INCLUDE_NULL_VALUES
    ), N'[]') AS skills_json,
    COALESCE((
        SELECT p.project_id, p.title, p.domain_code, p.role_code,
            p.start_month, p.end_month, p.duration_months,
            JSON_QUERY(COALESCE((
                SELECT e.evidence_id, e.evidence_type, e.statement
                FROM dbo.emp_project_evidence AS e
                WHERE e.employee_id=p.employee_id AND e.project_id=p.project_id
                ORDER BY e.evidence_id
                FOR JSON PATH, INCLUDE_NULL_VALUES
            ), N'[]')) AS evidence_items
        FROM dbo.emp_projects AS p
        WHERE p.employee_id=m.employee_id
        ORDER BY p.project_id
        FOR JSON PATH, INCLUDE_NULL_VALUES
    ), N'[]') AS projects_json,
    COALESCE((
        SELECT x.domain_code, x.evidence_status, x.level,
            JSON_QUERY(CONCAT(N'[', (
                SELECT STRING_AGG(CONVERT(NVARCHAR(MAX),
                    N'"PROJECT:' + r.project_id + N'/EVIDENCE:' + r.evidence_id + N'"'), N',')
                    WITHIN GROUP (ORDER BY r.project_id, r.evidence_id)
                FROM dbo.emp_domain_evidence AS r
                WHERE r.employee_id=x.employee_id AND r.domain_code=x.domain_code
            ), N']')) AS evidence_refs
        FROM dbo.emp_domains AS x
        WHERE x.employee_id=m.employee_id
        ORDER BY x.domain_code
        FOR JSON PATH, INCLUDE_NULL_VALUES
    ), N'[]') AS domains_json,
    COALESCE((
        SELECT x.competency_code, x.evidence_status, x.level,
            JSON_QUERY(CONCAT(N'[', (
                SELECT STRING_AGG(CONVERT(NVARCHAR(MAX),
                    N'"PROJECT:' + r.project_id + N'/EVIDENCE:' + r.evidence_id + N'"'), N',')
                    WITHIN GROUP (ORDER BY r.project_id, r.evidence_id)
                FROM dbo.emp_leadership_evidence AS r
                WHERE r.employee_id=x.employee_id AND r.competency_code=x.competency_code
            ), N']')) AS evidence_refs
        FROM dbo.emp_leadership AS x
        WHERE x.employee_id=m.employee_id
        ORDER BY x.competency_code
        FOR JSON PATH, INCLUDE_NULL_VALUES
    ), N'[]') AS competencies_json,
    m.professional_summary, m.available_capacity_pct, m.availability_as_of,
    m.dataset_version, m.updated_at_utc
FROM dbo.emp_master AS m;
GO

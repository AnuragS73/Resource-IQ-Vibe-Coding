-- Independent SQL reference cases (06_Data_Specification.md, F01–F10).
-- Read-only. Return exact IDs, not only counts. F10 intentionally has no rows.
WITH skill_levels AS (
    SELECT p.employee_id,
           MAX(CASE WHEN s.skill_code='SQL' AND s.evidence_status='DOCUMENTED' THEN s.level END) AS sql_level,
           MAX(CASE WHEN s.skill_code='FABRIC_SETUP' AND s.evidence_status='DOCUMENTED' THEN s.level END) AS setup_level,
           MAX(CASE WHEN s.skill_code='GENAI_KNOWLEDGE' AND s.evidence_status='DOCUMENTED' THEN s.level END) AS genai_level,
           MAX(CASE WHEN s.skill_code='LLM_APP_DELIVERY' AND s.evidence_status='DOCUMENTED' THEN s.level END) AS llm_level
    FROM dbo.emp_normalized AS p
    OUTER APPLY OPENJSON(p.skills_json)
      WITH (skill_code VARCHAR(40), evidence_status VARCHAR(20), level INT) AS s
    GROUP BY p.employee_id
), domain_levels AS (
    SELECT p.employee_id,
           MAX(CASE WHEN d.domain_code='INSURANCE' AND d.evidence_status='DOCUMENTED' THEN d.level END) AS insurance_level
    FROM dbo.emp_normalized AS p
    OUTER APPLY OPENJSON(p.domains_json)
      WITH (domain_code VARCHAR(40), evidence_status VARCHAR(20), level INT) AS d
    GROUP BY p.employee_id
), facts AS (
    SELECT s.*, d.insurance_level,
          CASE WHEN s.sql_level>=2 AND s.setup_level>=2 AND s.genai_level>=1 AND s.llm_level>=2
               THEN 1 ELSE 0 END AS core_match
    FROM skill_levels AS s JOIN domain_levels AS d ON s.employee_id=d.employee_id
)
SELECT case_id, employee_id
FROM facts
CROSS APPLY (VALUES
    ('F01', CASE WHEN core_match=1 THEN 1 ELSE 0 END),
    ('F02', CASE WHEN sql_level>=2 THEN 1 ELSE 0 END),
    ('F03', CASE WHEN setup_level>=2 THEN 1 ELSE 0 END),
    ('F04', CASE WHEN genai_level>=1 THEN 1 ELSE 0 END),
    ('F05', CASE WHEN llm_level>=2 THEN 1 ELSE 0 END),
    ('F06', CASE WHEN sql_level>=2 OR setup_level>=2 THEN 1 ELSE 0 END),
    ('F07', CASE WHEN sql_level>=2 AND setup_level>=2 THEN 1 ELSE 0 END),
    ('F08', CASE WHEN sql_level>=2 AND genai_level>=1 THEN 1 ELSE 0 END),
    ('F09', CASE WHEN core_match=1 AND insurance_level>=3 THEN 1 ELSE 0 END),
    ('F10', CASE WHEN core_match=1 AND employee_id NOT BETWEEN 'EMP001' AND 'EMP008' THEN 1 ELSE 0 END)
) AS c(case_id, is_match)
WHERE is_match=1
ORDER BY case_id, employee_id;

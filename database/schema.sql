-- ResourceIQ V1.0 / Option B. Run ONLY through load_employee_data.py
-- in the dedicated empty ResourceIQ_DB. SQL Server 2017+; compatibility >= 130.
CREATE TABLE dbo.emp_master (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL PRIMARY KEY,
    employee_name NVARCHAR(100) NOT NULL CHECK (LEN(LTRIM(RTRIM(employee_name))) > 0),
    current_role_code VARCHAR(40) NOT NULL CHECK (current_role_code COLLATE Latin1_General_100_BIN2 IN ('DATA_ANALYST', 'BUSINESS_ANALYST', 'BI_DEVELOPER', 'DATA_ENGINEER', 'AI_ENGINEER', 'DATA_SCIENTIST', 'PROJECT_MANAGER', 'CONSULTANT')),
    total_experience_months SMALLINT NULL CHECK (total_experience_months BETWEEN 0 AND 600),
    professional_summary NVARCHAR(1500) NULL,
    available_capacity_pct TINYINT NULL CHECK (available_capacity_pct IS NULL),
    availability_as_of DATE NULL CHECK (availability_as_of IS NULL),
    dataset_version VARCHAR(40) NOT NULL CHECK (LEN(LTRIM(RTRIM(dataset_version))) > 0),
    updated_at_utc DATETIME2(0) NOT NULL,
    CONSTRAINT CK_emp_master_id CHECK (DATALENGTH(employee_id) = 6
        AND employee_id LIKE 'EMP[0-9][0-9][0-9]'
        AND employee_id BETWEEN 'EMP001' AND 'EMP100')
);
GO
CREATE TABLE dbo.emp_projects (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    project_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    title NVARCHAR(150) NOT NULL CHECK (LEN(LTRIM(RTRIM(title))) > 0),
    domain_code VARCHAR(40) NOT NULL CHECK (domain_code COLLATE Latin1_General_100_BIN2 IN ('INSURANCE', 'RETAIL', 'BANKING', 'ASSET_MANAGEMENT', 'GAMING', 'OTHER_APPROVED')),
    role_code VARCHAR(40) NOT NULL CHECK (role_code COLLATE Latin1_General_100_BIN2 IN ('DATA_ANALYST', 'BUSINESS_ANALYST', 'BI_DEVELOPER', 'DATA_ENGINEER', 'AI_ENGINEER', 'DATA_SCIENTIST', 'PROJECT_MANAGER', 'CONSULTANT')),
    start_month VARCHAR(7) NULL,
    end_month VARCHAR(7) NULL,
    duration_months SMALLINT NULL CHECK (duration_months BETWEEN 0 AND 600),
    PRIMARY KEY (employee_id, project_id),
    FOREIGN KEY (employee_id) REFERENCES dbo.emp_master(employee_id),
    CHECK (DATALENGTH(project_id)=4 AND project_id LIKE 'P[0-9][0-9][0-9]' AND project_id <> 'P000'),
    CHECK (start_month IS NULL OR (DATALENGTH(start_month)=7
        AND start_month LIKE '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
        AND TRY_CONVERT(DATE,start_month+'-01',23) IS NOT NULL)),
    CHECK (end_month IS NULL OR (DATALENGTH(end_month)=7
        AND end_month LIKE '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
        AND TRY_CONVERT(DATE,end_month+'-01',23) IS NOT NULL)),
    CHECK (start_month IS NULL OR end_month IS NULL OR
        (start_month<=end_month AND duration_months IS NOT NULL
        AND duration_months=DATEDIFF(MONTH,TRY_CONVERT(DATE,start_month+'-01',23),
            TRY_CONVERT(DATE,end_month+'-01',23))+1))
);
GO
CREATE TABLE dbo.emp_project_evidence (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    project_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    evidence_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    evidence_type VARCHAR(40) NOT NULL CHECK (evidence_type COLLATE Latin1_General_100_BIN2 IN ('SKILL', 'DOMAIN', 'TEAM_LEADERSHIP', 'DELIVERY_OWNERSHIP', 'STAKEHOLDER', 'OUTCOME')),
    statement NVARCHAR(1500) NOT NULL CHECK (LEN(LTRIM(RTRIM(statement))) > 0),
    PRIMARY KEY (employee_id, project_id, evidence_id),
    UNIQUE (employee_id, evidence_id),
    FOREIGN KEY (employee_id, project_id) REFERENCES dbo.emp_projects(employee_id,project_id),
    CHECK (DATALENGTH(evidence_id)=4 AND evidence_id LIKE 'E[0-9][0-9][0-9]' AND evidence_id <> 'E000')
);
GO
CREATE TABLE dbo.emp_skills (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    skill_code VARCHAR(40) COLLATE Latin1_General_100_BIN2 NOT NULL CHECK (skill_code COLLATE Latin1_General_100_BIN2 IN ('SQL', 'FABRIC_SETUP', 'GENAI_KNOWLEDGE', 'LLM_APP_DELIVERY', 'FABRIC_GENERAL', 'PYTHON', 'POWER_BI', 'DATA_MODELING', 'RAG')),
    evidence_status VARCHAR(20) COLLATE Latin1_General_100_BIN2 NOT NULL,
    level TINYINT NULL,
    PRIMARY KEY (employee_id,skill_code),
    FOREIGN KEY (employee_id) REFERENCES dbo.emp_master(employee_id),
    CHECK (
        (evidence_status = 'DOCUMENTED' AND level IS NOT NULL AND level BETWEEN 1 AND 3)
        OR (evidence_status = 'DOCUMENTED_ABSENT' AND level IS NOT NULL AND level = 0)
        OR (evidence_status = 'UNKNOWN' AND level IS NULL)
    )
);
GO
CREATE TABLE dbo.emp_domains (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    domain_code VARCHAR(40) COLLATE Latin1_General_100_BIN2 NOT NULL CHECK (domain_code COLLATE Latin1_General_100_BIN2 IN ('INSURANCE', 'RETAIL', 'BANKING', 'ASSET_MANAGEMENT', 'GAMING', 'OTHER_APPROVED')),
    evidence_status VARCHAR(20) COLLATE Latin1_General_100_BIN2 NOT NULL,
    level TINYINT NULL,
    PRIMARY KEY (employee_id,domain_code),
    FOREIGN KEY (employee_id) REFERENCES dbo.emp_master(employee_id),
    CHECK (
        (evidence_status = 'DOCUMENTED' AND level IS NOT NULL AND level BETWEEN 1 AND 3)
        OR (evidence_status = 'DOCUMENTED_ABSENT' AND level IS NOT NULL AND level = 0)
        OR (evidence_status = 'UNKNOWN' AND level IS NULL)
    )
);
GO
CREATE TABLE dbo.emp_leadership (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    competency_code VARCHAR(40) COLLATE Latin1_General_100_BIN2 NOT NULL CHECK (competency_code COLLATE Latin1_General_100_BIN2 IN ('DELIVERY_OWNERSHIP', 'TEAM_LEADERSHIP', 'STAKEHOLDER_MANAGEMENT')),
    evidence_status VARCHAR(20) COLLATE Latin1_General_100_BIN2 NOT NULL,
    level TINYINT NULL,
    PRIMARY KEY (employee_id,competency_code),
    FOREIGN KEY (employee_id) REFERENCES dbo.emp_master(employee_id),
    CHECK (
        (evidence_status = 'DOCUMENTED' AND level IS NOT NULL AND level BETWEEN 1 AND 3)
        OR (evidence_status = 'DOCUMENTED_ABSENT' AND level IS NOT NULL AND level = 0)
        OR (evidence_status = 'UNKNOWN' AND level IS NULL)
    )
);
GO
CREATE TABLE dbo.emp_skill_evidence (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    skill_code VARCHAR(40) COLLATE Latin1_General_100_BIN2 NOT NULL,
    project_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    evidence_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    PRIMARY KEY (employee_id,skill_code,project_id,evidence_id),
    FOREIGN KEY (employee_id,skill_code) REFERENCES dbo.emp_skills(employee_id,skill_code),
    FOREIGN KEY (employee_id,project_id,evidence_id)
        REFERENCES dbo.emp_project_evidence(employee_id,project_id,evidence_id)
);
GO
CREATE TABLE dbo.emp_domain_evidence (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    domain_code VARCHAR(40) COLLATE Latin1_General_100_BIN2 NOT NULL,
    project_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    evidence_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    PRIMARY KEY (employee_id,domain_code,project_id,evidence_id),
    FOREIGN KEY (employee_id,domain_code) REFERENCES dbo.emp_domains(employee_id,domain_code),
    FOREIGN KEY (employee_id,project_id,evidence_id)
        REFERENCES dbo.emp_project_evidence(employee_id,project_id,evidence_id)
);
GO
CREATE TABLE dbo.emp_leadership_evidence (
    employee_id VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
    competency_code VARCHAR(40) COLLATE Latin1_General_100_BIN2 NOT NULL,
    project_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    evidence_id VARCHAR(4) COLLATE Latin1_General_100_BIN2 NOT NULL,
    PRIMARY KEY (employee_id,competency_code,project_id,evidence_id),
    FOREIGN KEY (employee_id,competency_code) REFERENCES dbo.emp_leadership(employee_id,competency_code),
    FOREIGN KEY (employee_id,project_id,evidence_id)
        REFERENCES dbo.emp_project_evidence(employee_id,project_id,evidence_id)
);
GO

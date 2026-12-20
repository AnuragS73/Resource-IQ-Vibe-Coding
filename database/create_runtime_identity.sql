/*
    Manual DBA script for the ResourceIQ read-only SQL runtime identity.

    DO NOT execute automatically. The server currently uses Windows-only
    authentication, so the first guard intentionally stops this script until
    the owner approves and an administrator enables Mixed Mode, or the owner
    chooses the Windows-login alternative documented with the execution report.

    If SQL Authentication is approved and enabled:
    - Connect to the local SQL Server as an authorized DBA.
    - Replace the password placeholder in this unsaved SSMS query window.
    - Use a unique strong secret; never save, commit, or share the edited script.
    - Execute only after owner approval.

    The only application object granted is dbo.emp_normalized. Its same-owner
    view dependencies do not require direct rights to the underlying tables.
*/

USE [master];
SET NOCOUNT ON;

IF CONVERT(int, SERVERPROPERTY('IsIntegratedSecurityOnly')) = 1
BEGIN
    ;THROW 51000,
        'SQL Server Authentication is disabled. Stop; obtain owner approval before enabling Mixed Mode or use an approved Windows login.',
        1;
END;

IF DB_ID(N'ResourceIQ_DB') IS NULL
BEGIN
    ;THROW 51001, 'ResourceIQ_DB does not exist; no identity was created.', 1;
END;

IF OBJECT_ID(N'ResourceIQ_DB.dbo.emp_normalized', N'V') IS NULL
BEGIN
    ;THROW 51002, 'dbo.emp_normalized view is missing; no identity was created.', 1;
END;

DECLARE @RuntimePassword nvarchar(128) =
    N'<REPLACE_WITH_UNIQUE_STRONG_PASSWORD_IN_UNSAVED_SSMS_WINDOW>';

IF NOT EXISTS
(
    SELECT 1
    FROM sys.server_principals
    WHERE name = N'resourceiq_reader'
)
BEGIN
    IF @RuntimePassword =
       N'<REPLACE_WITH_UNIQUE_STRONG_PASSWORD_IN_UNSAVED_SSMS_WINDOW>'
    BEGIN
        ;THROW 51003, 'Replace the SQL login password placeholder before execution.', 1;
    END;

    DECLARE @CreateLogin nvarchar(max) =
        N'CREATE LOGIN [resourceiq_reader] WITH PASSWORD = ' +
        QUOTENAME(@RuntimePassword, N'''') +
        N', CHECK_POLICY = ON, CHECK_EXPIRATION = OFF;';
    EXEC sys.sp_executesql @CreateLogin;
END
ELSE IF NOT EXISTS
(
    SELECT 1
    FROM sys.server_principals
    WHERE name = N'resourceiq_reader'
      AND type_desc = N'SQL_LOGIN'
      AND is_disabled = 0
)
BEGIN
    ;THROW 51004,
        'resourceiq_reader already exists but is not an enabled SQL_LOGIN; inspect manually, no existing login was changed.',
        1;
END;

SET @RuntimePassword = NULL;

IF EXISTS
(
    SELECT 1
    FROM sys.server_role_members AS rm
    JOIN sys.server_principals AS member_principal
      ON member_principal.principal_id = rm.member_principal_id
    JOIN sys.server_principals AS role_principal
      ON role_principal.principal_id = rm.role_principal_id
    WHERE member_principal.name = N'resourceiq_reader'
      AND role_principal.name <> N'public'
)
BEGIN
    ;THROW 51005,
        'resourceiq_reader has server-role membership; inspect manually, no roles were changed.',
        1;
END;

IF EXISTS
(
    SELECT 1
    FROM sys.server_permissions AS permission
    JOIN sys.server_principals AS principal
      ON principal.principal_id = permission.grantee_principal_id
    WHERE principal.name = N'resourceiq_reader'
      AND permission.state IN (N'G', N'W', N'D')
      AND NOT
      (
          permission.permission_name = N'CONNECT SQL'
          AND permission.state = N'G'
      )
)
BEGIN
    ;THROW 51006,
        'resourceiq_reader has unexpected explicit server permissions; inspect manually, no permissions were changed.',
        1;
END;

USE [ResourceIQ_DB];
SET NOCOUNT ON;

IF OBJECT_ID(N'dbo.emp_normalized', N'V') IS NULL
BEGIN
    ;THROW 51007, 'dbo.emp_normalized is not a view; no database grant was made.', 1;
END;

IF NOT EXISTS
(
    SELECT 1
    FROM sys.database_principals AS database_principal
    JOIN sys.server_principals AS server_principal
      ON server_principal.sid = database_principal.sid
    WHERE database_principal.name = N'resourceiq_reader'
      AND database_principal.type_desc = N'SQL_USER'
      AND server_principal.name = N'resourceiq_reader'
      AND server_principal.type_desc = N'SQL_LOGIN'
      AND server_principal.is_disabled = 0
)
BEGIN
    IF USER_ID(N'resourceiq_reader') IS NOT NULL
    BEGIN
        ;THROW 51008,
            'A database principal named resourceiq_reader exists but is not mapped to the expected login; inspect manually, no user was changed.',
            1;
    END;

    CREATE USER [resourceiq_reader] FOR LOGIN [resourceiq_reader];
END;

IF EXISTS
(
    SELECT 1
    FROM sys.database_role_members AS membership
    JOIN sys.database_principals AS member_principal
      ON member_principal.principal_id = membership.member_principal_id
    JOIN sys.database_principals AS role_principal
      ON role_principal.principal_id = membership.role_principal_id
    WHERE member_principal.name = N'resourceiq_reader'
      AND role_principal.name <> N'public'
)
BEGIN
    ;THROW 51009,
        'resourceiq_reader has database-role membership; inspect manually, no roles were changed.',
        1;
END;

IF EXISTS
(
    SELECT 1
    FROM sys.database_permissions AS permission
    WHERE permission.grantee_principal_id = USER_ID(N'resourceiq_reader')
      AND NOT
      (
          (
              permission.permission_name = N'SELECT'
              AND permission.class = 1
              AND permission.major_id = OBJECT_ID(N'dbo.emp_normalized')
              AND permission.state = N'G'
          )
          OR
          (
              permission.permission_name = N'CONNECT'
              AND permission.class = 0
              AND permission.major_id = 0
              AND permission.state = N'G'
          )
      )
)
BEGIN
    ;THROW 51010,
        'resourceiq_reader has unexpected explicit database permissions; inspect manually, no permissions were changed.',
        1;
END;

GRANT SELECT ON OBJECT::dbo.emp_normalized TO [resourceiq_reader];

/* Structural verification from the DBA session. */
SELECT
    DB_NAME() AS database_name,
    database_principal.name AS database_user,
    database_principal.type_desc AS database_user_type,
    server_principal.name AS mapped_login,
    server_principal.type_desc AS login_type,
    server_principal.is_disabled
FROM sys.database_principals AS database_principal
JOIN sys.server_principals AS server_principal
  ON server_principal.sid = database_principal.sid
WHERE database_principal.name = N'resourceiq_reader';

SELECT
    permission.permission_name,
    permission.state_desc,
    OBJECT_SCHEMA_NAME(permission.major_id) AS schema_name,
    OBJECT_NAME(permission.major_id) AS object_name
FROM sys.database_permissions AS permission
WHERE permission.grantee_principal_id = USER_ID(N'resourceiq_reader')
ORDER BY permission.permission_name, object_name;

SELECT
    role_principal.name AS database_role
FROM sys.database_role_members AS membership
JOIN sys.database_principals AS member_principal
  ON member_principal.principal_id = membership.member_principal_id
JOIN sys.database_principals AS role_principal
  ON role_principal.principal_id = membership.role_principal_id
WHERE member_principal.name = N'resourceiq_reader'
ORDER BY role_principal.name;

/*
    After owner approval and provisioning, open a NEW SSMS connection as
    resourceiq_reader and run these non-mutating acceptance checks:

    SELECT
        SUSER_SNAME() AS login_name,
        USER_NAME() AS database_user,
        DB_NAME() AS database_name,
        IS_SRVROLEMEMBER(N'sysadmin') AS is_sysadmin,
        IS_ROLEMEMBER(N'db_owner') AS is_db_owner,
        IS_ROLEMEMBER(N'db_datawriter') AS is_db_datawriter,
        IS_ROLEMEMBER(N'db_ddladmin') AS is_db_ddladmin;

    SELECT
        HAS_PERMS_BY_NAME(N'dbo.emp_normalized', N'OBJECT', N'SELECT') AS can_select_view,
        HAS_PERMS_BY_NAME(N'dbo.emp_normalized', N'OBJECT', N'INSERT') AS can_insert_view,
        HAS_PERMS_BY_NAME(N'dbo.emp_normalized', N'OBJECT', N'UPDATE') AS can_update_view,
        HAS_PERMS_BY_NAME(N'dbo.emp_normalized', N'OBJECT', N'DELETE') AS can_delete_view,
        HAS_PERMS_BY_NAME(N'dbo.emp_normalized', N'OBJECT', N'ALTER') AS can_alter_view,
        HAS_PERMS_BY_NAME(N'dbo.emp_normalized', N'OBJECT', N'CONTROL') AS can_control_view,
        HAS_PERMS_BY_NAME(N'dbo.emp_master', N'OBJECT', N'SELECT') AS can_select_underlying_table;

    SELECT COUNT(*) AS employee_count,
           COUNT(DISTINCT employee_id) AS distinct_employee_count
    FROM dbo.emp_normalized;

    Expected: login/database user resourceiq_reader; all privileged role flags
    are 0; can_select_view is 1; other listed permission checks are 0 or NULL
    when SQL Server metadata visibility prevents a definitive negative result;
    employee_count and distinct_employee_count are 100.
*/

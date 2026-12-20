"""Explicit offline SQL Server loader. First load only; never drops or replaces data."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import generate_synthetic_data as g

DB = "ResourceIQ_DB"
OBJECTS = tuple(g.TABLE_FIELDS) + ("emp_normalized",)
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

class LoadError(RuntimeError):
    pass

def read_fixture(source):
    profiles = json.loads((source/"employees.json").read_text(encoding="utf-8"))
    saved = json.loads((source/"manifest.json").read_text(encoding="utf-8"))
    g.validate(profiles)
    g.validate_gold(profiles)
    expected = g.manifest(profiles)
    if saved != expected or expected != g.manifest(g.build_profiles()):
        raise LoadError("Fixture/manifest does not match the fixed generator snapshot.")
    return profiles, saved

def load_settings(env_file):
    try:
        from pydantic import ValidationError
        from resourceiq.settings import ResourceIQSettings
    except ImportError:
        raise LoadError("Activate the verified project environment with SQLAlchemy, pyodbc and pydantic-settings.") from None
    try:
        settings = ResourceIQSettings(_env_file=env_file)
    except ValidationError:
        raise LoadError("Database configuration is missing or invalid; inspect local .env without sharing secrets.") from None
    if not settings.db_server.strip():
        raise LoadError("DB_SERVER is not configured in the local environment.")
    if settings.db_name != DB or settings.db_schema != "dbo":
        raise LoadError("The configured target must be ResourceIQ_DB with schema dbo.")
    if settings.db_auth_mode == "SQL" and (
        not settings.db_user.strip()
        or settings.db_password is None
        or not settings.db_password.get_secret_value()
    ):
        raise LoadError("SQL authentication requires DB_USER and DB_PASSWORD in the local environment.")
    return settings


def _odbc_value(value):
    return "{" + value.replace("}", "}}") + "}"


def build_odbc_connection_string(settings, database):
    driver = _odbc_value(settings.odbc_driver_name)
    server = _odbc_value(settings.db_server)
    target_database = _odbc_value(database)
    options = [
        f"DRIVER={driver}",
        f"SERVER={server}",
        f"DATABASE={target_database}",
    ]
    if settings.db_auth_mode == "WINDOWS":
        options.append("Trusted_Connection=yes")
    else:
        options.extend(
            (
                f"UID={_odbc_value(settings.db_user)}",
                f"PWD={_odbc_value(settings.db_password.get_secret_value())}",
            )
        )
    options.extend(
        (
            f"Encrypt={'yes' if settings.db_encrypt else 'no'}",
            f"TrustServerCertificate={'yes' if settings.db_trust_server_certificate else 'no'}",
            f"Connection Timeout={settings.sql_timeout_seconds}",
        )
    )
    return ";".join(options) + ";"


def create_engine_for(settings, database):
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    return create_engine(
        URL.create(
            "mssql+pyodbc",
            query={"odbc_connect": build_odbc_connection_string(settings, database)},
        ),
        echo=False,
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={"timeout": settings.sql_timeout_seconds},
    )


def ensure_database(master_engine):
    from sqlalchemy import text

    with master_engine.connect() as conn:
        major = conn.exec_driver_sql(
            "SELECT CONVERT(int, SERVERPROPERTY('ProductMajorVersion'))"
        ).scalar_one()
        if major is None or major < 14:
            raise LoadError("Requires SQL Server 2017 or later.")
        exists = conn.execute(
            text("SELECT DB_ID(:database_name)"),
            {"database_name": DB},
        ).scalar_one()

    if exists is None:
        with master_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.exec_driver_sql("CREATE DATABASE [ResourceIQ_DB]")

    with master_engine.connect() as conn:
        state, compatibility = conn.execute(
            text("SELECT state_desc, compatibility_level FROM sys.databases WHERE name=:database_name"),
            {"database_name": DB},
        ).one()
    if state != "ONLINE":
        raise LoadError("ResourceIQ_DB exists but is not ONLINE.")
    if compatibility is None or compatibility < 130:
        raise LoadError("ResourceIQ_DB must have compatibility level 130 or higher.")
    return exists is None

def database_guard(conn):
    name, version, compat = conn.exec_driver_sql(
        "SELECT DB_NAME(), CONVERT(int,SERVERPROPERTY('ProductMajorVersion')), compatibility_level "
        "FROM sys.databases WHERE name=DB_NAME()"
    ).one()
    if name != DB:
        raise LoadError(f"Refusing target other than {DB}.")
    if version is None or version < 14 or compat is None or compat < 130:
        raise LoadError("Requires SQL Server 2017+ and database compatibility >=130.")

def existing_objects(conn):
    return {
        row[0]
        for row in conn.exec_driver_sql(
            "SELECT name FROM sys.objects WHERE is_ms_shipped=0"
        )
    }

def execute_sql_file(conn, path):
    sql = path.read_text(encoding="utf-8")
    for batch in re.split(r"(?im)^\s*GO\s*$",sql):
        if batch.strip():
            conn.exec_driver_sql(batch)

def read_view(conn):
    from sqlalchemy import text
    # Column order/shape checked using SELECT *, then each name compared.
    result = conn.execute(text("SELECT * FROM dbo.emp_normalized ORDER BY employee_id"))
    if tuple(result.keys()) != g.FIELDS:
        raise LoadError("SQL view fields/order do not match the data specification.")
    profiles = []
    for row in result.mappings():
        p = dict(row)
        for key in (*g.ARRAYS, "projects_json"):
            p[key] = json.loads(p[key])
        stamp = p["updated_at_utc"]
        if not isinstance(stamp, datetime):
            raise LoadError("SQL timestamp type mismatch.")
        p["updated_at_utc"] = stamp.replace(tzinfo=timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
        profiles.append(p)
    g.validate(profiles)
    g.validate_gold(profiles)
    return profiles

def reconcile(conn, expected):
    actual = g.manifest(read_view(conn))
    if actual != expected:
        raise LoadError("SQL projection hashes do not match the frozen manifest.")
    sql = (g.ROOT/"database/reference_queries.sql").read_text(encoding="utf-8")
    results = {k:[] for k in g.EXPECTED}
    for case_id, employee_id in conn.exec_driver_sql(sql):
        results[case_id].append(employee_id)
    if results != g.EXPECTED:
        raise LoadError("Independent SQL filters do not match exact expected employee ID sets.")
    return actual

def insert_rows(conn, profiles):
    from sqlalchemy import text
    actual_counts = {}
    for table, rows in g.relational_rows(profiles).items():
        fields = g.TABLE_FIELDS[table]
        # All identifiers come from static code; values are bound.
        statement = text(f"INSERT INTO dbo.{table} ({', '.join('['+k+']' for k in fields)}) "
                         f"VALUES ({', '.join(':'+k for k in fields)})")
        if table == "emp_master":
            rows = [{**r, "updated_at_utc":datetime.fromisoformat(r["updated_at_utc"].replace("Z","+00:00")).replace(tzinfo=None)}
                    for r in rows]
        if rows:
            conn.execute(statement,rows)
        count = conn.exec_driver_sql(f"SELECT COUNT(*) FROM dbo.{table}").scalar_one()
        if count != len(rows):
            raise LoadError(f"{table}: row count differs from fixture.")
        actual_counts[table] = count
    return actual_counts

def verify_runtime_permissions(conn):
    # Require positive SELECT on the view and zero DML/DDL rights on the relevant
    # source objects. Metadata visibility may produce NULL: that is not proof.
    from sqlalchemy import text
    if conn.exec_driver_sql("SELECT HAS_PERMS_BY_NAME('dbo.emp_normalized','OBJECT','SELECT')").scalar_one() != 1:
        raise LoadError("Runtime needs SELECT on dbo.emp_normalized.")
    q = text("SELECT HAS_PERMS_BY_NAME(:object,'OBJECT',:permission)")
    # Permission visibility can be NULL for hidden objects; corroborate with
    # effective schema/database rights and require the principal sees only view.
    for obj in OBJECTS:
        for perm in ("INSERT","UPDATE","DELETE","ALTER","CONTROL"):
            result=conn.execute(q,{"object":"dbo."+obj,"permission":perm}).scalar_one()
            if result==1:
                raise LoadError(f"Runtime has prohibited {perm} on {obj}.")
        if obj!="emp_normalized":
            result=conn.execute(q,{"object":"dbo."+obj,"permission":"SELECT"}).scalar_one()
            if result==1:
                raise LoadError(f"Runtime has unnecessary direct SELECT on {obj}.")
    for scope, entity, perms in (("DATABASE",DB,("CREATE TABLE","CREATE VIEW","CREATE PROCEDURE","ALTER","CONTROL")),
                                  ("SCHEMA","dbo",("ALTER","CONTROL","INSERT","UPDATE","DELETE"))):
        for perm in perms:
            result=conn.execute(text("SELECT HAS_PERMS_BY_NAME(:entity,:scope,:permission)"),
                                {"entity":entity,"scope":scope,"permission":perm}).scalar_one()
            if result != 0:
                raise LoadError(f"Runtime {scope} {perm} must be demonstrably denied.")
    # This is a read-only effective-permission check, not a DML/DDL execution test.
    # DBA must review grants, inherited roles and any hidden objects.

def run(args):
    source = args.source.resolve()
    profiles, expected = read_fixture(source)
    settings = load_settings(args.env_file)
    database_created = False
    if not (args.verify_runtime or args.verify_only):
        master_engine = create_engine_for(settings, "master")
        try:
            database_created = ensure_database(master_engine)
        finally:
            master_engine.dispose()
    engine = create_engine_for(settings, DB)
    try:
        if args.verify_runtime or args.verify_only:
            with engine.connect() as conn:
                database_guard(conn)
                actual = reconcile(conn,expected)
                if args.verify_runtime:
                    verify_runtime_permissions(conn)
            print("SQL view hash and all ten independent SQL ID sets reconciled.")
            if args.verify_runtime:
                print("Runtime effective-permission checks passed; DBA must review hidden-object and role grants.")
            print("Snapshot SHA-256:", actual["snapshot_sha256"])
            return
        if args.confirm_db != DB:
            raise LoadError(f"First load requires --confirm-db {DB}.")
        try:
            with engine.begin() as conn:
                database_guard(conn)
                conn.exec_driver_sql("SET XACT_ABORT ON")
                # Serialize cooperating loaders on the dedicated database.
                result=conn.exec_driver_sql(
                    "SET NOCOUNT ON; DECLARE @r int; EXEC @r=sys.sp_getapplock "
                    "@Resource=N'ResourceIQ_V1_Snapshot', @LockMode='Exclusive', "
                    "@LockOwner='Transaction', @LockTimeout=10000; SELECT @r"
                ).scalar_one()
                if result<0:
                    raise LoadError("Unable to acquire offline snapshot load lock.")
                existing=existing_objects(conn)
                if existing:
                    raise LoadError("Target database contains existing user objects; refusing all overwrite/reload. "
                                    "Use --verify-only to reconcile an existing snapshot.")
                execute_sql_file(conn,g.ROOT/"database/schema.sql")
                execute_sql_file(conn,g.ROOT/"database/create_view.sql")
                counts = insert_rows(conn,profiles)
                reconcile(conn,expected)
                if args.rollback_probe:
                    raise ProbeRollback()
        except ProbeRollback:
            with engine.connect() as conn:
                database_guard(conn)
                if existing_objects(conn):
                    raise LoadError("Rollback probe failed: ResourceIQ objects still exist.")
            print("Intentional rollback probe passed; no ResourceIQ objects remain.")
            return
        print("Committed exactly 100 employees; relational row counts, view hashes and SQL gold sets reconciled.")
        print("Database created:", database_created)
        print("Physical table counts:", json.dumps(counts, sort_keys=True))
        print("View row count:", len(profiles))
        print("Snapshot SHA-256:",expected["snapshot_sha256"])
    finally:
        engine.dispose()

class ProbeRollback(Exception):
    pass

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=g.ROOT/"data"/"synthetic")
    p.add_argument("--env-file",type=Path,default=g.ROOT/".env")
    p.add_argument("--confirm-db")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--verify-runtime",action="store_true")
    mode.add_argument("--rollback-probe",action="store_true")
    args=p.parse_args()
    if not (args.verify_only or args.verify_runtime) and args.confirm_db != DB:
        p.error(f"SQL write mode requires --confirm-db {DB}")
    try:
        run(args)
    except LoadError as exc:
        print(f"ABORTED: {exc}",file=sys.stderr)
        raise SystemExit(1) from None
    except Exception as exc:
        # SQL/ODBC messages may expose secrets or environment information; keep
        # normal CLI error output deliberately redacted.
        print(f"ABORTED ({type(exc).__name__}); no successful load was reported. "
              "Review the local SQL instance, driver, fixture and permissions.",file=sys.stderr)
        raise SystemExit(1) from None

if __name__=="__main__":
    main()

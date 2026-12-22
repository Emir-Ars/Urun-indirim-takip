"""API'nin okuma ve satıcı bağlantı havuzları ile rol/şema hazırlık denetimleri."""

import os

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import ConnectionPool

from app.database.migrate import MigrationError, pending

READ_OBJECTS = (
    "schema_migrations",
    "platforms",
    "products",
    "listings",
    "collection_runs",
    "listing_checks",
    "product_run_prices",
    "market_history",
)

# Satıcı rolünün yazabildiği tablolar; hard DELETE yalnız idempotency_keys'tedir.
SELLER_TABLES = (
    "seller_listings",
    "scrape_jobs",
    "idempotency_keys",
    "price_recommendations",
    "seller_alerts",
)

ROLE_CHECK_QUERY = """
WITH reader AS (
    SELECT oid, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
           rolinherit, rolreplication, rolbypassrls
    FROM pg_roles
    WHERE rolname = current_user
)
SELECT
    current_database(),
    current_user,
    session_user,
    current_setting('default_transaction_read_only'),
    r.rolcanlogin,
    r.rolsuper,
    r.rolcreatedb,
    r.rolcreaterole,
    r.rolinherit,
    r.rolreplication,
    r.rolbypassrls,
    (
        EXISTS (SELECT 1 FROM pg_auth_members WHERE member = r.oid)
        OR EXISTS (SELECT 1 FROM pg_database WHERE datdba = r.oid)
        OR EXISTS (SELECT 1 FROM pg_namespace WHERE nspowner = r.oid)
        OR EXISTS (SELECT 1 FROM pg_class WHERE relowner = r.oid)
        OR has_database_privilege(current_user, current_database(), 'CREATE')
        OR has_schema_privilege(current_user, 'public', 'CREATE')
        OR EXISTS (
            SELECT 1
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
              AND (
                  has_table_privilege(
                      current_user,
                      c.oid,
                      'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'
                  )
                  OR has_any_column_privilege(
                      current_user,
                      c.oid,
                      'INSERT,UPDATE,REFERENCES'
                  )
              )
        )
    ) AS privileged
FROM reader r
"""

# scripts/satici_rolu.sql'deki izin sınırının çalışma anındaki karşılığı.
SELLER_ROLE_CHECK_QUERY = """
SELECT
    current_database(),
    current_user,
    session_user,
    r.rolcanlogin
        AND NOT (
            r.rolsuper OR r.rolcreatedb OR r.rolcreaterole
            OR r.rolinherit OR r.rolreplication OR r.rolbypassrls
        ) AS attributes_ok,
    (
        EXISTS (SELECT 1 FROM pg_auth_members WHERE member = r.oid)
        OR EXISTS (SELECT 1 FROM pg_database WHERE datdba = r.oid)
        OR EXISTS (SELECT 1 FROM pg_namespace WHERE nspowner = r.oid)
        OR EXISTS (SELECT 1 FROM pg_class WHERE relowner = r.oid)
        OR has_database_privilege(current_user, current_database(), 'CREATE')
        OR has_schema_privilege(current_user, 'public', 'CREATE')
        OR EXISTS (
            SELECT 1
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
              AND NOT (c.relname = ANY(%(tables)s))
              AND (
                  has_table_privilege(
                      current_user,
                      c.oid,
                      'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'
                  )
                  OR has_any_column_privilege(
                      current_user,
                      c.oid,
                      'INSERT,UPDATE,REFERENCES'
                  )
              )
        )
    ) AS privileged,
    (
        SELECT coalesce(bool_and(
            has_table_privilege(current_user, c.oid, 'SELECT')
            AND has_table_privilege(current_user, c.oid, 'INSERT')
            AND has_table_privilege(current_user, c.oid, 'UPDATE')
        ), true)
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relname = ANY(%(tables)s)
    ) AS writable
FROM pg_roles r
WHERE r.rolname = current_user
"""

OBJECTS_CHECK_QUERY = """
SELECT rel,
       to_regclass('public.' || rel) IS NOT NULL AS exists_ok,
       CASE
           WHEN to_regclass('public.' || rel) IS NOT NULL
           THEN has_table_privilege(current_user, 'public.' || rel, 'SELECT')
           ELSE false
       END AS select_ok
FROM unnest(%s::text[]) AS rel
"""


class UnavailableError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _checked_url(env: str) -> str:
    url = os.getenv(env, "").strip()
    if not url:
        raise RuntimeError(f"{env} tanımlı değil.")
    try:
        params = conninfo_to_dict(url)
    except psycopg.Error:
        raise RuntimeError(f"{env} geçerli bir PostgreSQL adresi değil.") from None
    if not params.get("user") or not params.get("dbname"):
        raise RuntimeError(f"{env} kullanıcı ve veritabanı içermeli.")
    return url


def create_pool() -> ConnectionPool:
    url = _checked_url("API_DATABASE_URL")
    return ConnectionPool(
        url,
        min_size=1,
        max_size=4,
        timeout=3,
        open=False,
        name="fiyat_takip_api",
        check=ConnectionPool.check_connection,
        kwargs={
            "autocommit": True,
            "connect_timeout": 3,
            "application_name": "fiyat_takip_api",
            "options": (
                "-c default_transaction_read_only=on -c statement_timeout=5s"
                " -c TimeZone=UTC -c search_path=pg_catalog,public"
            ),
        },
    )


def create_seller_pool() -> ConnectionPool | None:
    """Satıcı kayıtlarına yazan havuz; `SELLER_DATABASE_URL` yoksa None.

    `min_size=0`: bağlantı ilk satıcı isteğinde açılır; satıcı hesabı hazır
    olmayan bir kurulumda salt okunur uçlar etkilenmez.
    """
    if not os.getenv("SELLER_DATABASE_URL", "").strip():
        return None
    return ConnectionPool(
        _checked_url("SELLER_DATABASE_URL"),
        min_size=0,
        max_size=4,
        timeout=3,
        open=False,
        name="fiyat_takip_seller",
        check=ConnectionPool.check_connection,
        kwargs={
            "autocommit": True,
            "connect_timeout": 3,
            "application_name": "fiyat_takip_seller",
            "options": (
                "-c statement_timeout=5s -c lock_timeout=3s"
                " -c idle_in_transaction_session_timeout=10s"
                " -c TimeZone=UTC -c search_path=pg_catalog,public"
            ),
        },
    )


def validate_readiness(conn: psycopg.Connection) -> None:
    with conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '5s'")
        _validate_role(conn)
        _validate_objects(
            conn,
            READ_OBJECTS,
            UnavailableError(
                "read_access_denied", "API okuma hesabının izinleri uygun değil."
            ),
        )


def validate_seller_readiness(conn: psycopg.Connection) -> None:
    """Bağlantı satıcı rolünde mi, izin sınırı doğru mu ve şema güncel mi."""
    denied = UnavailableError(
        "seller_access_denied", "Satıcı hesabının izinleri uygun değil."
    )
    with conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        row = conn.execute(
            SELLER_ROLE_CHECK_QUERY, {"tables": list(SELLER_TABLES)}
        ).fetchone()
        if row is None:
            raise denied
        database, user, session_user, attributes_ok, privileged, writable = row
        expected = (
            "fiyat_takip_seller"
            if database == "fiyat_takip"
            else "fiyat_takip_seller_test" if database.endswith("_test") else None
        )
        if (
            expected is None
            or user != expected
            or session_user != expected
            or not attributes_ok
            or privileged
            or not writable
        ):
            raise denied
        _validate_objects(conn, READ_OBJECTS + SELLER_TABLES, denied)


def _validate_objects(
    conn: psycopg.Connection, names: tuple[str, ...], denied: UnavailableError
) -> None:
    rows = conn.execute(OBJECTS_CHECK_QUERY, (list(names),)).fetchall()
    if len(rows) != len(names) or any(not exists_ok for _, exists_ok, _ in rows):
        raise UnavailableError("schema_not_ready", "Veritabanı şeması hazır değil.")
    if any(not select_ok for _, _, select_ok in rows):
        raise denied
    try:
        waiting = pending(conn)
    except MigrationError:
        raise UnavailableError(
            "schema_not_ready", "Veritabanı şeması hazır değil."
        ) from None
    if waiting:
        raise UnavailableError("schema_not_ready", "Veritabanı şeması hazır değil.")


def _validate_role(conn: psycopg.Connection) -> None:
    row = conn.execute(ROLE_CHECK_QUERY).fetchone()
    if row is None:
        raise UnavailableError(
            "read_access_denied", "API okuma hesabının izinleri uygun değil."
        )
    database, user, session_user, read_only, *flags, privileged = row
    expected = (
        "fiyat_takip_api"
        if database == "fiyat_takip"
        else "fiyat_takip_api_test" if database.endswith("_test") else None
    )
    unsuitable = (
        expected is None
        or user != expected
        or session_user != expected
        or read_only != "on"
        or flags != [True, False, False, False, False, False, False]
        or bool(privileged)
    )
    if unsuitable:
        raise UnavailableError(
            "read_access_denied", "API okuma hesabının izinleri uygun değil."
        )

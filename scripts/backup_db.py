"""Back up the configured Samachar database.

    python -m scripts.backup_db [--out backups/samachar-2026-11-28.db]

SQLite uses the online backup API so the copy is consistent while the app runs.
Postgres shells out to ``pg_dump`` (passing credentials via environment
variables rather than CLI arguments) and falls back to a pure-Python
``asyncpg`` SQL dump when ``pg_dump`` is unavailable.
"""
import argparse
import asyncio
import contextlib
import gzip
import json
import os
import shutil
import sqlite3
import subprocess
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlencode, urlparse, urlunparse


def _resolve_database_url() -> str:
    """Resolve DATABASE_URL from env first, falling back to backend.config.settings."""
    env_url = (os.getenv("DATABASE_URL") or os.getenv("SAMACHAR_DATABASE_URL") or "").strip()
    if env_url:
        return env_url
    from backend.config import settings

    return settings.DATABASE_URL


def _resolve_output_path(raw_out: str, stamp: str, suffix: str) -> Path:
    out = Path(raw_out or f"backups/samachar-{stamp}")
    if not str(out).endswith(suffix):
        if suffix == ".sql.gz" and out.suffix == ".sql":
            out = Path(f"{out}.gz")
        elif suffix == ".sql.gz" and not out.suffix:
            out = Path(f"{out}.sql.gz")
        else:
            out = out.with_suffix(suffix)
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def _normalize_postgres_scheme(raw_url: str) -> str:
    if raw_url.startswith("postgres://"):
        return "postgresql://" + raw_url[len("postgres://"):]
    if raw_url.startswith("postgresql+"):
        _, rest = raw_url.split("://", 1)
        return "postgresql://" + rest
    return raw_url


def _redact_secrets(text: str, password: str | None, raw_url: str) -> str:
    redacted = text.replace(raw_url, "<redacted-database-url>")
    if password:
        redacted = redacted.replace(password, "<redacted>")
    return redacted


def _backup_sqlite(url: str, out: Path) -> None:
    raw_path = url.split("///", 1)[-1].split("?", 1)[0]
    source = Path(raw_path)
    if not source.is_file():
        raise SystemExit(f"SQLite database not found: {source}")
    with contextlib.closing(sqlite3.connect(source)) as src, contextlib.closing(sqlite3.connect(out)) as dst:
        src.backup(dst)


def _backup_postgres_pg_dump(url: str, out: Path) -> None:
    normalized = _normalize_postgres_scheme(url)
    parsed = urlparse(normalized)
    query = parse_qs(parsed.query, keep_blank_values=True)

    env = os.environ.copy()
    if parsed.hostname:
        env["PGHOST"] = parsed.hostname
    if parsed.port:
        env["PGPORT"] = str(parsed.port)
    if parsed.username:
        env["PGUSER"] = unquote(parsed.username)
    password = unquote(parsed.password) if parsed.password else None
    if password:
        env["PGPASSWORD"] = password
    db_name = parsed.path.lstrip("/")
    if db_name:
        env["PGDATABASE"] = db_name
    sslmode = query.get("sslmode", [None])[0]
    if sslmode:
        env["PGSSLMODE"] = sslmode

    proc = subprocess.Popen(
        ["pg_dump", "--no-owner", "--no-privileges"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    assert proc.stdout is not None
    assert proc.stderr is not None

    with gzip.open(out, "wb") as gz_out:
        while True:
            chunk = proc.stdout.read(65536)
            if not chunk:
                break
            gz_out.write(chunk)

    stderr_bytes = proc.stderr.read()
    returncode = proc.wait()
    if returncode != 0:
        if out.exists():
            out.unlink()
        err_msg = _redact_secrets(stderr_bytes.decode("utf-8", errors="replace").strip(), password, url)
        raise SystemExit(f"pg_dump failed (exit {returncode}): {err_msg or 'unknown error'}")


def _sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"'\\x{bytes(value).hex()}'::bytea"
    if isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False)
        return "'" + text.replace("'", "''") + "'"
    if isinstance(value, (datetime, date)):
        return "'" + value.isoformat().replace("'", "''") + "'"
    return "'" + str(value).replace("'", "''") + "'"


async def _dump_postgres_asyncpg(url: str, out: Path) -> None:
    import asyncpg

    normalized = _normalize_postgres_scheme(url)
    parsed = urlparse(normalized)
    password = unquote(parsed.password) if parsed.password else None
    query = parse_qs(parsed.query, keep_blank_values=True)
    sslmode = query.pop("sslmode", [None])[0]
    query.pop("channel_binding", None)
    clean_dsn = urlunparse(parsed._replace(query=urlencode(query, doseq=True)))

    connect_kwargs: dict[str, Any] = {}
    if sslmode and sslmode != "disable":
        connect_kwargs["ssl"] = "require" if sslmode == "require" else sslmode

    try:
        conn = await asyncpg.connect(clean_dsn, **connect_kwargs)
    except Exception as exc:
        raise SystemExit(f"Postgres connection failed: {_redact_secrets(str(exc), password, url)}") from None

    try:
        tables = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
        )
        with gzip.open(out, "wt", encoding="utf-8") as gz_out:
            gz_out.write("-- Samachar Postgres Python fallback backup\nBEGIN;\n")
            for record in tables:
                table = record["tablename"]
                quoted_table = '"' + table.replace('"', '""') + '"'
                rows = await conn.fetch(f"SELECT * FROM {quoted_table}")
                if not rows:
                    continue
                cols = list(rows[0].keys())
                quoted_cols = ", ".join('"' + c.replace('"', '""') + '"' for c in cols)
                gz_out.write(f"\n-- Table: {table} ({len(rows)} rows)\n")
                for row in rows:
                    vals = ", ".join(_sql_literal(row[c]) for c in cols)
                    gz_out.write(f"INSERT INTO {quoted_table} ({quoted_cols}) VALUES ({vals});\n")
            gz_out.write("\nCOMMIT;\n")
    finally:
        await conn.close()


def _backup_postgres(url: str, out: Path) -> None:
    if shutil.which("pg_dump"):
        _backup_postgres_pg_dump(url, out)
    else:
        asyncio.run(_dump_postgres_asyncpg(url, out))


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up the Samachar database")
    parser.add_argument("--out", default="", help="Optional output file path")
    args = parser.parse_args()

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    url = _resolve_database_url()

    if url.startswith("sqlite"):
        out = _resolve_output_path(args.out, stamp, ".db")
        _backup_sqlite(url, out)
    else:
        out = _resolve_output_path(args.out, stamp, ".sql.gz")
        _backup_postgres(url, out)

    size_mb = os.path.getsize(out) / (1024 * 1024)
    print(f"✓ Backup written to {out} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()

"""Back up the configured Samachar database.

    python -m scripts.backup_db [--out backups/samachar-2026-11-28.db]

SQLite uses the online backup API so the copy is consistent while the app runs.
Postgres shells out to pg_dump and keeps a compressed SQL dump.
"""
import argparse
import os
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path

from backend.config import settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up the Samachar database")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = Path(args.out or f"backups/samachar-{stamp}")
    out.parent.mkdir(parents=True, exist_ok=True)

    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        raw_path = url.split("///", 1)[-1]
        source = Path(raw_path)
        if not source.is_file():
            raise SystemExit(f"SQLite database not found: {source}")
        out = out.with_suffix(".db")
        with sqlite3.connect(source) as src, sqlite3.connect(out) as dst:
            src.backup(dst)
    else:
        out = out.with_suffix(".sql.gz")
        command = f'pg_dump "{url}" | gzip > "{out}"'
        subprocess.run(command, shell=True, check=True)

    size_mb = os.path.getsize(out) / (1024 * 1024)
    print(f"✓ Backup written to {out} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()

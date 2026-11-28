"""Rotate a Samachar account password from the command line.

    python -m scripts.rotate_admin --email admin@samachar.news --password 'new-secret'

Run this against the production database (or the host's shell) after a
credential is shared or exposed.
"""
import argparse
import asyncio

from sqlalchemy import select

from backend.auth.auth import hash_password
from backend.database import async_session
from backend.models.models import User


async def rotate(email: str, password: str) -> None:
    async with async_session() as db:
        result = await db.execute(select(User).where(User.email == email.strip().lower()))
        user = result.scalar_one_or_none()
        if user is None:
            raise SystemExit(f"No account found for {email}")
        user.hashed_password = hash_password(password)
        user.token_version = (user.token_version or 0) + 1  # invalidate old sessions
        await db.commit()
        print(f"✓ Password rotated for {email}; existing sessions were invalidated.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Rotate a Samachar password")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    asyncio.run(rotate(args.email, args.password))


if __name__ == "__main__":
    main()

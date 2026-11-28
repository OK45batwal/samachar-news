"""Point every absolute site URL in the static frontend at SITE_URL.

Run after a domain move:

    SITE_URL=https://example.com python -m scripts.set_site_url

Backend-generated links (email, sitemaps, RSS) read settings.SITE_URL directly,
so this script only rewrites committed static files.
"""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = os.getenv("SITE_URL", "https://samachar-news.antideploy.app").rstrip("/")

OLD_HOSTS = re.compile(
    r"https://samachar-news-2026\.web\.app"
    r"|https://samachar-news-2026\.firebaseapp\.com"
    r"|https://ok45batwal\.github\.io/samachar-news"
)

TARGETS = [
    *ROOT.glob("frontend/*.html"),
    *ROOT.glob("frontend/*.xml"),
    ROOT / "frontend" / "robots.txt",
]

changed = 0
for path in TARGETS:
    if not path.is_file():
        continue
    text = path.read_text(encoding="utf-8")
    updated = OLD_HOSTS.sub(SITE_URL, text)
    if updated != text:
        path.write_text(updated, encoding="utf-8")
        changed += 1

print(f"✓ {changed} file(s) now point at {SITE_URL}")

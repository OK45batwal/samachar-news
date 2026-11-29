"""
Automated UI/UX & Navigation Flow Audit Script for Samachar.
Validates:
1. Internal HTML links resolve to existing files.
2. Logo consistency across all views.
3. Mobile viewport & theme-color script presence.
4. CSS & JS asset inclusions.
"""
import glob
import json
import os
import re
import sys

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
HTML_FILES = glob.glob(os.path.join(FRONTEND_DIR, "*.html"))

ERRORS = []
WARNINGS = []

print(f"🔍 Starting UI/UX Development Audit on {len(HTML_FILES)} HTML files...")

for required_page in ("index.html", "home.html"):
    if not os.path.exists(os.path.join(FRONTEND_DIR, required_page)):
        ERRORS.append(f"[{required_page}] Missing required entrypoint HTML file.")

for file_path in HTML_FILES:
    rel_name = os.path.basename(file_path)
    if rel_name.startswith("google") and rel_name.endswith(".html"):
        continue
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Viewport tag check
    if 'name="viewport"' not in content:
        ERRORS.append(f"[{rel_name}] Missing mobile viewport meta tag.")

    # 2. Theme color tag check
    if 'name="theme-color"' not in content:
        WARNINGS.append(f"[{rel_name}] Missing meta theme-color tag.")

    # 3. Stylesheet checks
    for css in ["variables.css", "style.css", "layout.css"]:
        if css not in content:
            WARNINGS.append(f"[{rel_name}] Missing link to {css}")

    # 4. Logo Consistency Check
    if rel_name != "404.html" and 'class="logo"' in content:
        if "SAMACHAR" not in content:
            WARNINGS.append(f"[{rel_name}] Logo does not contain SAMACHAR text brand.")

    # 5. Check internal href links and local asset paths
    hrefs = re.findall(r'href=["\']([^"\']+\.html)(\?[^"\']*)?["\']', content)
    for href_file, _ in hrefs:
        if href_file.startswith(("http://", "https://", "//")):
            continue
        target_path = os.path.join(FRONTEND_DIR, href_file.lstrip("/"))
        if not os.path.exists(target_path):
            ERRORS.append(f"[{rel_name}] Broken navigation link to: {href_file}")

    assets = re.findall(r'(?:href|src)=["\'](/assets/[^"\'?]+)(?:\?[^"\']*)?["\']', content)
    for asset_path in assets:
        target_asset = os.path.join(FRONTEND_DIR, asset_path.lstrip("/"))
        if not os.path.exists(target_asset):
            ERRORS.append(f"[{rel_name}] Missing referenced asset: {asset_path}")

    # 6. Accessibility landmarks and skip link
    if rel_name not in ("404.html",):
        if 'class="skip-link"' not in content:
            WARNINGS.append(f"[{rel_name}] Missing skip-to-content link.")
        if 'id="mainContent"' not in content:
            WARNINGS.append(f"[{rel_name}] Missing #mainContent landmark target.")

    # 7. Stale hosting domain
    if "samachar-news-2026.web.app" in content:
        ERRORS.append(f"[{rel_name}] Still references the retired Firebase host.")

# 8. Manifest icon paths check
manifest_path = os.path.join(FRONTEND_DIR, "manifest.json")
if not os.path.exists(manifest_path):
    ERRORS.append("[manifest.json] Missing manifest.json in frontend directory.")
else:
    try:
        with open(manifest_path, "r", encoding="utf-8") as mf:
            manifest_data = json.load(mf)
        for icon in manifest_data.get("icons", []):
            src = icon.get("src", "")
            if not src or src.startswith(("http://", "https://", "//")):
                continue
            icon_file = os.path.join(FRONTEND_DIR, src.lstrip("/"))
            if not os.path.exists(icon_file):
                ERRORS.append(f"[manifest.json] Missing icon file: {src}")
    except json.JSONDecodeError as exc:
        ERRORS.append(f"[manifest.json] Invalid JSON: {exc}")

print(f"✅ Audited {len(HTML_FILES)} pages.")

if WARNINGS:
    print(f"\n⚠️  {len(WARNINGS)} Warnings Found:")
    for w in WARNINGS:
        print(f"  - {w}")

if ERRORS:
    print(f"\n❌ {len(ERRORS)} Errors Found:")
    for e in ERRORS:
        print(f"  - {e}")
    sys.exit(1)
else:
    print("\n🎉 All UI/UX structure, navigation links, and brand assets validated successfully!")

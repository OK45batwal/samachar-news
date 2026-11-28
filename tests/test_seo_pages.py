import pytest
from httpx import ASGITransport, AsyncClient

from backend.app import app


@pytest.mark.asyncio
async def test_article_page_has_crawlable_metadata():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        listing = await client.get("/api/news/?limit=1")
        article = listing.json()["articles"][0]
        res = await client.get(f"/article/{article['id']}")

    assert res.status_code == 200
    body = res.text
    assert article["title"][:40] in body
    assert body.count("<title>") == 1
    assert body.count('rel="canonical"') == 1
    assert f"/article/{article['id']}" in body
    assert 'rel="canonical"' in body
    assert "application/ld+json" in body
    assert "<!-- ARTICLE_SEO -->" not in body


@pytest.mark.asyncio
async def test_missing_article_page_is_noindex():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/article/999999999")

    assert res.status_code == 404
    assert 'name="robots" content="noindex"' in res.text

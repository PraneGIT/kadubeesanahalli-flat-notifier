from __future__ import annotations

import contextlib
import os
import re
import time
import uuid
from collections.abc import Generator
from typing import Any

import httpx
import pytest
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    sync_playwright,
)
from playwright.sync_api import (
    TimeoutError as PlaywrightTimeoutError,
)

DEFAULT_BASE_URL = "http://127.0.0.1:8000"


def get_base_url() -> str:
    return os.environ.get("BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def require_server_enabled() -> bool:
    return os.environ.get("E2E_REQUIRE_SERVER", "0").strip() in {"1", "true", "TRUE", "yes"}


def unique_token(prefix: str = "e2e") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def unique_phone() -> str:
    """Generate a synthetic 10-digit Indian mobile number (98xxxxxxxx) unique per call."""
    digits = str(int(uuid.uuid4().int % 100_000_000)).zfill(8)
    return f"98{digits}"


def unique_url(source: str = "reddit") -> str:
    tok = unique_token("post")
    if source == "facebook":
        return f"https://www.facebook.com/groups/bangaloreflats/posts/{tok}"
    if source == "twitter":
        return f"https://x.com/blr_flat_hunter/status/{tok}"
    return f"https://www.reddit.com/r/bangalore/comments/{tok}/kadubeesanahalli_2bhk/"


@pytest.fixture(scope="session")
def base_url() -> str:
    return get_base_url()


@pytest.fixture(scope="session")
def server_available(base_url: str) -> str:
    """Probe /api/health once per session.

    Gracefully skips the suite when the server is not running unless
    E2E_REQUIRE_SERVER=1 is set, in which case it fails loudly.
    """
    health_url = f"{base_url}/api/health"
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(health_url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict) and data.get("status") == "ok":
                    return base_url
            msg = f"Health endpoint {health_url} returned {resp.status_code}: {resp.text[:200]}"
    except httpx.HTTPError as exc:
        msg = f"E2E target server unreachable at {health_url}: {exc}"

    if require_server_enabled():
        pytest.fail(msg)
    pytest.skip(msg)


@pytest.fixture(scope="function")
def api_client(server_available: str) -> Generator[httpx.Client, None, None]:
    with httpx.Client(base_url=server_available, timeout=15.0) as client:
        yield client


@pytest.fixture(scope="session")
def playwright_instance(server_available: str) -> Generator[Playwright, None, None]:
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance: Playwright) -> Generator[Browser, None, None]:
    headless = os.environ.get("E2E_HEADLESS", "1").strip() not in {"0", "false", "FALSE"}
    browser_obj = playwright_instance.chromium.launch(headless=headless)
    yield browser_obj
    browser_obj.close()


@pytest.fixture(scope="function")
def context(browser: Browser) -> Generator[BrowserContext, None, None]:
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    yield ctx
    ctx.close()


@pytest.fixture(scope="function")
def page(context: BrowserContext, server_available: str) -> Generator[Page, None, None]:
    pg = context.new_page()
    page_errors: list[str] = []
    pg.on("pageerror", lambda err: page_errors.append(str(err)))
    yield pg
    assert not page_errors, f"Uncaught browser pageerror(s): {page_errors}"


def ensure_ui_ready(page: Page, base_url: str) -> None:
    """Navigate to base_url and verify the React SPA is mounted and rendered."""
    resp = page.goto(base_url, wait_until="domcontentloaded", timeout=15000)
    if resp is None or resp.status >= 500:
        msg = f"Frontend at {base_url} returned status {resp.status if resp else 'None'}"
        if require_server_enabled():
            pytest.fail(msg)
        pytest.skip(msg)

    # Wait briefly for SPA hydration
    with contextlib.suppress(PlaywrightTimeoutError):
        page.wait_for_load_state("networkidle", timeout=5000)

    body_text = (page.locator("body").inner_text() or "").strip()
    if not body_text or re.search(r"Cannot GET /|404 Not Found", body_text, re.IGNORECASE):
        msg = f"Frontend UI not mounted at {base_url}; body={body_text[:200]!r}"
        if require_server_enabled():
            pytest.fail(msg)
        pytest.skip(msg)


def ingest_manual_post(
    api_client: httpx.Client,
    *,
    source: str = "reddit",
    raw_text: str,
    source_url: str | None = None,
    author: str | None = None,
) -> dict[str, Any]:
    """Helper to ingest a post via POST /api/ingest/manual and assert 200/201."""
    payload: dict[str, Any] = {
        "source": source,
        "rawText": raw_text,
        "sourceUrl": source_url or unique_url(source),
        "author": author or unique_token("author"),
    }
    resp = api_client.post("/api/ingest/manual", json=payload)
    assert resp.status_code in (200, 201), f"Unexpected status {resp.status_code}: {resp.text}"
    data = resp.json()
    assert "listing" in data and isinstance(data["listing"], dict)
    return data


@pytest.fixture(scope="function")
def cleanup_alerts(api_client: httpx.Client) -> Generator[list[int], None, None]:
    """Track created alert rule IDs and delete them after the test."""
    created_ids: list[int] = []
    yield created_ids
    for alert_id in created_ids:
        try:
            api_client.delete(f"/api/alerts/{alert_id}")
        except httpx.HTTPError:
            pass


@pytest.fixture(scope="function")
def cleanup_shortlists(api_client: httpx.Client) -> Generator[list[int], None, None]:
    """Track shortlisted listing IDs and remove them after the test."""
    listing_ids: list[int] = []
    yield listing_ids
    for lid in listing_ids:
        try:
            api_client.delete(f"/api/shortlist/{lid}")
        except httpx.HTTPError:
            pass


def wait_for_listing_visible(page: Page, text_pattern: str | re.Pattern[str], timeout_ms: int = 8000) -> None:
    """Wait for a listing matching text_pattern to appear on the page."""
    loc = page.get_by_text(text_pattern).first
    loc.wait_for(state="visible", timeout=timeout_ms)


def poll_until(predicate, timeout_s: float = 5.0, interval_s: float = 0.25):
    deadline = time.monotonic() + timeout_s
    last_exc = None
    while time.monotonic() < deadline:
        try:
            res = predicate()
            if res:
                return res
        except (AssertionError, httpx.HTTPError, ValueError) as exc:
            last_exc = exc
        time.sleep(interval_s)
    if last_exc:
        raise last_exc
    return None

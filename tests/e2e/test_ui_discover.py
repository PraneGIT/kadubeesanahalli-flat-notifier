from __future__ import annotations

import re

import pytest
from conftest import ensure_ui_ready, ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.ui]


# ============================================================================
# Feature #10: Vanilla CSS Editorial UI & Discover Feed
# ============================================================================


@pytest.mark.tier1
def test_f10_discover_page_renders_header_nav_and_listings(page, base_url, api_client):
    api_client.post("/api/sync", json={})
    ensure_ui_ready(page, base_url)

    header = page.get_by_role("banner")
    assert header.is_visible()
    assert page.get_by_role("button", name=re.compile(r"Discover", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Discover", re.IGNORECASE))
    ).first.is_visible()

    # At least one listing card/article or heading with Kadubeesanahalli / 2BHK is visible
    assert page.get_by_text(re.compile(r"Kadubeesanahalli|Bellandur|2BHK", re.IGNORECASE)).first.is_visible()


@pytest.mark.tier1
def test_f10_kadubeesanahalli_2bhk_no_broker_quick_preset(page, base_url, api_client):
    tok = unique_token("preset")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK flat in Kadubeesanahalli ({tok}), direct owner, no brokerage, rent 34000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    preset_btn = page.get_by_role("button", name=re.compile(r"Kadubeesanahalli.*2BHK.*No Broker", re.IGNORECASE)).first
    preset_btn.click()

    page.get_by_text(re.compile(r"Kadubeesanahalli", re.IGNORECASE)).first.wait_for(state="visible", timeout=5000)


@pytest.mark.tier1
def test_f10_search_input_filters_discover_feed(page, base_url, api_client):
    tok = unique_token("uisearch")
    ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK in Kadubeesanahalli near {tok}, direct owner, no broker, rent 33000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=6000)


@pytest.mark.tier1
def test_f10_opening_listing_drawer_shows_broker_score_breakdown(page, base_url, api_client):
    tok = unique_token("drawer")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), zero brokerage, rent 35000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    card_text = page.get_by_text(re.compile(tok)).first
    card_text.wait_for(state="visible", timeout=6000)
    card_text.click()

    # Drawer/dialog should open showing full post & broker verdict/score breakdown
    dialog = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    dialog.wait_for(state="visible", timeout=5000)
    assert re.search(r"broker|owner|score|verdict", dialog.inner_text(), re.IGNORECASE)


@pytest.mark.tier1
def test_f10_flag_broker_button_in_drawer_updates_verdict(page, base_url, api_client):
    tok = unique_token("uiflag")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 34000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    flag_btn = page.get_by_role("button", name=re.compile(r"Flag.*Broker|Report.*Broker", re.IGNORECASE)).first
    flag_btn.wait_for(state="visible", timeout=5000)
    flag_btn.click()

    page.get_by_text(re.compile(r"Likely Broker|Flagged", re.IGNORECASE)).first.wait_for(state="visible", timeout=5000)


@pytest.mark.tier2
def test_f10_empty_search_shows_graceful_empty_state(page, base_url):
    ensure_ui_ready(page, base_url)
    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(f"zzzz_nonexistent_{unique_token('empty')}")
    page.get_by_text(re.compile(r"no listings|no matches|nothing found|0 listings", re.IGNORECASE)).first.wait_for(
        state="visible", timeout=6000
    )


@pytest.mark.tier2
def test_f10_xss_payload_in_listing_rendered_safely_as_text(page, base_url, api_client):
    tok = unique_token("xss")
    xss_text = f'<img src=x onerror="window.__xss_triggered=true"> 2BHK Kadubeesanahalli {tok} rent 32000 {unique_phone()}'
    ingest_manual_post(api_client, source="twitter", raw_text=xss_text)
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=6000)
    assert page.evaluate("() => Boolean(window.__xss_triggered)") is False


@pytest.mark.tier2
def test_f10_mobile_viewport_375px_no_horizontal_overflow(page, base_url):
    page.set_viewport_size({"width": 375, "height": 812})
    ensure_ui_ready(page, base_url)
    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
    assert overflow is False, "Horizontal overflow detected at 375px mobile viewport"


@pytest.mark.tier2
def test_f10_desktop_viewport_1440px_no_horizontal_overflow(page, base_url):
    page.set_viewport_size({"width": 1440, "height": 900})
    ensure_ui_ready(page, base_url)
    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
    assert overflow is False, "Horizontal overflow detected at 1440px desktop viewport"


@pytest.mark.tier2
def test_f10_light_mode_editorial_background_not_dark_theme(page, base_url):
    ensure_ui_ready(page, base_url)
    bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    # Expect light-mode background (RGB channels high, e.g. > 180)
    match = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", bg or "")
    if match:
        r, g, b = int(match.group(1)), int(match.group(2)), int(match.group(3))
        assert (r + g + b) / 3 >= 180, f"Expected warm light-mode background, got {bg}"

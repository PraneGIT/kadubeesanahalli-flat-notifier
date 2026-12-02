from __future__ import annotations

import re

import pytest
from conftest import ensure_ui_ready, ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.ui]


# ============================================================================
# Feature #12: Notifier & Sync Controls UI
# ============================================================================


@pytest.mark.tier1
def test_f12_alerts_nav_opens_alert_rules_view(page, base_url):
    ensure_ui_ready(page, base_url)
    alerts_nav = page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first
    alerts_nav.click()

    page.get_by_text(re.compile(r"Kadubeesanahalli", re.IGNORECASE)).first.wait_for(state="visible", timeout=5000)


@pytest.mark.tier1
def test_f12_create_and_toggle_alert_rule_in_ui(page, base_url, api_client, cleanup_alerts):
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()

    rule_name = unique_token("UIRule")
    name_input = page.get_by_label(re.compile(r"Rule Name|Name", re.IGNORECASE)).or_(
        page.get_by_placeholder(re.compile(r"Rule|Name|Kadubeesanahalli", re.IGNORECASE))
    ).first
    name_input.fill(rule_name)

    create_btn = page.get_by_role("button", name=re.compile(r"Create Alert|Add Rule|Save Rule|Create", re.IGNORECASE)).first
    create_btn.click()

    page.get_by_text(re.compile(rule_name)).first.wait_for(state="visible", timeout=5000)

    # Track created rule for cleanup and toggle it in the UI
    rules = api_client.get("/api/alerts").json()
    created_rule = next((r for r in rules if r.get("name") == rule_name), None)
    assert created_rule is not None, f"Created alert rule {rule_name!r} not found in /api/alerts"
    cleanup_alerts.append(created_rule["id"])
    initial_active = created_rule["active"]

    row = page.locator("li, tr, article, section, div").filter(has_text=rule_name).last
    toggle_ctrl = (
        row.get_by_role("switch")
        .or_(row.get_by_role("checkbox"))
        .or_(row.get_by_role("button", name=re.compile(r"Pause|Disable|Active|Enable|Toggle", re.IGNORECASE)))
        .first
    )
    toggle_ctrl.click()
    page.wait_for_timeout(500)

    updated_rules = api_client.get("/api/alerts").json()
    updated_rule = next((r for r in updated_rules if r.get("id") == created_rule["id"]), None)
    assert updated_rule is not None and updated_rule["active"] is (not initial_active)


@pytest.mark.tier1
def test_f12_notification_bell_opens_drawer_and_marks_all_read(page, base_url, api_client):
    tok = unique_token("bell")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, rent 34000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    bell_btn = page.get_by_role("button", name=re.compile(r"Notification|Bell|Alerts Feed", re.IGNORECASE)).first
    bell_btn.click()

    drawer = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    drawer.wait_for(state="visible", timeout=5000)

    mark_all = page.get_by_role("button", name=re.compile(r"Mark all.*read|Read all", re.IGNORECASE)).first
    if mark_all.is_visible():
        mark_all.click()
        page.wait_for_timeout(400)


@pytest.mark.tier1
def test_f12_sync_sources_button_triggers_sync(page, base_url):
    ensure_ui_ready(page, base_url)
    sync_btn = page.get_by_role("button", name=re.compile(r"Sync", re.IGNORECASE)).first
    sync_btn.wait_for(state="visible", timeout=5000)
    sync_btn.click()
    # Wait for sync completion indicator or button to re-enable
    page.wait_for_timeout(800)
    assert sync_btn.is_enabled()


@pytest.mark.tier1
def test_f12_delivery_log_visible_in_alerts_view(page, base_url, api_client):
    ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({unique_token('dlog')}), no broker, rent 33000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()

    page.get_by_text(re.compile(r"Delivery Log|in-app|webhook|digest", re.IGNORECASE)).first.wait_for(
        state="visible", timeout=5000
    )


@pytest.mark.tier2
def test_f12_browser_notification_test_button_present_and_clickable(page, base_url):
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()

    notif_btn = page.get_by_role("button", name=re.compile(r"Test.*Notification|Enable.*Notification|Browser", re.IGNORECASE)).first
    notif_btn.wait_for(state="visible", timeout=5000)
    notif_btn.click()


@pytest.mark.tier2
def test_f12_notification_drawer_empty_after_read_all_still_renders_cleanly(page, base_url, api_client):
    api_client.post("/api/notifications/read-all")
    ensure_ui_ready(page, base_url)

    bell_btn = page.get_by_role("button", name=re.compile(r"Notification|Bell", re.IGNORECASE)).first
    bell_btn.click()
    drawer = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    drawer.wait_for(state="visible", timeout=5000)


@pytest.mark.tier2
def test_f12_source_adapter_status_badges_visible(page, base_url):
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()
    assert re.search(r"reddit|twitter|facebook|replay|live", page.locator("body").inner_text(), re.IGNORECASE)


@pytest.mark.tier2
def test_f12_alerts_view_mobile_responsive_no_overflow(page, base_url):
    page.set_viewport_size({"width": 375, "height": 812})
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()
    page.wait_for_timeout(400)
    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
    assert overflow is False


@pytest.mark.tier2
def test_f12_delete_alert_rule_removes_from_ui(page, base_url, api_client):
    name = unique_token("UIDelRule")
    api_client.post(
        "/api/alerts",
        json={"name": name, "locality": "Bellandur", "bhk": "2BHK", "maxRent": 40000, "minScore": 70, "active": True},
    )
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()

    page.get_by_text(re.compile(name)).first.wait_for(state="visible", timeout=5000)
    # Find delete button near the rule or in the rule row
    row = page.locator("li, tr, article, section, div").filter(has_text=name).last
    del_btn = row.get_by_role("button", name=re.compile(r"Delete|Remove", re.IGNORECASE)).first
    del_btn.click()
    page.get_by_text(re.compile(name)).first.wait_for(state="hidden", timeout=5000)

from __future__ import annotations

import re

import pytest
from conftest import (
    ensure_ui_ready,
    ingest_manual_post,
    unique_phone,
    unique_token,
    unique_url,
)

pytestmark = [pytest.mark.tier4, pytest.mark.ui]


def test_t4_journey_kadubeesanahalli_2bhk_no_broker_discovery_to_shortlist(
    page, base_url, api_client, cleanup_shortlists
):
    tok = unique_token("j1")
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=(
            f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, "
            f"semi-furnished, rent 34000, deposit 100000, call {unique_phone()}"
        ),
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)

    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Kadubeesanahalli.*2BHK.*No Broker", re.IGNORECASE)).first.click()

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    dialog = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    dialog.wait_for(state="visible", timeout=5000)
    assert re.search(r"direct owner|no.?broker|score", dialog.inner_text(), re.IGNORECASE)

    dialog.get_by_role("button", name=re.compile(r"Shortlist|Interested", re.IGNORECASE)).first.click()
    close_btn = dialog.get_by_role("button", name=re.compile(r"Close|×|X", re.IGNORECASE)).first
    if close_btn.is_visible():
        close_btn.click()

    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)


def test_t4_journey_manual_import_cross_post_dedup_in_browser(page, base_url):
    ensure_ui_ready(page, base_url)
    phone = unique_phone()
    tok = unique_token("j2dedup")

    # Import first post from Reddit with kadubesanhalli typo
    page.get_by_role("button", name=re.compile(r"Import|Add Post|Manual", re.IGNORECASE)).first.click()
    dialog = page.get_by_role("dialog").first
    dialog.get_by_label(re.compile(r"Source|Platform", re.IGNORECASE)).first.select_option("reddit")
    dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first.fill(f"Direct owner 2bhk in kadubesanhalli ({tok}), no brokerage, rent 33000, call {phone}")
    dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=7000)

    # Import duplicate cross-post from Facebook
    page.get_by_role("button", name=re.compile(r"Import|Add Post|Manual", re.IGNORECASE)).first.click()
    dialog = page.get_by_role("dialog").first
    dialog.get_by_label(re.compile(r"Source|Platform", re.IGNORECASE)).first.select_option("facebook")
    dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first.fill(f"2BHK Kadubeesanahalli, direct owner, rent 33000, call {phone}")
    dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()
    page.wait_for_timeout(700)
    if dialog.is_visible():
        close_btn = dialog.get_by_role("button", name=re.compile(r"Close|Cancel|×|X", re.IGNORECASE)).first
        if close_btn.is_visible():
            close_btn.click()

    # Open canonical listing drawer and verify cross-posted source is preserved
    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()
    drawer = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    drawer.wait_for(state="visible", timeout=5000)
    assert re.search(r"facebook|also posted", drawer.inner_text(), re.IGNORECASE)


def test_t4_journey_create_alert_trigger_via_webhook_open_bell(page, base_url, api_client, cleanup_alerts):
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()

    rule_name = unique_token("J3Alert")
    page.get_by_label(re.compile(r"Rule Name|Name", re.IGNORECASE)).or_(
        page.get_by_placeholder(re.compile(r"Rule|Name|Kadubeesanahalli", re.IGNORECASE))
    ).first.fill(rule_name)
    page.get_by_role("button", name=re.compile(r"Create Alert|Add Rule|Save Rule|Create", re.IGNORECASE)).first.click()
    page.get_by_text(re.compile(rule_name)).first.wait_for(state="visible", timeout=5000)

    for r in api_client.get("/api/alerts").json():
        if r.get("name") == rule_name:
            cleanup_alerts.append(r["id"])

    # Trigger matching listing via webhook
    tok = unique_token("j3wh")
    api_client.post(
        "/api/ingest/webhook",
        json={
            "source": "twitter",
            "rawText": f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, rent 34000, {unique_phone()}",
            "sourceUrl": unique_url("twitter"),
            "author": unique_token("owner_j3"),
        },
    )

    page.get_by_role("button", name=re.compile(r"Notification|Bell", re.IGNORECASE)).first.click()
    drawer = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    drawer.wait_for(state="visible", timeout=5000)

    mark_all = page.get_by_role("button", name=re.compile(r"Mark all.*read|Read all", re.IGNORECASE)).first
    if mark_all.is_visible():
        mark_all.click()


def test_t4_journey_co_hunter_collaboration_me_and_friend(page, base_url, api_client, cleanup_shortlists):
    tok = unique_token("j4coop")
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 34000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)

    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"\bMe\b", re.IGNORECASE)).first.click()

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    drawer = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    drawer.get_by_role("button", name=re.compile(r"Shortlist|Interested", re.IGNORECASE)).first.click()
    note_input = drawer.get_by_placeholder(re.compile(r"note|comment|message", re.IGNORECASE)).or_(
        drawer.get_by_role("textbox").last
    ).first
    note_input.fill("Me: Calling owner tonight")
    drawer.get_by_role("button", name=re.compile(r"Add Note|Post Note|Send|Save", re.IGNORECASE)).first.click()
    drawer.get_by_text(re.compile(r"Calling owner tonight")).first.wait_for(state="visible", timeout=5000)

    close_btn = drawer.get_by_role("button", name=re.compile(r"Close|×|X", re.IGNORECASE)).first
    if close_btn.is_visible():
        close_btn.click()

    # Switch to Friend
    page.get_by_role("button", name=re.compile(r"Friend", re.IGNORECASE)).first.click()
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()

    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)
    row = page.locator("article, li, section, div").filter(has_text=tok).last
    row.get_by_role("combobox").first.select_option("Visited")
    page.wait_for_timeout(500)

    assert api_client.get(f"/api/listings/{lid}").json()["shortlistStatus"] == "Visited"


def test_t4_journey_spot_and_flag_broker_hides_from_no_broker_feed(page, base_url, api_client):
    tok = unique_token("j5flag")
    created = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 34000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    drawer = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    drawer.get_by_role("button", name=re.compile(r"Flag.*Broker|Report.*Broker", re.IGNORECASE)).first.click()
    page.wait_for_timeout(600)

    assert api_client.get(f"/api/listings/{lid}").json()["brokerVerdict"] == "likely_broker"


def test_t4_journey_mobile_flat_hunter_full_workflow(page, base_url, api_client):
    page.set_viewport_size({"width": 375, "height": 812})
    ensure_ui_ready(page, base_url)

    page.get_by_role("button", name=re.compile(r"Sync", re.IGNORECASE)).first.click()
    page.wait_for_timeout(600)
    assert page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2") is False

    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()
    page.wait_for_timeout(400)
    assert page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2") is False

    page.get_by_role("button", name=re.compile(r"Alerts", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Alerts", re.IGNORECASE))
    ).first.click()
    page.wait_for_timeout(400)
    assert page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2") is False

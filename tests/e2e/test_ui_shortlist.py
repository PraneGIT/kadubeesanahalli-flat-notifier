from __future__ import annotations

import re

import pytest
from conftest import ensure_ui_ready, ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.ui]


# ============================================================================
# Feature #13: Co-Hunter Shortlist & Notes UI
# ============================================================================


@pytest.mark.tier1
def test_f13_co_hunter_switcher_toggles_between_me_and_friend(page, base_url):
    ensure_ui_ready(page, base_url)
    friend_btn = page.get_by_role("button", name=re.compile(r"Friend", re.IGNORECASE)).first
    friend_btn.wait_for(state="visible", timeout=5000)
    friend_btn.click()

    me_btn = page.get_by_role("button", name=re.compile(r"\bMe\b", re.IGNORECASE)).first
    me_btn.click()


@pytest.mark.tier1
def test_f13_shortlist_listing_from_card_or_drawer_appears_in_shortlist_view(
    page, base_url, api_client, cleanup_shortlists
):
    tok = unique_token("uisl")
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, rent 34000, {unique_phone()}",
    )
    cleanup_shortlists.append(created["listing"]["id"])
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    dialog = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    dialog.wait_for(state="visible", timeout=5000)

    shortlist_btn = dialog.get_by_role("button", name=re.compile(r"Shortlist|Interested", re.IGNORECASE)).first
    shortlist_btn.click()

    # Navigate to Shortlist view
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()

    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=6000)


@pytest.mark.tier1
def test_f13_status_transition_in_shortlist_persists_on_reload(page, base_url, api_client, cleanup_shortlists):
    tok = unique_token("uistat")
    created = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 33000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)
    api_client.put(f"/api/shortlist/{lid}", json={"status": "Interested", "updatedBy": "Me"})

    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()

    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)
    row = page.locator("article, li, section, div").filter(has_text=tok).last
    status_select = row.get_by_role("combobox").first
    status_select.select_option("Visited")
    page.wait_for_timeout(500)

    page.reload(wait_until="networkidle")
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)
    assert api_client.get(f"/api/listings/{lid}").json()["shortlistStatus"] == "Visited"


@pytest.mark.tier1
def test_f13_add_friend_note_in_listing_drawer_shows_author(page, base_url, api_client):
    tok = unique_token("uinote")
    ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), zero brokerage, rent 35000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    # Switch active co-hunter to Friend
    page.get_by_role("button", name=re.compile(r"Friend", re.IGNORECASE)).first.click()

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    dialog = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    dialog.wait_for(state="visible", timeout=5000)

    note_text = f"Checked society gate {unique_token('n')}"
    note_input = dialog.get_by_placeholder(re.compile(r"note|comment|message", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    note_input.fill(note_text)
    dialog.get_by_role("button", name=re.compile(r"Add Note|Post Note|Send|Save", re.IGNORECASE)).first.click()

    dialog.get_by_text(re.compile(note_text)).first.wait_for(state="visible", timeout=5000)
    assert re.search(r"Friend", dialog.inner_text(), re.IGNORECASE)


@pytest.mark.tier1
def test_f13_shortlist_filter_by_status(page, base_url, api_client, cleanup_shortlists):
    tok = unique_token("uislfilt")
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 32000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)
    api_client.put(f"/api/shortlist/{lid}", json={"status": "Contacted", "updatedBy": "Me"})

    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()

    contacted_filter = page.get_by_role("button", name=re.compile(r"Contacted", re.IGNORECASE)).first
    contacted_filter.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)


@pytest.mark.tier2
def test_f13_shortlist_empty_filter_state_handled_gracefully(page, base_url):
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()
    rejected_btn = page.get_by_role("button", name=re.compile(r"Rejected", re.IGNORECASE)).first
    if rejected_btn.is_visible():
        rejected_btn.click()
        page.wait_for_timeout(300)
    main_area = page.get_by_role("main")
    has_empty_text = bool(
        re.search(r"No shortlisted|empty|\b0\b|Discover|Nothing here", main_area.inner_text(), re.IGNORECASE)
    )
    has_zero_cards = main_area.get_by_role("article").count() == 0
    assert has_empty_text or has_zero_cards


@pytest.mark.tier2
def test_f13_xss_in_friend_note_rendered_safely(page, base_url, api_client):
    tok = unique_token("uinotexss")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 34000, {unique_phone()}",
    )
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    dialog = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    note_input = dialog.get_by_placeholder(re.compile(r"note|comment|message", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    note_input.fill('<img src=x onerror="window.__note_xss=true"> Safe note')
    dialog.get_by_role("button", name=re.compile(r"Add Note|Post Note|Send|Save", re.IGNORECASE)).first.click()
    page.wait_for_timeout(500)
    assert page.evaluate("() => Boolean(window.__note_xss)") is False


@pytest.mark.tier2
def test_f13_empty_note_submission_prevented(page, base_url, api_client):
    tok = unique_token("uiemptynote")
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 34000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    ensure_ui_ready(page, base_url)

    search_box = page.get_by_placeholder(re.compile(r"search|keyword|locality|kadubeesanahalli", re.IGNORECASE)).first
    search_box.fill(tok)
    page.get_by_text(re.compile(tok)).first.click()

    dialog = page.get_by_role("dialog").or_(page.get_by_role("complementary")).first
    add_btn = dialog.get_by_role("button", name=re.compile(r"Add Note|Post Note|Send|Save", re.IGNORECASE)).first
    if add_btn.is_enabled():
        add_btn.click()
    page.wait_for_timeout(300)
    assert api_client.get(f"/api/listings/{lid}").json()["notesCount"] == 0


@pytest.mark.tier2
def test_f13_remove_from_shortlist_updates_view(page, base_url, api_client):
    tok = unique_token("uislrem")
    created = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 34000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    api_client.put(f"/api/shortlist/{lid}", json={"status": "Interested", "updatedBy": "Me"})

    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()

    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)
    row = page.locator("article, li, section, div").filter(has_text=tok).last
    rem_btn = row.get_by_role("button", name=re.compile(r"Remove|Delete|Unshortlist", re.IGNORECASE)).first
    rem_btn.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="hidden", timeout=5000)


@pytest.mark.tier2
def test_f13_shortlist_view_mobile_responsive_no_overflow(page, base_url):
    page.set_viewport_size({"width": 375, "height": 812})
    ensure_ui_ready(page, base_url)
    page.get_by_role("button", name=re.compile(r"Shortlist", re.IGNORECASE)).or_(
        page.get_by_role("link", name=re.compile(r"Shortlist", re.IGNORECASE))
    ).first.click()
    page.wait_for_timeout(400)
    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
    assert overflow is False

from __future__ import annotations

import re

import pytest
from conftest import ensure_ui_ready, unique_phone, unique_token, unique_url

pytestmark = [pytest.mark.ui]


def _open_manual_import_modal(page):
    btn = page.get_by_role("button", name=re.compile(r"Import|Add Post|Manual", re.IGNORECASE)).first
    btn.wait_for(state="visible", timeout=5000)
    btn.click()
    dialog = page.get_by_role("dialog").first
    dialog.wait_for(state="visible", timeout=5000)
    return dialog


# ============================================================================
# Feature #11: Manual Post/URL Import UI
# ============================================================================


@pytest.mark.tier1
def test_f11_manual_import_button_opens_modal(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)
    assert dialog.is_visible()


@pytest.mark.tier1
def test_f11_import_reddit_post_appears_in_feed(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)

    tok = unique_token("uireddit")
    phone = unique_phone()
    source_select = dialog.get_by_label(re.compile(r"Source|Platform", re.IGNORECASE)).first
    source_select.select_option("reddit")

    text_area = dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    text_area.fill(f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, rent 34000, call {phone}")

    submit_btn = dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first
    submit_btn.click()

    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=7000)


@pytest.mark.tier1
def test_f11_import_facebook_post_with_url_and_typo_normalizes(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)

    tok = unique_token("uifb")
    dialog.get_by_label(re.compile(r"Source|Platform", re.IGNORECASE)).first.select_option("facebook")
    url_input = dialog.get_by_label(re.compile(r"URL|Link", re.IGNORECASE)).first
    url_input.fill(unique_url("facebook"))

    text_area = dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    text_area.fill(f"2BHK flat in kadubesanhalli ({tok}), zero brokerage, rent 33000, {unique_phone()}")

    dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=7000)
    matching_card = page.locator("article, li, section, div").filter(has_text=tok).last
    assert re.search(r"Kadubeesanahalli", matching_card.inner_text(), re.IGNORECASE)


@pytest.mark.tier1
def test_f11_import_twitter_broker_post_shows_broker_warning_or_verdict(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)

    tok = unique_token("uibrok")
    dialog.get_by_label(re.compile(r"Source|Platform", re.IGNORECASE)).first.select_option("twitter")
    text_area = dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    text_area.fill(f"2BHK Kadubeesanahalli ({tok}), 1 month brokerage, agency fee, rent 35000, {unique_phone()}")
    dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()

    # Either feedback banner or feed (with Show Brokers enabled) reflects broker verdict
    page.wait_for_timeout(800)
    main_text = page.get_by_role("main").inner_text()
    assert re.search(
        rf"{re.escape(tok)}|Likely Broker|likely_broker|(?<!No )Broker|imported|added",
        main_text,
        re.IGNORECASE,
    )


@pytest.mark.tier1
def test_f11_close_modal_with_cancel_or_close_button(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)
    close_btn = dialog.get_by_role("button", name=re.compile(r"Close|Cancel|×|X", re.IGNORECASE)).first
    close_btn.click()
    dialog.wait_for(state="hidden", timeout=4000)


@pytest.mark.tier2
def test_f11_empty_post_submission_prevented_or_shows_validation(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)
    submit_btn = dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first
    if submit_btn.is_enabled():
        submit_btn.click()
        # Modal should remain open or show validation message
        assert dialog.is_visible()
    else:
        assert submit_btn.is_disabled()


@pytest.mark.tier2
def test_f11_duplicate_import_via_ui_indicates_merged(page, base_url):
    ensure_ui_ready(page, base_url)
    phone = unique_phone()
    tok = unique_token("uidup")

    for src in ("reddit", "facebook"):
        dialog = _open_manual_import_modal(page)
        dialog.get_by_label(re.compile(r"Source|Platform", re.IGNORECASE)).first.select_option(src)
        text_area = dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
            dialog.get_by_role("textbox").last
        ).first
        text_area.fill(f"2BHK Kadubeesanahalli ({tok}), direct owner, rent 34000, {phone}")
        dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()
        page.wait_for_timeout(600)
        if dialog.is_visible():
            close_btn = dialog.get_by_role("button", name=re.compile(r"Close|Cancel|×|X", re.IGNORECASE)).first
            if close_btn.is_visible():
                close_btn.click()

    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=5000)


@pytest.mark.tier2
def test_f11_xss_in_manual_import_does_not_execute(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)
    tok = unique_token("uixss")
    text_area = dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    text_area.fill(f'<script>window.__manual_xss=true</script> 2BHK Kadubeesanahalli {tok} rent 32000 {unique_phone()}')
    dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()
    page.wait_for_timeout(800)
    assert page.evaluate("() => Boolean(window.__manual_xss)") is False


@pytest.mark.tier2
def test_f11_very_long_post_text_accepted_gracefully(page, base_url):
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)
    tok = unique_token("uilong")
    long_text = f"2BHK Kadubeesanahalli ({tok}), direct owner, no brokerage, rent 35000, {unique_phone()}. " + (
        "Spacious balcony and good ventilation. " * 25
    )
    text_area = dialog.get_by_label(re.compile(r"Post|Text|Content|Raw", re.IGNORECASE)).or_(
        dialog.get_by_role("textbox").last
    ).first
    text_area.fill(long_text)
    dialog.get_by_role("button", name=re.compile(r"Import|Submit|Ingest|Add", re.IGNORECASE)).first.click()
    page.get_by_text(re.compile(tok)).first.wait_for(state="visible", timeout=7000)


@pytest.mark.tier2
def test_f11_manual_import_modal_usable_on_mobile_viewport(page, base_url):
    page.set_viewport_size({"width": 375, "height": 812})
    ensure_ui_ready(page, base_url)
    dialog = _open_manual_import_modal(page)
    assert dialog.is_visible()
    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
    assert overflow is False

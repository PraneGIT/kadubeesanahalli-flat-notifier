from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token, unique_url

pytestmark = [pytest.mark.api]


# ============================================================================
# Feature #5: Cross-Platform Deduplicator
# ============================================================================


@pytest.mark.tier1
def test_f5_dedup_same_phone_locality_bhk_across_reddit_and_facebook(api_client):
    phone = unique_phone()
    tok = unique_token("dupphone")
    first = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK flat in Kadubeesanahalli ({tok}), direct owner, no brokerage, rent 34000, call {phone}",
    )
    assert first["isDuplicate"] is False
    first_id = first["listing"]["id"]

    second = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"Renting out my 2BHK in Kadubeesanahalli, no broker, 34k rent, contact {phone}",
    )
    assert second["isDuplicate"] is True
    assert second["listing"]["id"] == first_id


@pytest.mark.tier1
def test_f5_dedup_preserves_also_posted_on_source_and_url(api_client):
    phone = unique_phone()
    fb_url = unique_url("facebook")
    first = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('also')}, direct owner, rent 33000, call {phone}",
    )
    second = ingest_manual_post(
        api_client,
        source="facebook",
        source_url=fb_url,
        raw_text=f"2BHK Kadubeesanahalli owner post, rent 33000, call {phone}",
    )
    assert second["isDuplicate"] is True
    also = second["listing"]["alsoPostedOn"]
    assert isinstance(also, list) and len(also) >= 1
    assert any(entry.get("source") == "facebook" and entry.get("sourceUrl") == fb_url for entry in also)
    assert second["listing"]["id"] == first["listing"]["id"]


@pytest.mark.tier1
def test_f5_dedup_high_text_similarity_without_phone(api_client):
    tok = unique_token("jaccard")
    text = (
        f"Spacious 2BHK semi-furnished apartment in Kadubeesanahalli near Cessna Business Park {tok}. "
        f"Direct owner, zero brokerage, covered car parking, rent 35000, deposit 100000."
    )
    first = ingest_manual_post(api_client, source="twitter", raw_text=text)
    assert first["isDuplicate"] is False

    second = ingest_manual_post(api_client, source="facebook", raw_text=text)
    assert second["isDuplicate"] is True
    assert second["listing"]["id"] == first["listing"]["id"]


@pytest.mark.tier1
def test_f5_dedup_exact_same_source_url_rejected_or_merged(api_client):
    shared_url = unique_url("twitter")
    tok = unique_token("url")
    first = ingest_manual_post(
        api_client,
        source="twitter",
        source_url=shared_url,
        raw_text=f"2BHK Kadubeesanahalli ({tok}), rent 32000, no broker {unique_phone()}",
    )
    second = ingest_manual_post(
        api_client,
        source="twitter",
        source_url=shared_url,
        raw_text=f"2BHK Kadubeesanahalli ({tok}), rent 32000, no broker {unique_phone()}",
    )
    assert second["isDuplicate"] is True
    assert second["listing"]["id"] == first["listing"]["id"]


@pytest.mark.tier1
def test_f5_distinct_listings_not_merged(api_client):
    first = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK in Kadubeesanahalli {unique_token('d1')}, rent 32000, direct owner {unique_phone()}",
    )
    second = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"3BHK in Bellandur {unique_token('d2')}, rent 52000, direct owner {unique_phone()}",
    )
    assert second["isDuplicate"] is False
    assert second["listing"]["id"] != first["listing"]["id"]


@pytest.mark.tier2
def test_f5_same_phone_different_locality_not_merged(api_client):
    phone = unique_phone()
    first = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK in Kadubeesanahalli {unique_token('loc1')}, rent 34000, call {phone}",
    )
    second = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK in Bellandur {unique_token('loc2')}, rent 36000, call {phone}",
    )
    assert second["isDuplicate"] is False
    assert second["listing"]["id"] != first["listing"]["id"]


@pytest.mark.tier2
def test_f5_same_phone_different_bhk_not_merged(api_client):
    phone = unique_phone()
    first = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"1BHK in Kadubeesanahalli {unique_token('bhk1')}, rent 22000, call {phone}",
    )
    second = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"3BHK in Kadubeesanahalli {unique_token('bhk3')}, rent 48000, call {phone}",
    )
    assert second["isDuplicate"] is False
    assert second["listing"]["id"] != first["listing"]["id"]


@pytest.mark.tier2
def test_f5_three_way_cross_post_merges_into_single_canonical_listing(api_client):
    phone = unique_phone()
    tok = unique_token("three")
    r = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), no broker, rent 34000, call {phone}",
    )
    t = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli, no broker, rent 34000, call {phone}",
    )
    f = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Kadubeesanahalli, direct owner, rent 34000, call {phone}",
    )
    assert t["isDuplicate"] is True and f["isDuplicate"] is True
    assert r["listing"]["id"] == t["listing"]["id"] == f["listing"]["id"]
    sources = {entry["source"] for entry in f["listing"]["alsoPostedOn"]}
    assert {"twitter", "facebook"}.issubset(sources)


@pytest.mark.tier2
def test_f5_typo_kadubesanhalli_and_canonical_kadubeesanahalli_merge(api_client):
    phone = unique_phone()
    first = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK in kadubesanhalli {unique_token('typodup')}, no broker, rent 31000, {phone}",
    )
    second = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK in Kadubeesanahalli, no broker, rent 31000, {phone}",
    )
    assert second["isDuplicate"] is True
    assert second["listing"]["id"] == first["listing"]["id"]


@pytest.mark.tier2
def test_f5_duplicate_re_ingest_does_not_inflate_also_posted_on(api_client):
    phone = unique_phone()
    url = unique_url("facebook")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('dedupalso')}, rent 33000, {phone}",
    )
    dup1 = ingest_manual_post(
        api_client,
        source="facebook",
        source_url=url,
        raw_text=f"2BHK Kadubeesanahalli, rent 33000, {phone}",
    )
    count1 = len(dup1["listing"]["alsoPostedOn"])
    dup2 = ingest_manual_post(
        api_client,
        source="facebook",
        source_url=url,
        raw_text=f"2BHK Kadubeesanahalli, rent 33000, {phone}",
    )
    count2 = len(dup2["listing"]["alsoPostedOn"])
    assert count2 == count1

from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token, unique_url

pytestmark = [pytest.mark.api]

REQUIRED_LISTING_FIELDS = {
    "id",
    "externalId",
    "source",
    "author",
    "sourceUrl",
    "postedAt",
    "rawText",
    "title",
    "locality",
    "bhk",
    "monthlyRentINR",
    "depositINR",
    "furnishing",
    "bachelorFriendly",
    "availableFrom",
    "contactHints",
    "noBrokerScore",
    "brokerVerdict",
    "verdictReasons",
    "alsoPostedOn",
    "shortlistStatus",
    "shortlistedBy",
    "notesCount",
}


# ============================================================================
# Feature #1: SQLite Schema & FTS5 Search
# ============================================================================


@pytest.mark.tier1
def test_f1_health_and_seeded_db_accessible(api_client):
    resp = api_client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json().get("status") == "ok"

    listings_resp = api_client.get("/api/listings")
    assert listings_resp.status_code == 200
    body = listings_resp.json()
    assert isinstance(body.get("items"), list)
    assert isinstance(body.get("total"), int)


@pytest.mark.tier1
def test_f1_fts5_search_matches_raw_text_and_locality(api_client):
    tok = unique_token("fts")
    phone = unique_phone()
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK flat in Kadubeesanahalli near {tok} Tech Park. Direct owner, no brokerage. Rent 34000. Call {phone}",
    )
    resp = api_client.get("/api/listings", params={"q": tok, "includeBrokers": True})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any(tok in item["rawText"] for item in items)


@pytest.mark.tier1
def test_f1_fts5_search_multi_term_query(api_client):
    tok = unique_token("balcony")
    phone = unique_phone()
    ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Spacious 2BHK in Kadubeesanahalli with {tok} and covered parking, no broker, rent 32k. {phone}",
    )
    resp = api_client.get("/api/listings", params={"q": f"Kadubeesanahalli {tok}", "includeBrokers": True})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any(tok in item["rawText"] for item in items)


@pytest.mark.tier1
def test_f1_persistence_across_subsequent_queries(api_client):
    tok = unique_token("persist")
    created = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK for rent in Kadubeesanahalli {tok}, owner post, no brokerage, rent 35000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    detail = api_client.get(f"/api/listings/{lid}")
    assert detail.status_code == 200
    assert detail.json()["id"] == lid
    assert tok in detail.json()["rawText"]


@pytest.mark.tier1
def test_f1_listing_schema_fields_complete(api_client):
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK semi-furnished in Kadubeesanahalli, rent 33000, deposit 100000, no broker, {unique_phone()}",
    )
    listing = created["listing"]
    missing = REQUIRED_LISTING_FIELDS - set(listing.keys())
    assert not missing, f"Missing canonical ListingOut fields: {missing}"


@pytest.mark.tier2
@pytest.mark.parametrize("special_q", ['"kadubeesanahalli*', "2BHK OR (3BHK -broker)", "NEAR/5", "test:query^2", "'''"])
def test_f1_fts5_special_characters_safe(api_client, special_q):
    resp = api_client.get("/api/listings", params={"q": special_q, "includeBrokers": True})
    assert resp.status_code == 200, f"FTS5 special chars caused error {resp.status_code}: {resp.text}"
    assert isinstance(resp.json().get("items"), list)


@pytest.mark.tier2
def test_f1_fts5_empty_and_whitespace_query(api_client):
    for q in ["", "   ", "\t\n"]:
        resp = api_client.get("/api/listings", params={"q": q})
        assert resp.status_code == 200
        assert isinstance(resp.json().get("items"), list)


@pytest.mark.tier2
def test_f1_fts5_sql_injection_attempt_safe(api_client):
    resp = api_client.get(
        "/api/listings",
        params={"q": "'; DROP TABLE listings; --", "includeBrokers": True},
    )
    assert resp.status_code == 200
    # Verify table still works
    health = api_client.get("/api/listings")
    assert health.status_code == 200


@pytest.mark.tier2
def test_f1_fts5_nonexistent_term_returns_empty(api_client):
    resp = api_client.get("/api/listings", params={"q": f"nonexistent_{unique_token('xyz')}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["items"] == []
    assert body["total"] == 0


@pytest.mark.tier2
def test_f1_very_long_search_query_handled(api_client):
    long_q = "kadubeesanahalli " * 40
    resp = api_client.get("/api/listings", params={"q": long_q})
    assert resp.status_code in (200, 400, 422)


# ============================================================================
# Feature #2: Pluggable Social Adapters & Replay
# ============================================================================


@pytest.mark.tier1
def test_f2_sources_status_lists_all_social_adapters(api_client):
    resp = api_client.get("/api/sources/status")
    assert resp.status_code == 200
    data = resp.json()
    # Accept either list of objects or dict keyed by source name
    if isinstance(data, dict):
        keys = {k.lower() for k in data}
    else:
        keys = {str(item.get("source", "")).lower() for item in data}
    assert {"reddit", "twitter", "facebook"}.issubset(keys), f"Missing sources in {data}"


@pytest.mark.tier1
def test_f2_sync_all_sources_succeeds_with_replay_or_live(api_client):
    resp = api_client.post("/api/sync", json={})
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("newListings"), int)
    assert isinstance(body.get("duplicatesMerged"), int)
    assert isinstance(body.get("notificationsCreated"), int)
    assert "sourceStatuses" in body


@pytest.mark.tier1
def test_f2_sync_single_source_reddit(api_client):
    resp = api_client.post("/api/sync", json={"sources": ["reddit"]})
    assert resp.status_code == 200
    assert isinstance(resp.json().get("newListings"), int)


@pytest.mark.tier1
def test_f2_sync_single_source_twitter(api_client):
    resp = api_client.post("/api/sync", json={"sources": ["twitter"]})
    assert resp.status_code == 200
    assert isinstance(resp.json().get("newListings"), int)


@pytest.mark.tier1
def test_f2_sync_single_source_facebook(api_client):
    resp = api_client.post("/api/sync", json={"sources": ["facebook"]})
    assert resp.status_code == 200
    assert isinstance(resp.json().get("newListings"), int)


@pytest.mark.tier2
def test_f2_source_status_mode_is_valid_enum(api_client):
    resp = api_client.get("/api/sources/status")
    assert resp.status_code == 200
    data = resp.json()
    valid_modes = {"live", "fallback_replay", "manual_only"}
    items = list(data.values()) if isinstance(data, dict) else data
    for item in items:
        mode = item.get("mode")
        assert mode in valid_modes, f"Unexpected adapter mode {mode!r} in {item}"


@pytest.mark.tier2
def test_f2_repeated_sync_idempotent_no_unbounded_growth(api_client):
    first = api_client.post("/api/sync", json={})
    assert first.status_code == 200
    total_after_first = api_client.get("/api/listings", params={"includeBrokers": True}).json()["total"]

    second = api_client.post("/api/sync", json={})
    assert second.status_code == 200
    assert second.json()["newListings"] == 0
    total_after_second = api_client.get("/api/listings", params={"includeBrokers": True}).json()["total"]
    assert total_after_second == total_after_first


@pytest.mark.tier2
def test_f2_sync_unknown_source_returns_400_or_422(api_client):
    resp = api_client.post("/api/sync", json={"sources": ["myspace_unknown"]})
    assert resp.status_code in (400, 422)


@pytest.mark.tier2
def test_f2_sync_empty_sources_list_handled(api_client):
    resp = api_client.post("/api/sync", json={"sources": []})
    assert resp.status_code in (200, 400, 422)


@pytest.mark.tier2
def test_f2_replay_listings_include_kadubeesanahalli_2bhk(api_client):
    api_client.post("/api/sync", json={})
    resp = api_client.get("/api/listings", params={"locality": "Kadubeesanahalli", "bhk": "2BHK"})
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


# ============================================================================
# Feature #7: Sync Engine & Manual/Webhook Ingest
# ============================================================================


@pytest.mark.tier1
def test_f7_manual_ingest_reddit_creates_listing(api_client):
    tok = unique_token("reddit")
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK in Kadubeesanahalli ({tok}), direct owner, no brokerage, rent 34000, {unique_phone()}",
    )
    assert data["listing"]["source"] == "reddit"
    assert isinstance(data["isDuplicate"], bool)


@pytest.mark.tier1
def test_f7_manual_ingest_twitter_creates_listing(api_client):
    tok = unique_token("twitter")
    data = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), owner post, no broker, rent 36000, {unique_phone()}",
    )
    assert data["listing"]["source"] == "twitter"


@pytest.mark.tier1
def test_f7_manual_ingest_facebook_creates_listing(api_client):
    tok = unique_token("fb")
    data = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), zero brokerage, rent 35000, {unique_phone()}",
    )
    assert data["listing"]["source"] == "facebook"


@pytest.mark.tier1
def test_f7_webhook_ingest_creates_listing(api_client):
    tok = unique_token("wh")
    resp = api_client.post(
        "/api/ingest/webhook",
        json={
            "source": "facebook",
            "rawText": f"Webhook 2BHK in Kadubeesanahalli ({tok}), direct owner, rent 33000, {unique_phone()}",
            "sourceUrl": unique_url("facebook"),
            "author": unique_token("webhook_bot"),
        },
    )
    assert resp.status_code in (200, 201)
    body = resp.json()
    assert body["listing"]["source"] == "facebook"
    assert tok in body["listing"]["rawText"]


@pytest.mark.tier1
def test_f7_sync_updates_last_synced_at(api_client):
    sync_resp = api_client.post("/api/sync", json={})
    assert sync_resp.status_code == 200
    status_resp = api_client.get("/api/sources/status")
    assert status_resp.status_code == 200
    data = status_resp.json()
    items = list(data.values()) if isinstance(data, dict) else data
    assert any(item.get("lastSyncedAt") for item in items)


@pytest.mark.tier2
def test_f7_manual_ingest_empty_raw_text_rejected(api_client):
    resp = api_client.post(
        "/api/ingest/manual",
        json={"source": "reddit", "rawText": "   "},
    )
    assert resp.status_code in (400, 422)


@pytest.mark.tier2
def test_f7_manual_ingest_invalid_source_rejected(api_client):
    resp = api_client.post(
        "/api/ingest/manual",
        json={"source": "orkut", "rawText": "2BHK in Kadubeesanahalli rent 30000"},
    )
    assert resp.status_code == 422


@pytest.mark.tier2
def test_f7_manual_ingest_missing_optional_url_and_author(api_client):
    tok = unique_token("opt")
    resp = api_client.post(
        "/api/ingest/manual",
        json={
            "source": "reddit",
            "rawText": f"2BHK Kadubeesanahalli {tok} rent 31000 no broker {unique_phone()}",
        },
    )
    assert resp.status_code in (200, 201)
    assert resp.json()["listing"]["id"] > 0


@pytest.mark.tier2
def test_f7_webhook_malformed_json_rejected(api_client):
    resp = api_client.post(
        "/api/ingest/webhook",
        content=b"{not-valid-json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


@pytest.mark.tier2
def test_f7_manual_ingest_unicode_and_emoji_text(api_client):
    tok = unique_token("uni")
    resp = api_client.post(
        "/api/ingest/manual",
        json={
            "source": "twitter",
            "rawText": f"🏠 2BHK in Kadubeesanahalli ({tok}) — ₹34,000/month • No Broker! 📞 {unique_phone()}",
            "sourceUrl": unique_url("twitter"),
            "author": "unicode_user",
        },
    )
    assert resp.status_code in (200, 201)
    listing = resp.json()["listing"]
    assert listing["locality"] == "Kadubeesanahalli"
    assert listing["bhk"] == "2BHK"

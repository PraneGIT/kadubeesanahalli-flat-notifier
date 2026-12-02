from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token, unique_url

pytestmark = [pytest.mark.tier3, pytest.mark.api]


def test_t3_full_pipeline_ingest_parse_score_alert_notify_shortlist_notes(
    api_client, cleanup_alerts, cleanup_shortlists
):
    rule = api_client.post(
        "/api/alerts",
        json={
            "name": unique_token("T3Pipe"),
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "maxRent": 40000,
            "minScore": 70,
            "active": True,
        },
    ).json()
    cleanup_alerts.append(rule["id"])

    tok = unique_token("fullpipe")
    phone = unique_phone()
    ingested = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=(
            f"Direct owner 2bhk in kadubesanhalli ({tok}), no brokerage, "
            f"semi-furnished, bachelors allowed, rent 34000, deposit 100000, call {phone}"
        ),
    )
    listing = ingested["listing"]
    lid = listing["id"]
    cleanup_shortlists.append(lid)

    # Parse + Score assertions
    assert listing["locality"] == "Kadubeesanahalli"
    assert listing["bhk"] == "2BHK"
    assert listing["monthlyRentINR"] == 34000
    assert listing["depositINR"] == 100000
    assert listing["noBrokerScore"] >= 75
    assert listing["brokerVerdict"] == "direct_owner"
    assert ingested["notificationsCreated"] >= 1

    # FTS5 Search finds it
    search = api_client.get("/api/listings", params={"q": tok, "noBrokerOnly": True}).json()
    assert any(item["id"] == lid for item in search["items"])

    # Notification + Delivery Log
    notifs = api_client.get("/api/notifications").json()["items"]
    assert any(n.get("listingId") == lid for n in notifs)
    logs = api_client.get("/api/notifications/delivery-log").json()
    assert len(logs) >= 1

    # Shortlist + Co-Hunter Notes
    api_client.put(f"/api/shortlist/{lid}", json={"status": "Interested", "updatedBy": "Me"})
    api_client.post(f"/api/listings/{lid}/notes", json={"author": "Me", "content": "Spoke to owner"})
    api_client.put(f"/api/shortlist/{lid}", json={"status": "Visited", "updatedBy": "Friend"})
    api_client.post(f"/api/listings/{lid}/notes", json={"author": "Friend", "content": "Great sunlight"})

    detail = api_client.get(f"/api/listings/{lid}").json()
    assert detail["shortlistStatus"] == "Visited"
    assert detail["notesCount"] == 2


def test_t3_cross_platform_dedup_does_not_duplicate_notifications(api_client, cleanup_alerts):
    rule = api_client.post(
        "/api/alerts",
        json={
            "name": unique_token("T3NoDupNotif"),
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "maxRent": 40000,
            "minScore": 70,
            "active": True,
        },
    ).json()
    cleanup_alerts.append(rule["id"])

    phone = unique_phone()
    tok = unique_token("t3dup")
    first = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, rent 33000, call {phone}",
    )
    assert first["isDuplicate"] is False
    assert first["notificationsCreated"] >= 1

    second = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli, no brokerage, rent 33000, call {phone}",
    )
    assert second["isDuplicate"] is True
    assert second["listing"]["id"] == first["listing"]["id"]
    assert second["notificationsCreated"] == 0


def test_t3_flag_broker_updates_search_filter_and_shortlist_consistency(api_client, cleanup_shortlists):
    tok = unique_token("t3flag")
    created = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), zero brokerage, rent 35000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)

    # Initially visible in noBrokerOnly
    before = api_client.get("/api/listings", params={"q": tok, "noBrokerOnly": True}).json()
    assert before["total"] == 1

    api_client.put(f"/api/shortlist/{lid}", json={"status": "Interested", "updatedBy": "Me"})
    flagged = api_client.post(
        f"/api/listings/{lid}/flag-broker",
        json={"reason": "Asked for 1 month brokerage on WhatsApp", "flaggedBy": "Me"},
    ).json()
    assert flagged["brokerVerdict"] == "likely_broker"

    # Now excluded from noBrokerOnly
    after = api_client.get("/api/listings", params={"q": tok, "noBrokerOnly": True}).json()
    assert after["total"] == 0


def test_t3_webhook_ingest_to_alert_delivery_log_and_read_all(api_client, cleanup_alerts):
    rule = api_client.post(
        "/api/alerts",
        json={
            "name": unique_token("T3Webhook"),
            "locality": "Bellandur",
            "bhk": "2BHK",
            "maxRent": 42000,
            "minScore": 70,
            "active": True,
        },
    ).json()
    cleanup_alerts.append(rule["id"])

    api_client.post("/api/notifications/read-all")
    tok = unique_token("t3wh")
    resp = api_client.post(
        "/api/ingest/webhook",
        json={
            "source": "facebook",
            "rawText": f"Direct owner 2BHK in Bellandur ({tok}), no brokerage, rent 36000, {unique_phone()}",
            "sourceUrl": unique_url("facebook"),
            "author": unique_token("bellandur_owner"),
        },
    )
    assert resp.status_code in (200, 201)
    assert resp.json()["notificationsCreated"] >= 1

    unread = api_client.get("/api/notifications").json()["unreadCount"]
    assert unread >= 1

    api_client.post("/api/notifications/read-all")
    assert api_client.get("/api/notifications").json()["unreadCount"] == 0


def test_t3_sync_replay_feeds_fts5_search_and_preseeded_alert(api_client):
    sync_res = api_client.post("/api/sync", json={})
    assert sync_res.status_code == 200

    rules = api_client.get("/api/alerts").json()
    assert len(rules) >= 1

    listings = api_client.get("/api/listings", params={"q": "Kadubeesanahalli"}).json()
    assert listings["total"] >= 1


def test_t3_multi_post_phone_frequency_penalty_across_sources(api_client):
    phone = unique_phone()
    sources = ["reddit", "twitter", "facebook", "reddit"]
    localities = ["Kadubeesanahalli", "Bellandur", "Panathur", "Marathahalli"]
    scores = []
    for src, loc in zip(sources, localities, strict=True):
        tok = unique_token("t3freq")
        res = ingest_manual_post(
            api_client,
            source=src,
            raw_text=f"2BHK in {loc} ({tok}), rent 34000, call {phone}",
        )
        scores.append(res["listing"]["noBrokerScore"])

    assert scores[-1] < scores[0]


def test_t3_co_hunter_rename_and_detail_consistency(api_client, cleanup_shortlists):
    original = api_client.get("/api/co-hunters").json()
    try:
        api_client.put("/api/co-hunters", json={"meName": "Vikram", "friendName": "Siddharth"})
        created = ingest_manual_post(
            api_client,
            source="reddit",
            raw_text=f"Direct owner 2BHK Kadubeesanahalli ({unique_token('t3co')}), rent 34000, {unique_phone()}",
        )
        lid = created["listing"]["id"]
        cleanup_shortlists.append(lid)
        api_client.put(f"/api/shortlist/{lid}", json={"status": "Interested", "updatedBy": "Me"})
        api_client.post(f"/api/listings/{lid}/notes", json={"author": "Me", "content": "Shortlisted for weekend"})

        detail = api_client.get(f"/api/listings/{lid}").json()
        assert detail["shortlistStatus"] == "Interested"
        assert detail["notesCount"] == 1
    finally:
        api_client.put("/api/co-hunters", json=original)

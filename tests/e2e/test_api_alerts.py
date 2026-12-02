from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.api]


# ============================================================================
# Feature #8: Alert Rules & Multi-Channel Notifier API
# ============================================================================


@pytest.mark.tier1
def test_f8_preseeded_kadubeesanahalli_alert_rule_exists(api_client):
    resp = api_client.get("/api/alerts")
    assert resp.status_code == 200
    rules = resp.json()
    assert isinstance(rules, list) and len(rules) >= 1
    assert any("kadubeesanahalli" in str(r).lower() for r in rules)


@pytest.mark.tier1
def test_f8_create_patch_and_delete_alert_rule(api_client, cleanup_alerts):
    name = unique_token("Rule")
    create_resp = api_client.post(
        "/api/alerts",
        json={
            "name": name,
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "maxRent": 38000,
            "minScore": 70,
            "active": True,
        },
    )
    assert create_resp.status_code in (200, 201)
    rule = create_resp.json()
    rule_id = rule["id"]
    cleanup_alerts.append(rule_id)
    assert rule["active"] is True

    patch_resp = api_client.patch(f"/api/alerts/{rule_id}", json={"active": False})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["active"] is False

    del_resp = api_client.delete(f"/api/alerts/{rule_id}")
    assert del_resp.status_code == 200
    assert del_resp.json().get("deleted") is True
    cleanup_alerts.remove(rule_id)


@pytest.mark.tier1
def test_f8_matching_listing_creates_notification_and_delivery_log(api_client, cleanup_alerts):
    name = unique_token("MatchRule")
    rule = api_client.post(
        "/api/alerts",
        json={
            "name": name,
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "maxRent": 40000,
            "minScore": 70,
            "active": True,
        },
    ).json()
    cleanup_alerts.append(rule["id"])

    tok = unique_token("notif")
    ingest_res = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=(
            f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no brokerage, "
            f"rent 34000, deposit 100000, call {unique_phone()}"
        ),
    )
    assert ingest_res["notificationsCreated"] >= 1

    notif_resp = api_client.get("/api/notifications")
    assert notif_resp.status_code == 200
    notif_body = notif_resp.json()
    assert isinstance(notif_body.get("items"), list)
    assert isinstance(notif_body.get("unreadCount"), int)

    log_resp = api_client.get("/api/notifications/delivery-log")
    assert log_resp.status_code == 200
    logs = log_resp.json()
    assert isinstance(logs, list) and len(logs) >= 1


@pytest.mark.tier1
def test_f8_mark_single_notification_read(api_client):
    tok = unique_token("read1")
    ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), no broker, rent 33000, {unique_phone()}",
    )
    notif_body = api_client.get("/api/notifications").json()
    items = notif_body["items"]
    assert len(items) >= 1
    target_id = items[0]["id"]

    patch_resp = api_client.patch(f"/api/notifications/{target_id}/read")
    assert patch_resp.status_code == 200
    assert patch_resp.json()["id"] == target_id


@pytest.mark.tier1
def test_f8_mark_all_notifications_read_resets_unread_count(api_client):
    tok = unique_token("readall")
    ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), zero brokerage, rent 35000, {unique_phone()}",
    )
    res = api_client.post("/api/notifications/read-all")
    assert res.status_code == 200
    assert isinstance(res.json().get("updated"), int)

    after = api_client.get("/api/notifications").json()
    assert after["unreadCount"] == 0


@pytest.mark.tier2
def test_f8_paused_rule_does_not_trigger_notifications(api_client, cleanup_alerts):
    rule = api_client.post(
        "/api/alerts",
        json={
            "name": unique_token("Paused"),
            "locality": "Panathur",
            "bhk": "3BHK",
            "maxRent": 60000,
            "minScore": 50,
            "active": False,
        },
    ).json()
    cleanup_alerts.append(rule["id"])

    tok = unique_token("pausedmatch")
    ingest_res = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 3BHK in Panathur ({tok}), no brokerage, rent 45000, {unique_phone()}",
    )
    # Paused rule should not generate a notification for this rule
    notifs = api_client.get("/api/notifications").json()["items"]
    assert not any(n.get("ruleId") == rule["id"] and n.get("listingId") == ingest_res["listing"]["id"] for n in notifs)


@pytest.mark.tier2
def test_f8_broker_listing_does_not_trigger_no_broker_rule(api_client, cleanup_alerts):
    rule = api_client.post(
        "/api/alerts",
        json={
            "name": unique_token("StrictNoBroker"),
            "locality": "Marathahalli",
            "bhk": "2BHK",
            "maxRent": 40000,
            "minScore": 75,
            "active": True,
        },
    ).json()
    cleanup_alerts.append(rule["id"])

    ingest_res = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Marathahalli {unique_token('brk')}, 1 month brokerage, agency fee, rent 32000, {unique_phone()}",
    )
    notifs = api_client.get("/api/notifications").json()["items"]
    assert not any(n.get("ruleId") == rule["id"] and n.get("listingId") == ingest_res["listing"]["id"] for n in notifs)


@pytest.mark.tier2
def test_f8_patch_nonexistent_alert_returns_404(api_client):
    resp = api_client.patch("/api/alerts/999999999", json={"active": False})
    assert resp.status_code == 404


@pytest.mark.tier2
def test_f8_delete_nonexistent_alert_returns_404(api_client):
    resp = api_client.delete("/api/alerts/999999999")
    assert resp.status_code == 404


@pytest.mark.tier2
def test_f8_create_alert_invalid_min_score_rejected(api_client):
    resp = api_client.post(
        "/api/alerts",
        json={
            "name": "Invalid Score Rule",
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "maxRent": 35000,
            "minScore": 250,
            "active": True,
        },
    )
    assert resp.status_code in (400, 422)

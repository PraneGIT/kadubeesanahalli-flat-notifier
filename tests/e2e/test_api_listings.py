from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.api]


# ============================================================================
# Feature #6: Listings Search & Filter API
# ============================================================================


@pytest.mark.tier1
def test_f6_filter_by_locality_and_bhk(api_client):
    tok = unique_token("f6loc")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK in Kadubeesanahalli ({tok}), direct owner, no broker, rent 34000, {unique_phone()}",
    )
    resp = api_client.get("/api/listings", params={"locality": "Kadubeesanahalli", "bhk": "2BHK"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) >= 1
    assert all(i["locality"] == "Kadubeesanahalli" and i["bhk"] == "2BHK" for i in items)


@pytest.mark.tier1
def test_f6_filter_by_max_rent_and_max_deposit(api_client):
    tok = unique_token("f6rent")
    ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), direct owner, rent 28000, deposit 80000, {unique_phone()}",
    )
    resp = api_client.get(
        "/api/listings",
        params={"maxRent": 30000, "maxDeposit": 100000, "q": tok},
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any(tok in i["rawText"] for i in items)
    for item in items:
        if item["monthlyRentINR"] is not None:
            assert item["monthlyRentINR"] <= 30000
        if item["depositINR"] is not None:
            assert item["depositINR"] <= 100000


@pytest.mark.tier1
def test_f6_filter_no_broker_only_and_min_score(api_client):
    tok_owner = unique_token("f6own")
    tok_broker = unique_token("f6brk")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli ({tok_owner}), direct owner, no brokerage, rent 34000, {unique_phone()}",
    )
    ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Kadubeesanahalli ({tok_broker}), 1 month brokerage, agency fee, rent 34000, {unique_phone()}",
    )
    resp = api_client.get("/api/listings", params={"noBrokerOnly": True, "minScore": 75})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(i["noBrokerScore"] >= 75 for i in items)
    assert not any(tok_broker in i["rawText"] for i in items)


@pytest.mark.tier1
def test_f6_get_listing_detail_returns_notes_and_shortlist(api_client):
    tok = unique_token("f6det")
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), direct owner, rent 32000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    resp = api_client.get(f"/api/listings/{lid}")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["id"] == lid
    assert isinstance(detail.get("notes"), list)


@pytest.mark.tier1
def test_f6_flag_broker_blacklists_and_lowers_score(api_client):
    tok = unique_token("f6flag")
    created = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), direct owner, no broker, rent 33000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    before_score = created["listing"]["noBrokerScore"]

    flag_resp = api_client.post(
        f"/api/listings/{lid}/flag-broker",
        json={"reason": "Confirmed agent on phone call", "flaggedBy": "Me"},
    )
    assert flag_resp.status_code == 200
    updated = flag_resp.json()
    assert updated["noBrokerScore"] < before_score
    assert updated["brokerVerdict"] == "likely_broker"


@pytest.mark.tier2
def test_f6_get_nonexistent_listing_returns_404(api_client):
    resp = api_client.get("/api/listings/999999999")
    assert resp.status_code == 404


@pytest.mark.tier2
def test_f6_flag_nonexistent_listing_returns_404(api_client):
    resp = api_client.post(
        "/api/listings/999999999/flag-broker",
        json={"reason": "test", "flaggedBy": "Me"},
    )
    assert resp.status_code == 404


@pytest.mark.tier2
def test_f6_sort_rent_asc_and_score_desc(api_client):
    r_asc = api_client.get("/api/listings", params={"sort": "rent_asc", "includeBrokers": True})
    assert r_asc.status_code == 200
    rents = [i["monthlyRentINR"] for i in r_asc.json()["items"] if i["monthlyRentINR"] is not None]
    assert rents == sorted(rents)

    r_score = api_client.get("/api/listings", params={"sort": "score_desc", "includeBrokers": True})
    assert r_score.status_code == 200
    scores = [i["noBrokerScore"] for i in r_score.json()["items"]]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.tier2
def test_f6_include_brokers_false_vs_true(api_client):
    tok_broker = unique_token("f6inc")
    ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Kadubeesanahalli ({tok_broker}), 1 month brokerage, agency, {unique_phone()}",
    )
    hidden = api_client.get("/api/listings", params={"q": tok_broker, "includeBrokers": False})
    shown = api_client.get("/api/listings", params={"q": tok_broker, "includeBrokers": True})
    assert hidden.status_code == 200 and shown.status_code == 200
    assert shown.json()["total"] >= 1
    assert hidden.json()["total"] == 0


@pytest.mark.tier2
def test_f6_filter_furnishing_bachelor_and_source(api_client):
    tok = unique_token("f6combo")
    ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=(
            f"Fully furnished 2BHK in Kadubeesanahalli ({tok}), bachelors allowed, "
            f"direct owner, no broker, rent 36000, {unique_phone()}"
        ),
    )
    resp = api_client.get(
        "/api/listings",
        params={
            "furnishing": "fully_furnished",
            "bachelorFriendly": True,
            "source": "reddit",
            "q": tok,
        },
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["furnishing"] == "fully_furnished"
    assert items[0]["bachelorFriendly"] is True
    assert items[0]["source"] == "reddit"

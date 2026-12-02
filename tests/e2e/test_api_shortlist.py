from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.api]


# ============================================================================
# Feature #9: Co-Hunter Shortlist & Notes API
# ============================================================================


@pytest.mark.tier1
def test_f9_put_and_get_shortlist_entry(api_client, cleanup_shortlists):
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('sl1')}, direct owner, rent 34000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)

    put_resp = api_client.put(
        f"/api/shortlist/{lid}",
        json={"status": "Interested", "updatedBy": "Me"},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["status"] == "Interested"

    list_resp = api_client.get("/api/shortlist")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert any(item["id"] == lid and item["shortlistStatus"] == "Interested" for item in items)


@pytest.mark.tier1
def test_f9_shortlist_status_transitions_pipeline(api_client, cleanup_shortlists):
    created = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('slpipe')}, no broker, rent 33000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)

    for status, actor in [("Interested", "Me"), ("Contacted", "Friend"), ("Visited", "Me"), ("Rejected", "Friend")]:
        resp = api_client.put(f"/api/shortlist/{lid}", json={"status": status, "updatedBy": actor})
        assert resp.status_code == 200
        assert resp.json()["status"] == status


@pytest.mark.tier1
def test_f9_filter_shortlist_by_status_and_added_by(api_client, cleanup_shortlists):
    created = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('slfilt')}, direct owner, rent 35000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    cleanup_shortlists.append(lid)

    api_client.put(f"/api/shortlist/{lid}", json={"status": "Visited", "updatedBy": "Friend"})

    resp = api_client.get("/api/shortlist", params={"status": "Visited", "addedBy": "Friend"})
    assert resp.status_code == 200
    items = resp.json()
    assert any(i["id"] == lid for i in items)


@pytest.mark.tier1
def test_f9_add_notes_with_me_and_friend_attribution(api_client):
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('notes')}, direct owner, rent 32000, {unique_phone()}",
    )
    lid = created["listing"]["id"]

    n1 = api_client.post(f"/api/listings/{lid}/notes", json={"author": "Me", "content": "Close to Cessna Tech Park"})
    assert n1.status_code in (200, 201)
    assert n1.json()["author"] == "Me"

    n2 = api_client.post(f"/api/listings/{lid}/notes", json={"author": "Friend", "content": "Visited at 6pm, good light"})
    assert n2.status_code in (200, 201)
    assert n2.json()["author"] == "Friend"

    detail = api_client.get(f"/api/listings/{lid}").json()
    assert detail["notesCount"] >= 2
    authors = {n["author"] for n in detail["notes"]}
    assert {"Me", "Friend"}.issubset(authors)


@pytest.mark.tier1
def test_f9_get_and_update_co_hunters_profile(api_client):
    get_resp = api_client.get("/api/co-hunters")
    assert get_resp.status_code == 200
    original = get_resp.json()
    assert "meName" in original and "friendName" in original

    put_resp = api_client.put("/api/co-hunters", json={"meName": "Aarav", "friendName": "Rohan"})
    assert put_resp.status_code == 200
    assert put_resp.json()["meName"] == "Aarav"
    assert put_resp.json()["friendName"] == "Rohan"

    # Restore original names
    api_client.put("/api/co-hunters", json=original)


@pytest.mark.tier2
def test_f9_delete_shortlist_entry_removes_from_shortlist(api_client):
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('sldel')}, direct owner, rent 31000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    api_client.put(f"/api/shortlist/{lid}", json={"status": "Interested", "updatedBy": "Me"})

    del_resp = api_client.delete(f"/api/shortlist/{lid}")
    assert del_resp.status_code == 200
    assert del_resp.json().get("deleted") is True

    items = api_client.get("/api/shortlist").json()
    assert not any(i["id"] == lid for i in items)


@pytest.mark.tier2
def test_f9_invalid_shortlist_status_rejected(api_client):
    created = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('slbad')}, rent 32000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    resp = api_client.put(f"/api/shortlist/{lid}", json={"status": "BoughtIt", "updatedBy": "Me"})
    assert resp.status_code == 422


@pytest.mark.tier2
def test_f9_shortlist_nonexistent_listing_returns_404(api_client):
    resp = api_client.put("/api/shortlist/999999999", json={"status": "Interested", "updatedBy": "Me"})
    assert resp.status_code == 404


@pytest.mark.tier2
def test_f9_empty_note_content_rejected(api_client):
    created = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('emptynote')}, rent 32000, {unique_phone()}",
    )
    lid = created["listing"]["id"]
    resp = api_client.post(f"/api/listings/{lid}/notes", json={"author": "Me", "content": "   "})
    assert resp.status_code in (400, 422)


@pytest.mark.tier2
def test_f9_note_on_nonexistent_listing_returns_404(api_client):
    resp = api_client.post("/api/listings/999999999/notes", json={"author": "Me", "content": "Hello"})
    assert resp.status_code == 404

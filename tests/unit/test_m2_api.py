"""Comprehensive M2 API, Sync Engine, Alert & Shortlist integration tests."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
from httpx import ASGITransport

from app.alerts import evaluate_alerts_for_listing, matches_rule
from app.db import init_db
from app.main import create_app


def _setup_app(tmp_path: Path, monkeypatch) -> tuple[object, Path]:
    monkeypatch.setenv("REDDIT_ADAPTER_MODE", "replay")
    monkeypatch.setenv("TWITTER_ADAPTER_MODE", "replay")
    monkeypatch.setenv("FACEBOOK_ADAPTER_MODE", "replay")
    db_path = tmp_path / "test_m2.db"
    conn = init_db(db_path)
    conn.close()
    app = create_app(db_path=db_path, enable_scheduler=False)
    return app, db_path


def test_lifespan_startup_initial_sync_and_shutdown(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("REDDIT_ADAPTER_MODE", "replay")
    monkeypatch.setenv("TWITTER_ADAPTER_MODE", "replay")
    monkeypatch.setenv("FACEBOOK_ADAPTER_MODE", "replay")
    db_path = tmp_path / "lifespan.db"
    app = create_app(db_path=db_path, enable_scheduler=True)

    async def _run() -> None:
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                health = await client.get("/api/health")
                assert health.status_code == 200
                assert health.json() == {"status": "ok"}

                listings = await client.get("/api/listings")
                assert listings.status_code == 200
                data = listings.json()
                assert data["total"] > 0

                statuses = await client.get("/api/sources/status")
                assert statuses.status_code == 200
                srcs = {s["source"]: s for s in statuses.json()}
                assert {"reddit", "twitter", "facebook"}.issubset(srcs.keys())
                assert all(s["lastSyncedAt"] is not None for s in srcs.values())

    asyncio.run(_run())


def test_sync_and_listings_filters_fts_and_sorting(tmp_path: Path, monkeypatch) -> None:
    app, _ = _setup_app(tmp_path, monkeypatch)

    async def _run() -> None:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            # 1. Sync only reddit first
            r1 = await client.post("/api/sync", json={"sources": ["reddit"]})
            assert r1.status_code == 200
            d1 = r1.json()
            assert d1["newListings"] > 0
            assert len(d1["sourceStatuses"]) == 1
            assert d1["sourceStatuses"][0]["source"] == "reddit"

            # 2. Sync all sources
            r2 = await client.post("/api/sync")
            assert r2.status_code == 200
            d2 = r2.json()
            assert len(d2["sourceStatuses"]) == 4

            # 3. Re-sync is idempotent (0 new listings)
            r3 = await client.post("/api/sync")
            assert r3.status_code == 200
            assert r3.json()["newListings"] == 0

            # 4. Filter by locality + bhk + noBrokerOnly
            res = await client.get(
                "/api/listings",
                params={
                    "locality": "Kadubeesanahalli",
                    "bhk": "2BHK",
                    "noBrokerOnly": "true",
                },
            )
            assert res.status_code == 200
            items = res.json()["items"]
            assert len(items) >= 1
            assert all(item["locality"] == "Kadubeesanahalli" for item in items)
            assert all(item["bhk"] == "2BHK" for item in items)
            assert all(item["noBrokerScore"] >= 75 for item in items)

            # 4b. Alias/typo locality normalization in query filter
            res_alias = await client.get("/api/listings", params={"locality": "kadubesanhalli"})
            assert res_alias.status_code == 200
            alias_data = res_alias.json()
            assert alias_data["total"] > 0
            assert all(item["locality"] == "Kadubeesanahalli" for item in alias_data["items"])

            # 5. Filter includeBrokers=false
            res_nobroker = await client.get("/api/listings", params={"includeBrokers": "false"})
            assert res_nobroker.status_code == 200
            assert all(
                item["brokerVerdict"] != "likely_broker"
                for item in res_nobroker.json()["items"]
            )

            # 6. FTS5 search
            res_fts = await client.get("/api/listings", params={"q": "Kadubeesanahalli"})
            assert res_fts.status_code == 200
            assert res_fts.json()["total"] >= 1

            # 7. Sort rent_asc
            res_rent = await client.get("/api/listings", params={"sort": "rent_asc"})
            assert res_rent.status_code == 200
            rents = [
                item["monthlyRentINR"]
                for item in res_rent.json()["items"]
                if item["monthlyRentINR"] is not None
            ]
            assert rents == sorted(rents)

            # 8. Sort score_desc
            res_score = await client.get("/api/listings", params={"sort": "score_desc"})
            assert res_score.status_code == 200
            scores = [item["noBrokerScore"] for item in res_score.json()["items"]]
            assert scores == sorted(scores, reverse=True)

            # 9. Detail endpoint + 404
            first_id = items[0]["id"]
            detail = await client.get(f"/api/listings/{first_id}")
            assert detail.status_code == 200
            assert detail.json()["id"] == first_id
            assert detail.json()["notes"] == []

            missing = await client.get("/api/listings/999999")
            assert missing.status_code == 404

    asyncio.run(_run())


def test_manual_webhook_ingest_dedup_and_flag_broker(tmp_path: Path, monkeypatch) -> None:
    app, _ = _setup_app(tmp_path, monkeypatch)

    async def _run() -> None:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            # Manual ingest of a clean direct-owner 2BHK in Kadubeesanahalli
            manual_payload = {
                "source": "facebook",
                "author": "Ananya Rao",
                "sourceUrl": "https://facebook.com/groups/blrflats/posts/1001",
                "rawText": (
                    "Direct owner post! 2BHK semi-furnished flat in kadubesanhalli "
                    "near Ecospace. Rent 34000, deposit 1.2L. Bachelors welcome. "
                    "Zero brokerage, no brokers please. Call 9876501234."
                ),
            }
            m1 = await client.post("/api/ingest/manual", json=manual_payload)
            assert m1.status_code == 200
            d1 = m1.json()
            assert d1["isDuplicate"] is False
            assert d1["listing"]["locality"] == "Kadubeesanahalli"
            assert d1["listing"]["bhk"] == "2BHK"
            assert d1["listing"]["noBrokerScore"] >= 75
            assert d1["notificationsCreated"] >= 1
            primary_id = d1["listing"]["id"]

            # Webhook push of cross-posted duplicate on Twitter with same phone
            webhook_payload = {
                "source": "twitter",
                "author": "@ananya_blr",
                "sourceUrl": "https://x.com/ananya_blr/status/999",
                "rawText": (
                    "2BHK flat in Kadubeesanahalli for rent 34k. Zero brokerage! "
                    "Contact 9876501234."
                ),
            }
            w1 = await client.post("/api/ingest/webhook", json=webhook_payload)
            assert w1.status_code == 200
            dw1 = w1.json()
            assert dw1["isDuplicate"] is True
            assert dw1["listing"]["id"] == primary_id
            assert dw1["notificationsCreated"] == 0
            assert any(
                a["source"] == "twitter" and a["sourceUrl"] == "https://x.com/ananya_blr/status/999"
                for a in dw1["listing"]["alsoPostedOn"]
            )

            # Another listing by same author (different flat) to verify cascading re-score
            m2 = await client.post(
                "/api/ingest/manual",
                json={
                    "source": "reddit",
                    "author": "Ananya Rao",
                    "rawText": "1BHK in Bellandur, rent 22000, direct owner no brokerage.",
                },
            )
            assert m2.status_code == 200
            second_id = m2.json()["listing"]["id"]
            assert second_id != primary_id

            # Flag primary listing as broker
            flag_res = await client.post(
                f"/api/listings/{primary_id}/flag-broker",
                json={"reason": "Asked for 1 month brokerage on call", "flaggedBy": "Me"},
            )
            assert flag_res.status_code == 200
            flagged = flag_res.json()
            assert flagged["noBrokerScore"] <= 25
            assert flagged["brokerVerdict"] == "likely_broker"

            # Second listing sharing the flagged author should also be re-scored
            second_detail = await client.get(f"/api/listings/{second_id}")
            assert second_detail.status_code == 200
            assert second_detail.json()["noBrokerScore"] <= 25
            assert second_detail.json()["brokerVerdict"] == "likely_broker"

            # 404 on unknown listing
            flag_missing = await client.post(
                "/api/listings/999999/flag-broker",
                json={"flaggedBy": "Me"},
            )
            assert flag_missing.status_code == 404

    asyncio.run(_run())


def test_alerts_crud_notifications_and_delivery_logs(tmp_path: Path, monkeypatch) -> None:
    app, db_path = _setup_app(tmp_path, monkeypatch)

    async def _run() -> None:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            # Pre-seeded rule exists
            rules_res = await client.get("/api/alerts")
            assert rules_res.status_code == 200
            assert len(rules_res.json()) >= 1

            # Create custom rule with webhookUrl & digestEnabled
            create_res = await client.post(
                "/api/alerts",
                json={
                    "name": "Bellandur 2BHK Webhook+Digest",
                    "localities": ["bellandur"],
                    "bhk": ["2bhk"],
                    "maxRentINR": 40000,
                    "minNoBrokerScore": 70,
                    "webhookUrl": "https://hooks.example.test/notify",
                    "digestEnabled": True,
                    "active": True,
                },
            )
            assert create_res.status_code == 201
            rule = create_res.json()
            rule_id = rule["id"]

            # Patch rule
            patch_res = await client.patch(
                f"/api/alerts/{rule_id}",
                json={"maxRentINR": 42000},
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["maxRentINR"] == 42000

            # Validation error (422) on empty name
            bad_res = await client.post("/api/alerts", json={"name": ""})
            assert bad_res.status_code == 422

            # Evaluate alerts directly with MockTransport for webhook delivery
            conn = init_db(db_path)
            try:
                fake_listing = {
                    "id": 1,
                    "title": "2BHK in Bellandur — ₹36,000/mo",
                    "locality": "Bellandur",
                    "bhk": "2BHK",
                    "monthlyRentINR": 36000,
                    "depositINR": 100000,
                    "furnishing": "semi_furnished",
                    "bachelorFriendly": True,
                    "noBrokerScore": 85,
                    "source": "reddit",
                    "sourceUrl": "https://reddit.com/r/bangalore/1",
                }
                # Test matches_rule fuzzy locality
                assert matches_rule(
                    {"locality": "Kadubeesanahalli", "bhk": "2BHK", "monthlyRentINR": 35000, "noBrokerScore": 80},
                    {"active": True, "localities": ["kadubesanhalli"], "bhk": ["2bhk"], "maxRentINR": 40000, "minNoBrokerScore": 70},
                )

                # Ingest a real listing in Bellandur first so FK exists
                ing = await client.post(
                    "/api/ingest/manual",
                    json={
                        "source": "reddit",
                        "author": "Owner1",
                        "rawText": "Direct owner 2BHK in Bellandur, rent 36000, zero brokerage.",
                    },
                )
                assert ing.status_code == 200
                real_listing = ing.json()["listing"]

                # Test webhook success via MockTransport on a fresh rule
                wh_rule_res = await client.post(
                    "/api/alerts",
                    json={
                        "name": "Mock Webhook Rule",
                        "localities": ["Bellandur"],
                        "bhk": ["2BHK"],
                        "minNoBrokerScore": 70,
                        "webhookUrl": "https://hooks.example.test/ok",
                        "digestEnabled": True,
                    },
                )
                assert wh_rule_res.status_code == 201

                def _handler(request: httpx.Request) -> httpx.Response:
                    return httpx.Response(200, json={"ok": True})

                async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as mock_client:
                    cnt = await evaluate_alerts_for_listing(conn, real_listing, http_client=mock_client)
                    assert cnt == 1
                    # Idempotent second call creates 0
                    cnt2 = await evaluate_alerts_for_listing(conn, real_listing, http_client=mock_client)
                    assert cnt2 == 0
            finally:
                conn.close()

            # Check notifications & read / read-all
            notifs_res = await client.get("/api/notifications")
            assert notifs_res.status_code == 200
            notifs = notifs_res.json()
            assert notifs["unreadCount"] >= 2
            first_notif_id = notifs["items"][0]["id"]

            read_one = await client.patch(f"/api/notifications/{first_notif_id}/read")
            assert read_one.status_code == 200
            assert read_one.json()["isRead"] is True

            read_all = await client.post("/api/notifications/read-all")
            assert read_all.status_code == 200
            assert read_all.json()["updated"] >= 1

            notifs_after = await client.get("/api/notifications")
            assert notifs_after.json()["unreadCount"] == 0

            # Check delivery logs include in_app, webhook, digest
            logs_res = await client.get("/api/notifications/delivery-log")
            assert logs_res.status_code == 200
            channels = {entry["channel"] for entry in logs_res.json()}
            assert {"in_app", "webhook", "digest"}.issubset(channels)

            # Delete alert rule & 404
            del_res = await client.delete(f"/api/alerts/{rule_id}")
            assert del_res.status_code == 200
            assert del_res.json() == {"deleted": True}
            assert (await client.delete(f"/api/alerts/{rule_id}")).status_code == 404
            assert (await client.patch(f"/api/alerts/{rule_id}", json={"active": False})).status_code == 404
            assert (await client.patch("/api/notifications/999999/read")).status_code == 404

    asyncio.run(_run())


def test_shortlist_notes_and_co_hunters(tmp_path: Path, monkeypatch) -> None:
    app, _ = _setup_app(tmp_path, monkeypatch)

    async def _run() -> None:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            # Ingest a listing
            ing = await client.post(
                "/api/ingest/manual",
                json={
                    "source": "facebook",
                    "author": "OwnerK",
                    "rawText": "Direct owner 2BHK in Kadubeesanahalli, rent 35000, no brokerage.",
                },
            )
            listing_id = ing.json()["listing"]["id"]

            # Shortlist PUT
            put_res = await client.put(
                f"/api/shortlist/{listing_id}",
                json={"status": "Interested", "updatedBy": "Me"},
            )
            assert put_res.status_code == 200
            assert put_res.json()["status"] == "Interested"

            # Add note (201)
            note_res = await client.post(
                f"/api/listings/{listing_id}/notes",
                json={"author": "Friend", "content": "Close to Cessna, let's visit Saturday!"},
            )
            assert note_res.status_code == 201
            assert note_res.json()["author"] == "Friend"

            # Detail reflects shortlist + notesCount
            detail = await client.get(f"/api/listings/{listing_id}")
            assert detail.status_code == 200
            assert detail.json()["shortlistStatus"] == "Interested"
            assert detail.json()["notesCount"] == 1
            assert len(detail.json()["notes"]) == 1

            # Filter shortlist
            sl_res = await client.get("/api/shortlist", params={"status": "Interested", "addedBy": "Me"})
            assert sl_res.status_code == 200
            assert len(sl_res.json()) == 1
            assert sl_res.json()[0]["id"] == listing_id

            # Delete shortlist
            del_sl = await client.delete(f"/api/shortlist/{listing_id}")
            assert del_sl.status_code == 200
            assert (await client.delete(f"/api/shortlist/{listing_id}")).status_code == 404

            # 404 on missing listing for shortlist/notes
            assert (
                await client.put("/api/shortlist/999999", json={"status": "Visited", "updatedBy": "Me"})
            ).status_code == 404
            assert (
                await client.post("/api/listings/999999/notes", json={"author": "Me", "content": "Hi"})
            ).status_code == 404

            # Co-hunters GET & PUT
            ch_get = await client.get("/api/co-hunters")
            assert ch_get.status_code == 200
            assert ch_get.json() == {"meName": "Me", "friendName": "Friend"}

            ch_put = await client.put("/api/co-hunters", json={"meName": "Aarav", "friendName": "Rohan"})
            assert ch_put.status_code == 200
            assert ch_put.json() == {"meName": "Aarav", "friendName": "Rohan"}

    asyncio.run(_run())

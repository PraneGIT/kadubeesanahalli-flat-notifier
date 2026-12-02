"""Comprehensive unit and pipeline tests for Milestone M1."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from app import broker_scorer, db, deduplicator, parser
from app.models import AlertRuleIn, FlagBrokerIn, ListingOut, ManualIngestIn, SyncResult
from app.sources.facebook import FacebookAdapter
from app.sources.reddit import RedditAdapter
from app.sources.replay_data import get_replay_posts
from app.sources.twitter import TwitterAdapter


# ---------------------------------------------------------------------------
# 1. Models
# ---------------------------------------------------------------------------


def test_models_validation():
    listing = ListingOut(
        id=1,
        externalId="fb-1",
        source="facebook",
        author="Owner",
        sourceUrl="https://facebook.com/1",
        postedAt="2026-12-01T10:00:00Z",
        rawText="2BHK in Kadubeesanahalli",
        title="2BHK in Kadubeesanahalli",
        locality="Kadubeesanahalli",
        bhk="2BHK",
        noBrokerScore=85,
        brokerVerdict="direct_owner",
    )
    assert listing.noBrokerScore == 85
    assert listing.alsoPostedOn == []

    rule = AlertRuleIn(name="Test Rule", localities=["Kadubeesanahalli"], bhk=["2BHK"])
    assert rule.minNoBrokerScore == 70
    assert rule.active is True

    FlagBrokerIn(flaggedBy="Me", reason="Asked 1 month brokerage")
    ManualIngestIn(source="reddit", rawText="2BHK in Bellandur")
    SyncResult(newListings=2, duplicatesMerged=1, notificationsCreated=1, sourceStatuses=[])


# ---------------------------------------------------------------------------
# 2. Database & FTS5
# ---------------------------------------------------------------------------


def test_db_init_seed_and_fts5(tmp_path: Path):
    db_file = tmp_path / "test_flats.db"
    conn = db.init_db(db_file)
    # Idempotent second call
    conn2 = db.init_db(db_file)
    conn2.close()

    # Check WAL mode on file DB
    mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert mode.lower() == "wal"

    # Check seeded default alert rule (exactly 1)
    rules = db.list_alert_rules(conn)
    assert len(rules) == 1
    assert rules[0]["name"] == "Kadubeesanahalli 2BHK — No Broker"
    assert "Kadubeesanahalli" in rules[0]["localities"]
    assert rules[0]["bhk"] == ["2BHK"]
    assert rules[0]["minNoBrokerScore"] == 70
    assert rules[0]["maxRentINR"] == 45000

    # Check seeded co-hunters
    co = db.get_co_hunters(conn)
    assert co == {"meName": "Me", "friendName": "Friend"}

    # Insert listings and verify FTS5 + special char sanitization
    id1 = db.insert_listing(
        conn,
        {
            "externalId": "ext-1",
            "source": "facebook",
            "author": "Anirudh",
            "sourceUrl": "https://fb.com/1",
            "postedAt": "2026-12-01T09:00:00Z",
            "rawText": "2BHK in Kadubeesanahalli near Cessna Park, rent 34k",
            "title": "2BHK in Kadubeesanahalli — ₹34,000/mo",
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "monthlyRentINR": 34000,
            "depositINR": 150000,
            "furnishing": "semi_furnished",
            "bachelorFriendly": True,
            "availableFrom": "1st Jan",
            "contactHints": ["9845012345"],
            "noBrokerScore": 90,
            "brokerVerdict": "direct_owner",
            "verdictReasons": ["No brokerage"],
            "alsoPostedOn": [],
        },
    )
    id2 = db.insert_listing(
        conn,
        {
            "externalId": "ext-2",
            "source": "twitter",
            "author": "BrokerX",
            "sourceUrl": "https://x.com/2",
            "postedAt": "2026-12-01T10:00:00Z",
            "rawText": "2BHK in Bellandur, 1 month brokerage",
            "title": "2BHK in Bellandur",
            "locality": "Bellandur",
            "bhk": "2BHK",
            "monthlyRentINR": None,
            "depositINR": None,
            "furnishing": "unknown",
            "bachelorFriendly": False,
            "availableFrom": None,
            "contactHints": [],
            "noBrokerScore": 25,
            "brokerVerdict": "likely_broker",
            "verdictReasons": ["Brokerage"],
            "alsoPostedOn": [],
        },
    )

    # FTS search with special characters must not crash
    items, total = db.query_listings(conn, q="Kadubeesanahalli - ₹34,000!")
    assert total == 1
    assert items[0]["id"] == id1

    # Punctuation-only query returns empty safely
    items_empty, total_empty = db.query_listings(conn, q="--- ₹ !!!")
    assert total_empty == 0
    assert items_empty == []

    # Sort rent_asc puts NULL rent LAST
    sorted_items, total_all = db.query_listings(conn, sort="rent_asc")
    assert total_all == 2
    assert sorted_items[0]["id"] == id1
    assert sorted_items[1]["id"] == id2

    # Shortlist & notes join
    db.upsert_shortlist_entry(conn, id1, "Interested", "Me")
    db.add_note(conn, id1, "Friend", "Looks great, let's call tonight")
    fetched = db.get_listing_by_id(conn, id1)
    assert fetched is not None
    assert fetched["shortlistStatus"] == "Interested"
    assert fetched["shortlistedBy"] == "Me"
    assert fetched["notesCount"] == 1

    conn.close()


# ---------------------------------------------------------------------------
# 3. Parser
# ---------------------------------------------------------------------------


def test_parser_fuzzy_locality_and_preposition_weighting():
    assert parser.extract_locality("2BHK in kadubesanhalli near Prestige Tech Park") == "Kadubeesanahalli"
    assert parser.extract_locality("Flat available at kadu beesanahalli") == "Kadubeesanahalli"
    assert parser.extract_locality("2BHK in kbh, Bangalore") == "Kadubeesanahalli"
    # Fuzzy SequenceMatcher >= 0.78
    assert parser.extract_locality("2BHK in kadubessanhali") == "Kadubeesanahalli"
    # Preposition weighting: "in Kadubeesanahalli" > "near Marathahalli"
    assert parser.extract_locality("2BHK in Kadubeesanahalli near Marathahalli") == "Kadubeesanahalli"
    assert parser.extract_locality("No location mentioned here") == "Unknown"


def test_parser_bhk_shared_precedence():
    assert parser.extract_bhk("Looking for a male flatmate for 1 room in a 2BHK") == "Shared"
    assert parser.extract_bhk("Flatmate replacement in 3BHK gated society") == "Shared"
    assert parser.extract_bhk("Spacious 2 BHK apartment for rent") == "2BHK"
    assert parser.extract_bhk("1RK studio available") == "1BHK"
    assert parser.extract_bhk("3-bhk luxury flat") == "3BHK"


def test_parser_rent_deposit_disambiguation_and_exclusions():
    # Labeled rent & deposit with sqft and maintenance exclusions
    p1 = parser.parse_post(
        "2BHK in Kadubeesanahalli, 1200 sqft, maintenance 3000. "
        "Rent 28k, deposit 1.5L. Call +91 98450-12345."
    )
    assert p1.monthlyRentINR == 28000
    assert p1.depositINR == 150000
    assert "9845012345" in p1.contactHints

    # N months deposit calculation
    p2 = parser.parse_post("2BHK in Bellandur, ₹32,000/month, 4 months deposit, brokerage 15000")
    assert p2.monthlyRentINR == 32000
    assert p2.depositINR == 128000

    # Rent + maintenance on same clause should not exclude rent
    p3 = parser.parse_post("Rent 28k + 3k maintenance, 1.5L deposit")
    assert p3.monthlyRentINR == 28000
    assert p3.depositINR == 150000

    # Adjacent label across comma without currency prefix should not shift start/distance
    p4 = parser.parse_post("28k rent, 1L deposit, 1200 sqft, 9876543210")
    assert p4.monthlyRentINR == 28000
    assert p4.depositINR == 100000
    assert "9876543210" in p4.contactHints


def test_parser_furnishing_bachelor_availability_and_title():
    p = parser.parse_post(
        "2BHK semi-furnished flat in Panathur. Family only, no bachelors. Available from 1st Jan. DM me."
    )
    assert p.furnishing == "semi_furnished"
    assert p.bachelorFriendly is False
    assert p.availableFrom == "1St Jan"
    assert "DM" in p.contactHints
    assert "2BHK" in p.title
    assert "Panathur" in p.title

    p_un = parser.parse_post("Unfurnished 1BHK in Marathahalli, ready to move, bachelors welcome")
    assert p_un.furnishing == "unfurnished"
    assert p_un.bachelorFriendly is True
    assert p_un.availableFrom == "Immediate"


# ---------------------------------------------------------------------------
# 4. Broker Scorer
# ---------------------------------------------------------------------------


def test_broker_scorer_negation_awareness_and_penalties():
    # Negated brokerage boosts score -> direct_owner
    res_owner = broker_scorer.score_listing(
        "Direct owner 2BHK in Kadubeesanahalli. No brokerage, zero commission!"
    )
    assert res_owner.noBrokerScore >= 75
    assert res_owner.brokerVerdict == "direct_owner"

    # Negation trap: "No pets, 1 month brokerage" MUST still penalize
    res_broker = broker_scorer.score_listing("2BHK in Kadubeesanahalli. No pets, 1 month brokerage.")
    assert res_broker.noBrokerScore < 50
    assert res_broker.brokerVerdict == "likely_broker"

    # Multi-post phone & author frequency penalty
    res_disguised = broker_scorer.score_listing(
        "2BHK in Kadubeesanahalli, no brokerage",
        author="blr_homes_rohit",
        phone_listing_count=3,
        author_listing_count=3,
    )
    assert res_disguised.noBrokerScore < 50
    assert res_disguised.brokerVerdict == "likely_broker"

    # Blacklist penalty caps <= 25
    res_flagged = broker_scorer.score_listing(
        "Direct owner, no brokerage",
        is_flagged=True,
    )
    assert res_flagged.noBrokerScore <= 25
    assert res_flagged.brokerVerdict == "likely_broker"


# ---------------------------------------------------------------------------
# 5. Deduplicator
# ---------------------------------------------------------------------------


def test_deduplicator_phone_jaccard_and_unknown_guards():
    existing = [
        {
            "id": 1,
            "externalId": "fb-1",
            "source": "facebook",
            "sourceUrl": "https://fb.com/1",
            "postedAt": "2026-12-01T08:00:00Z",
            "rawText": "Vacating our 2BHK in Kadubeesanahalli, rent 31k, deposit 1L, semi-furnished.",
            "locality": "Kadubeesanahalli",
            "bhk": "2BHK",
            "monthlyRentINR": 31000,
            "depositINR": None,
            "furnishing": "semi_furnished",
            "availableFrom": None,
            "contactHints": ["9845012345"],
            "alsoPostedOn": [],
        }
    ]

    # Rule 1: Same phone + locality + BHK within 14 days
    cand_phone = {
        "externalId": "rd-1",
        "source": "reddit",
        "sourceUrl": "https://reddit.com/1",
        "postedAt": "2026-12-05T10:00:00Z",
        "rawText": "Different wording but same flat in Kadubeesanahalli +91 98450 12345",
        "locality": "Kadubeesanahalli",
        "bhk": "2BHK",
        "depositINR": 100000,
        "availableFrom": "15th Dec",
        "contactHints": ["9845012345", "DM"],
    }
    dup = deduplicator.find_duplicate(cand_phone, existing)
    assert dup is not None
    assert dup["id"] == 1

    merged = deduplicator.merge_listing_into_primary(dup, cand_phone)
    assert merged["depositINR"] == 100000
    assert merged["availableFrom"] == "15th Dec"
    assert "DM" in merged["contactHints"]
    assert merged["alsoPostedOn"] == [{"source": "reddit", "sourceUrl": "https://reddit.com/1"}]

    # Merging same duplicate again does not duplicate alsoPostedOn
    merged_again = deduplicator.merge_listing_into_primary(merged, cand_phone)
    assert len(merged_again["alsoPostedOn"]) == 1

    # Rule 2: High Jaccard similarity >= 0.75 within 7 days without phone
    cand_text = {
        "externalId": "tw-1",
        "source": "twitter",
        "sourceUrl": "https://x.com/1",
        "postedAt": "2026-12-02T08:00:00Z",
        "rawText": "Vacating our 2BHK in Kadubeesanahalli, rent 31k, deposit 1L, semi-furnished. DM",
        "locality": "Kadubeesanahalli",
        "bhk": "2BHK",
        "contactHints": ["DM"],
    }
    assert deduplicator.find_duplicate(cand_text, existing) is not None

    # Guard against Unknown locality/BHK
    unknown_existing = [dict(existing[0], locality="Unknown", bhk="Unknown")]
    unknown_cand = dict(cand_phone, locality="Unknown", bhk="Unknown")
    assert deduplicator.find_duplicate(unknown_cand, unknown_existing) is None


# ---------------------------------------------------------------------------
# 6. Source Adapters & Replay
# ---------------------------------------------------------------------------


def test_source_adapters_live_and_fallback():
    replay_all = get_replay_posts()
    assert len(replay_all) >= 15
    assert {p.source for p in replay_all} == {"facebook", "twitter", "reddit"}

    async def _run():
        # Reddit live mock
        def reddit_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "data": {
                        "children": [
                            {
                                "data": {
                                    "id": "abc123",
                                    "title": "2BHK in Kadubeesanahalli",
                                    "selftext": "No brokerage, rent 35k",
                                    "author": "blr_dev",
                                    "created_utc": 1764580000,
                                    "permalink": "/r/bangalore/comments/abc123",
                                }
                            }
                        ]
                    }
                },
            )

        reddit_live = RedditAdapter(
            mode="auto",
            client=httpx.AsyncClient(transport=httpx.MockTransport(reddit_handler)),
        )
        res_rd_live = await reddit_live.fetch_posts()
        assert res_rd_live.mode == "live"
        assert len(res_rd_live.posts) == 1

        # Reddit HTTP 429 fallback
        reddit_err = RedditAdapter(
            mode="auto",
            client=httpx.AsyncClient(
                transport=httpx.MockTransport(lambda req: httpx.Response(429))
            ),
        )
        res_rd_fb = await reddit_err.fetch_posts()
        assert res_rd_fb.mode == "fallback_replay"
        assert len(res_rd_fb.posts) > 0

        # Twitter unconfigured auto -> immediate fallback_replay
        tw_unconf = TwitterAdapter(mode="auto", bearer_token="", nitter_base_url="")
        res_tw_fb = await tw_unconf.fetch_posts()
        assert res_tw_fb.mode == "fallback_replay"
        assert len(res_tw_fb.posts) > 0

        # Facebook manual_only -> empty posts
        fb_manual = FacebookAdapter(mode="manual_only")
        res_fb_manual = await fb_manual.fetch_posts()
        assert res_fb_manual.mode == "manual_only"
        assert res_fb_manual.posts == []

    asyncio.run(_run())


# ---------------------------------------------------------------------------
# 7. End-to-End M1 Pipeline Smoke Test
# ---------------------------------------------------------------------------


def test_m1_end_to_end_pipeline_smoke(tmp_path: Path):
    conn = db.init_db(tmp_path / "pipeline.db")

    async def _fetch_all():
        adapters = [
            FacebookAdapter(mode="replay"),
            TwitterAdapter(mode="replay"),
            RedditAdapter(mode="replay"),
        ]
        all_posts = []
        for adapter in adapters:
            res = await adapter.fetch_posts()
            all_posts.extend(res.posts)
        return all_posts

    posts = asyncio.run(_fetch_all())
    assert len(posts) >= 15

    flagged = db.get_flagged_contacts_set(conn)
    new_count = 0
    merged_count = 0

    for post in posts:
        parsed = parser.parse_post(post.rawText, title=post.title)
        phones = deduplicator.extract_normalized_phones(parsed.contactHints, post.rawText)
        phone_cnt, author_cnt = db.count_listings_by_phone_or_author(conn, phones, post.author)
        is_flagged = (post.author.lower() in flagged) or any(p in flagged for p in phones)

        score_res = broker_scorer.score_listing(
            raw_text=post.rawText,
            author=post.author,
            contact_hints=parsed.contactHints,
            phone_listing_count=phone_cnt,
            author_listing_count=author_cnt,
            is_flagged=is_flagged,
        )

        candidate = {
            "externalId": post.externalId,
            "source": post.source,
            "author": post.author,
            "sourceUrl": post.sourceUrl,
            "postedAt": post.postedAt,
            "rawText": post.rawText,
            "title": parsed.title,
            "locality": parsed.locality,
            "bhk": parsed.bhk,
            "monthlyRentINR": parsed.monthlyRentINR,
            "depositINR": parsed.depositINR,
            "furnishing": parsed.furnishing,
            "bachelorFriendly": parsed.bachelorFriendly,
            "availableFrom": parsed.availableFrom,
            "contactHints": parsed.contactHints,
            "noBrokerScore": score_res.noBrokerScore,
            "brokerVerdict": score_res.brokerVerdict,
            "verdictReasons": score_res.verdictReasons,
            "alsoPostedOn": [],
        }

        existing = db.list_all_listings_raw(conn)
        dup = deduplicator.find_duplicate(candidate, existing)
        if dup is not None:
            merged = deduplicator.merge_listing_into_primary(dup, candidate)
            db.update_listing_merge(conn, dup["id"], merged)
            merged_count += 1
        else:
            db.insert_listing(conn, candidate)
            new_count += 1

    assert merged_count >= 2  # fb-kad-001/rd-kad-001 and rd-kad-003/tw-kad-003
    assert new_count >= 12

    # Search Kadubeesanahalli 2BHK No-Broker via FTS5
    items, total = db.query_listings(
        conn,
        locality="Kadubeesanahalli",
        bhk="2BHK",
        no_broker_only=True,
        q="Kadubeesanahalli",
    )
    assert total >= 2
    # Cross-posted listing has alsoPostedOn populated
    assert any(len(it["alsoPostedOn"]) >= 1 for it in items)
    # Explicit broker post is excluded from no_broker_only
    assert all(it["externalId"] != "fb-brk-008" for it in items)

    conn.close()

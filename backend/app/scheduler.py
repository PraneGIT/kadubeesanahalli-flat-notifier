"""In-process ingestion pipeline, sync engine, and periodic background scheduler."""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from typing import Any

import httpx

from app.alerts import evaluate_alerts_for_listing
from app.broker_scorer import score_listing
from app.db import (
    count_listings_by_phone_or_author,
    get_connection,
    get_flagged_contacts_set,
    get_latest_source_statuses,
    get_listing_by_id,
    insert_listing,
    list_all_listings_raw,
    record_ingest_run,
    update_listing_merge,
    utc_now_iso,
)
from app.deduplicator import (
    extract_normalized_phones,
    find_duplicate,
    merge_listing_into_primary,
)
from app.models import SourceStatusOut, SyncResult
from app.parser import parse_post
from app.sources.base import RawSocialPost, SourceAdapter, SourceFetchResult
from app.sources.facebook import FacebookAdapter
from app.sources.reddit import RedditAdapter
from app.sources.telegram import TelegramAdapter
from app.sources.twitter import TwitterAdapter

_sync_lock = asyncio.Lock()


async def ingest_post(
    conn: sqlite3.Connection,
    post: RawSocialPost,
    http_client: httpx.AsyncClient | None = None,
) -> tuple[dict[str, Any], bool, int]:
    """Parse, deduplicate, score, persist, and evaluate alerts for a single social post.

    Returns (listing_dict, is_duplicate, notifications_created).
    """
    parsed = parse_post(post.rawText, title=post.title)
    candidate: dict[str, Any] = {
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
        "alsoPostedOn": [],
    }

    existing_listings = list_all_listings_raw(conn)
    dup = find_duplicate(candidate, existing_listings)
    if dup is not None:
        if dup.get("source") == post.source and dup.get("externalId") == post.externalId:
            saved_dup = get_listing_by_id(conn, int(dup["id"])) or dup
            return saved_dup, True, 0

        merged = merge_listing_into_primary(dup, candidate)
        update_listing_merge(conn, int(dup["id"]), merged)
        saved_dup = get_listing_by_id(conn, int(dup["id"])) or merged
        return saved_dup, True, 0

    phones = extract_normalized_phones(parsed.contactHints, post.rawText)
    phone_count, author_count = count_listings_by_phone_or_author(conn, phones, post.author)
    flagged_set = get_flagged_contacts_set(conn)
    is_flagged = (post.author.strip().lower() in flagged_set) or any(
        p.lower() in flagged_set for p in phones
    )

    score_res = score_listing(
        post.rawText,
        author=post.author,
        contact_hints=parsed.contactHints,
        phone_listing_count=phone_count,
        author_listing_count=author_count,
        is_flagged=is_flagged,
    )
    candidate["noBrokerScore"] = score_res.noBrokerScore
    candidate["brokerVerdict"] = score_res.brokerVerdict
    candidate["verdictReasons"] = score_res.verdictReasons

    listing_id = insert_listing(conn, candidate)
    saved = get_listing_by_id(conn, listing_id)
    assert saved is not None

    notif_count = await evaluate_alerts_for_listing(conn, saved, http_client=http_client)
    return saved, False, notif_count


async def sync_sources(
    conn: sqlite3.Connection,
    sources: list[str] | None = None,
    adapters: list[SourceAdapter] | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> SyncResult:
    """Fetch from configured social adapters, ingest posts, and record ingest_runs."""
    async with _sync_lock:
        active_adapters: list[SourceAdapter] = (
            list(adapters)
            if adapters is not None
            else [RedditAdapter(), TwitterAdapter(), FacebookAdapter(), TelegramAdapter()]
        )
        if sources:
            wanted = {s.strip().lower() for s in sources if s.strip()}
            active_adapters = [a for a in active_adapters if a.source_name.lower() in wanted]

        total_new = 0
        total_dups = 0
        total_notifs = 0
        statuses: list[SourceStatusOut] = []

        for adapter in active_adapters:
            started_at = utc_now_iso()
            try:
                fetch_res = await adapter.fetch_posts()
            except Exception as exc:
                fetch_res = SourceFetchResult(
                    source=adapter.source_name,
                    mode="fallback_replay",
                    posts=[],
                    lastError=str(exc),
                )

            src_new = 0
            src_dups = 0
            for post in fetch_res.posts:
                _, is_dup, notif_cnt = await ingest_post(conn, post, http_client=http_client)
                if is_dup:
                    src_dups += 1
                else:
                    src_new += 1
                total_notifs += notif_cnt

            finished_at = utc_now_iso()
            record_ingest_run(
                conn,
                source=fetch_res.source,
                mode=fetch_res.mode,
                posts_fetched=len(fetch_res.posts),
                new_listings=src_new,
                duplicates_merged=src_dups,
                last_error=fetch_res.lastError,
                started_at=started_at,
                finished_at=finished_at,
            )

            total_new += src_new
            total_dups += src_dups
            statuses.append(
                SourceStatusOut(
                    source=fetch_res.source,
                    mode=fetch_res.mode,
                    lastSyncedAt=finished_at,
                    lastError=fetch_res.lastError,
                    postsFetched=len(fetch_res.posts),
                )
            )

        return SyncResult(
            newListings=total_new,
            duplicatesMerged=total_dups,
            notificationsCreated=total_notifs,
            sourceStatuses=statuses,
        )


def get_sources_status(conn: sqlite3.Connection) -> list[SourceStatusOut]:
    rows = get_latest_source_statuses(conn)
    return [SourceStatusOut(**row) for row in rows]


async def periodic_sync_loop(
    db_path: str | Path | None,
    stop_event: asyncio.Event,
    interval_seconds: int = 300,
) -> None:
    """Periodically sync all sources until stop_event is set or task is cancelled."""
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
            break
        except asyncio.TimeoutError:
            pass

        if stop_event.is_set():
            break

        conn = get_connection(db_path)
        try:
            await sync_sources(conn)
        except asyncio.CancelledError:
            raise
        except Exception:
            pass
        finally:
            conn.close()

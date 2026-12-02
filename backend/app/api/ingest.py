"""Sync, manual import, webhook push, and source status API routes."""

from __future__ import annotations

import sqlite3
from uuid import uuid4

from fastapi import APIRouter, Body, Depends

from app.api.deps import get_db
from app.db import utc_now_iso
from app.models import ManualIngestIn, ManualIngestOut, SourceStatusOut, SyncRequest, SyncResult
from app.scheduler import get_sources_status, ingest_post, sync_sources
from app.sources.base import RawSocialPost

router = APIRouter(tags=["ingest"])


@router.post("/sync", response_model=SyncResult)
async def trigger_sync(
    body: SyncRequest | None = Body(default=None),
    conn: sqlite3.Connection = Depends(get_db),
) -> SyncResult:
    sources = body.sources if body else None
    return await sync_sources(conn, sources=sources)


@router.post("/ingest/manual", response_model=ManualIngestOut)
async def ingest_manual(
    body: ManualIngestIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> ManualIngestOut:
    ext_id = f"manual-{uuid4().hex[:12]}"
    post = RawSocialPost(
        externalId=ext_id,
        source=body.source,
        author=body.author or "Manual Import",
        sourceUrl=body.sourceUrl or f"https://manual.local/{ext_id}",
        postedAt=utc_now_iso(),
        rawText=body.rawText,
        title=body.title,
    )
    listing, is_dup, notif_count = await ingest_post(conn, post)
    return ManualIngestOut(
        listing=listing,
        isDuplicate=is_dup,
        notificationsCreated=notif_count,
    )


@router.post("/ingest/webhook", response_model=ManualIngestOut)
async def ingest_webhook(
    body: ManualIngestIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> ManualIngestOut:
    ext_id = f"webhook-{uuid4().hex[:12]}"
    post = RawSocialPost(
        externalId=ext_id,
        source=body.source,
        author=body.author or "Webhook Push",
        sourceUrl=body.sourceUrl or f"https://webhook.local/{ext_id}",
        postedAt=utc_now_iso(),
        rawText=body.rawText,
        title=body.title,
    )
    listing, is_dup, notif_count = await ingest_post(conn, post)
    return ManualIngestOut(
        listing=listing,
        isDuplicate=is_dup,
        notificationsCreated=notif_count,
    )


@router.get("/sources/status", response_model=list[SourceStatusOut])
def read_sources_status(
    conn: sqlite3.Connection = Depends(get_db),
) -> list[SourceStatusOut]:
    return get_sources_status(conn)

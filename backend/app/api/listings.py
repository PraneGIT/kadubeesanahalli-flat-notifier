"""Listings search, detail, and broker-flagging API routes."""

from __future__ import annotations

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_db
from app.broker_scorer import score_listing
from app.db import (
    add_flagged_contact,
    count_listings_by_phone_or_author,
    get_flagged_contacts_set,
    get_listing_by_id,
    get_notes_for_listing,
    get_shortlist_entry,
    list_all_listings_raw,
    query_listings,
    update_listing_score,
)
from app.deduplicator import extract_normalized_phones
from app.models import (
    FlagBrokerIn,
    ListingDetailOut,
    ListingOut,
    ListingsListOut,
)

router = APIRouter(tags=["listings"])


@router.get("/listings", response_model=ListingsListOut)
def list_listings(
    locality: str | None = None,
    bhk: str | None = None,
    maxRent: int | None = Query(default=None, ge=0),
    maxDeposit: int | None = Query(default=None, ge=0),
    furnishing: str | None = None,
    bachelorFriendly: bool | None = None,
    source: str | None = None,
    noBrokerOnly: bool = False,
    minScore: int | None = Query(default=None, ge=0, le=100),
    q: str | None = None,
    sort: Literal["newest", "rent_asc", "score_desc"] = "newest",
    includeBrokers: bool = True,
    conn: sqlite3.Connection = Depends(get_db),
) -> ListingsListOut:
    items, total = query_listings(
        conn,
        locality=locality,
        bhk=bhk,
        max_rent=maxRent,
        max_deposit=maxDeposit,
        furnishing=furnishing,
        bachelor_friendly=bachelorFriendly,
        source=source,
        no_broker_only=noBrokerOnly,
        min_score=minScore,
        q=q,
        sort=sort,
        include_brokers=includeBrokers,
    )
    return ListingsListOut(items=items, total=total)


@router.get("/listings/{listing_id}", response_model=ListingDetailOut)
def get_listing_detail(
    listing_id: int,
    conn: sqlite3.Connection = Depends(get_db),
) -> ListingDetailOut:
    listing = get_listing_by_id(conn, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")

    notes = get_notes_for_listing(conn, listing_id)
    shortlist_entry = get_shortlist_entry(conn, listing_id)
    return ListingDetailOut(**listing, notes=notes, shortlistEntry=shortlist_entry)


@router.post("/listings/{listing_id}/flag-broker", response_model=ListingOut)
def flag_listing_as_broker(
    listing_id: int,
    body: FlagBrokerIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> ListingOut:
    listing = get_listing_by_id(conn, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")

    flagged_phones = extract_normalized_phones(
        listing.get("contactHints", []),
        listing.get("rawText", ""),
    )
    author_norm = str(listing.get("author", "")).strip().lower()

    for phone in flagged_phones:
        add_flagged_contact(conn, phone, body.flaggedBy, body.reason)
    if author_norm and author_norm not in {"manual import", "webhook push", "anonymous", "unknown"}:
        add_flagged_contact(conn, author_norm, body.flaggedBy, body.reason)

    flagged_set = get_flagged_contacts_set(conn)
    all_listings = list_all_listings_raw(conn)

    for item in all_listings:
        item_phones = extract_normalized_phones(
            item.get("contactHints", []),
            item.get("rawText", ""),
        )
        item_author = str(item.get("author", "")).strip().lower()
        shares_contact = (
            item["id"] == listing_id
            or bool(item_phones & flagged_phones)
            or (bool(author_norm) and item_author == author_norm)
        )
        if not shares_contact:
            continue

        is_flagged = (item_author in flagged_set) or any(
            p.lower() in flagged_set for p in item_phones
        )
        phone_count, author_count = count_listings_by_phone_or_author(
            conn,
            item_phones,
            item.get("author", ""),
        )
        score_res = score_listing(
            item.get("rawText", ""),
            author=item.get("author", ""),
            contact_hints=item.get("contactHints", []),
            phone_listing_count=phone_count,
            author_listing_count=author_count,
            is_flagged=is_flagged,
        )
        update_listing_score(
            conn,
            int(item["id"]),
            score_res.noBrokerScore,
            score_res.brokerVerdict,
            score_res.verdictReasons,
        )

    updated = get_listing_by_id(conn, listing_id)
    assert updated is not None
    return ListingOut(**updated)

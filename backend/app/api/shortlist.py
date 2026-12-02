"""Co-hunter shared shortlist, notes, and profile API routes."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_db
from app.db import (
    add_note,
    delete_shortlist_entry,
    get_co_hunters,
    get_listing_by_id,
    query_shortlisted_listings,
    update_co_hunters,
    upsert_shortlist_entry,
)
from app.models import (
    CoHuntersIn,
    CoHuntersOut,
    ListingOut,
    NoteIn,
    NoteOut,
    ShortlistEntryIn,
    ShortlistEntryOut,
    ShortlistStatus,
)

router = APIRouter(tags=["shortlist"])


@router.get("/shortlist", response_model=list[ListingOut])
def get_shortlist(
    status: ShortlistStatus | None = None,
    addedBy: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> list[ListingOut]:
    rows = query_shortlisted_listings(conn, status=status, added_by=addedBy)
    return [ListingOut(**r) for r in rows]


@router.put("/shortlist/{listing_id}", response_model=ShortlistEntryOut)
def put_shortlist(
    listing_id: int,
    body: ShortlistEntryIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> ShortlistEntryOut:
    if get_listing_by_id(conn, listing_id) is None:
        raise HTTPException(status_code=404, detail="Listing not found")
    entry = upsert_shortlist_entry(conn, listing_id, body.status, body.updatedBy)
    return ShortlistEntryOut(**entry)


@router.delete("/shortlist/{listing_id}")
def remove_shortlist(
    listing_id: int,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, bool]:
    deleted = delete_shortlist_entry(conn, listing_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Shortlist entry not found")
    return {"deleted": True}


@router.post("/listings/{listing_id}/notes", response_model=NoteOut, status_code=201)
def post_listing_note(
    listing_id: int,
    body: NoteIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> NoteOut:
    if get_listing_by_id(conn, listing_id) is None:
        raise HTTPException(status_code=404, detail="Listing not found")
    note = add_note(conn, listing_id, body.author, body.content)
    return NoteOut(**note)


@router.get("/co-hunters", response_model=CoHuntersOut)
def read_co_hunters(conn: sqlite3.Connection = Depends(get_db)) -> CoHuntersOut:
    return CoHuntersOut(**get_co_hunters(conn))


@router.put("/co-hunters", response_model=CoHuntersOut)
def write_co_hunters(
    body: CoHuntersIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> CoHuntersOut:
    return CoHuntersOut(**update_co_hunters(conn, body.meName, body.friendName))

"""SQLite 3 + FTS5 database schema, seeding, and repository functions."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.parser import extract_locality

DEFAULT_DB_PATH = "/home/antigravity/data/flats.db"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def resolve_db_path(db_path: str | Path | None = None) -> str:
    if db_path is not None:
        return str(db_path)
    return os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH)


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with WAL (for file DBs), foreign_keys, and busy_timeout."""
    resolved = resolve_db_path(db_path)
    if resolved != ":memory:":
        Path(resolved).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(resolved, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    if resolved != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Idempotently initialize schema, FTS5 virtual table, triggers, and default seeds."""
    conn = get_connection(db_path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id TEXT NOT NULL,
            source TEXT NOT NULL,
            author TEXT NOT NULL,
            source_url TEXT NOT NULL,
            posted_at TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            title TEXT NOT NULL,
            locality TEXT NOT NULL,
            bhk TEXT NOT NULL,
            monthly_rent_inr INTEGER,
            deposit_inr INTEGER,
            furnishing TEXT NOT NULL DEFAULT 'unknown',
            bachelor_friendly INTEGER NOT NULL DEFAULT 1,
            available_from TEXT,
            contact_hints TEXT NOT NULL DEFAULT '[]',
            no_broker_score INTEGER NOT NULL,
            broker_verdict TEXT NOT NULL,
            verdict_reasons TEXT NOT NULL DEFAULT '[]',
            also_posted_on TEXT NOT NULL DEFAULT '[]',
            duplicate_group_id TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(source, external_id)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS listings_fts USING fts5(
            title,
            raw_text,
            locality,
            author,
            content='listings',
            content_rowid='id',
            tokenize='unicode61'
        );

        CREATE TRIGGER IF NOT EXISTS listings_ai AFTER INSERT ON listings BEGIN
            INSERT INTO listings_fts(rowid, title, raw_text, locality, author)
            VALUES (new.id, new.title, new.raw_text, new.locality, new.author);
        END;

        CREATE TRIGGER IF NOT EXISTS listings_ad AFTER DELETE ON listings BEGIN
            INSERT INTO listings_fts(listings_fts, rowid, title, raw_text, locality, author)
            VALUES ('delete', old.id, old.title, old.raw_text, old.locality, old.author);
        END;

        CREATE TRIGGER IF NOT EXISTS listings_au AFTER UPDATE ON listings BEGIN
            INSERT INTO listings_fts(listings_fts, rowid, title, raw_text, locality, author)
            VALUES ('delete', old.id, old.title, old.raw_text, old.locality, old.author);
            INSERT INTO listings_fts(rowid, title, raw_text, locality, author)
            VALUES (new.id, new.title, new.raw_text, new.locality, new.author);
        END;

        CREATE TABLE IF NOT EXISTS alert_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            localities TEXT NOT NULL DEFAULT '[]',
            bhk TEXT NOT NULL DEFAULT '[]',
            max_rent_inr INTEGER,
            max_deposit_inr INTEGER,
            min_no_broker_score INTEGER NOT NULL DEFAULT 70,
            bachelor_friendly_only INTEGER NOT NULL DEFAULT 0,
            furnishing TEXT NOT NULL DEFAULT '[]',
            sources TEXT NOT NULL DEFAULT '[]',
            webhook_url TEXT,
            digest_enabled INTEGER NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rule_id INTEGER NOT NULL REFERENCES alert_rules(id) ON DELETE CASCADE,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            UNIQUE(rule_id, listing_id)
        );

        CREATE TABLE IF NOT EXISTS delivery_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notification_id INTEGER REFERENCES notifications(id) ON DELETE CASCADE,
            rule_id INTEGER REFERENCES alert_rules(id) ON DELETE SET NULL,
            channel TEXT NOT NULL,
            status TEXT NOT NULL,
            target TEXT,
            detail TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shortlist_entries (
            listing_id INTEGER PRIMARY KEY REFERENCES listings(id) ON DELETE CASCADE,
            status TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            author TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ingest_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            mode TEXT NOT NULL,
            posts_fetched INTEGER NOT NULL DEFAULT 0,
            new_listings INTEGER NOT NULL DEFAULT 0,
            duplicates_merged INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS flagged_contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contact_value TEXT NOT NULL UNIQUE,
            reason TEXT,
            flagged_by TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS co_hunters (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            me_name TEXT NOT NULL DEFAULT 'Me',
            friend_name TEXT NOT NULL DEFAULT 'Friend',
            updated_at TEXT NOT NULL
        );
        """
    )
    seed_defaults(conn)
    conn.commit()
    return conn


def seed_defaults(conn: sqlite3.Connection) -> None:
    """Idempotently seed default Kadubeesanahalli alert rule and co-hunter profiles."""
    now = utc_now_iso()
    default_rule_name = "Kadubeesanahalli 2BHK — No Broker"
    existing = conn.execute(
        "SELECT id FROM alert_rules WHERE name = ?",
        (default_rule_name,),
    ).fetchone()
    if existing is None:
        conn.execute(
            """
            INSERT INTO alert_rules (
                name, localities, bhk, max_rent_inr, max_deposit_inr,
                min_no_broker_score, bachelor_friendly_only, furnishing,
                sources, webhook_url, digest_enabled, active, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                default_rule_name,
                json.dumps(["Kadubeesanahalli", "Bellandur", "Panathur", "Marathahalli"]),
                json.dumps(["2BHK"]),
                45000,
                None,
                70,
                0,
                json.dumps([]),
                json.dumps([]),
                None,
                0,
                1,
                now,
                now,
            ),
        )

    conn.execute(
        """
        INSERT OR IGNORE INTO co_hunters (id, me_name, friend_name, updated_at)
        VALUES (1, 'Me', 'Friend', ?)
        """,
        (now,),
    )
    conn.commit()


def sanitize_fts_query(q: str | None) -> str:
    """Convert arbitrary user search text into a safe FTS5 MATCH expression."""
    if not q:
        return ""
    tokens = re.findall(r"[a-zA-Z0-9]+", q)
    if not tokens:
        return ""
    return " AND ".join(f'"{tok}"' for tok in tokens)


def _row_to_listing_dict(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    return {
        "id": row["id"],
        "externalId": row["external_id"],
        "source": row["source"],
        "author": row["author"],
        "sourceUrl": row["source_url"],
        "postedAt": row["posted_at"],
        "rawText": row["raw_text"],
        "title": row["title"],
        "locality": row["locality"],
        "bhk": row["bhk"],
        "monthlyRentINR": row["monthly_rent_inr"],
        "depositINR": row["deposit_inr"],
        "furnishing": row["furnishing"],
        "bachelorFriendly": bool(row["bachelor_friendly"]),
        "availableFrom": row["available_from"],
        "contactHints": json.loads(row["contact_hints"] or "[]"),
        "noBrokerScore": row["no_broker_score"],
        "brokerVerdict": row["broker_verdict"],
        "verdictReasons": json.loads(row["verdict_reasons"] or "[]"),
        "alsoPostedOn": json.loads(row["also_posted_on"] or "[]"),
        "duplicateGroupId": row["duplicate_group_id"],
        "shortlistStatus": row["shortlist_status"] if "shortlist_status" in keys else None,
        "shortlistedBy": row["shortlisted_by"] if "shortlisted_by" in keys else None,
        "notesCount": int(row["notes_count"]) if "notes_count" in keys and row["notes_count"] is not None else 0,
    }


def insert_listing(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
    """Insert a new listing and return its row ID."""
    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO listings (
            external_id, source, author, source_url, posted_at, raw_text, title,
            locality, bhk, monthly_rent_inr, deposit_inr, furnishing, bachelor_friendly,
            available_from, contact_hints, no_broker_score, broker_verdict,
            verdict_reasons, also_posted_on, duplicate_group_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["externalId"],
            data["source"],
            data["author"],
            data["sourceUrl"],
            data["postedAt"],
            data["rawText"],
            data["title"],
            data["locality"],
            data["bhk"],
            data.get("monthlyRentINR"),
            data.get("depositINR"),
            data.get("furnishing", "unknown"),
            1 if data.get("bachelorFriendly", True) else 0,
            data.get("availableFrom"),
            json.dumps(data.get("contactHints", [])),
            data["noBrokerScore"],
            data["brokerVerdict"],
            json.dumps(data.get("verdictReasons", [])),
            json.dumps(data.get("alsoPostedOn", [])),
            data.get("duplicateGroupId"),
            now,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def update_listing_merge(conn: sqlite3.Connection, listing_id: int, data: dict[str, Any]) -> None:
    """Update a primary listing after merging a cross-platform duplicate."""
    conn.execute(
        """
        UPDATE listings
        SET monthly_rent_inr = ?,
            deposit_inr = ?,
            furnishing = ?,
            available_from = ?,
            contact_hints = ?,
            also_posted_on = ?
        WHERE id = ?
        """,
        (
            data.get("monthlyRentINR"),
            data.get("depositINR"),
            data.get("furnishing", "unknown"),
            data.get("availableFrom"),
            json.dumps(data.get("contactHints", [])),
            json.dumps(data.get("alsoPostedOn", [])),
            listing_id,
        ),
    )
    conn.commit()


def update_listing_score(
    conn: sqlite3.Connection,
    listing_id: int,
    score: int,
    verdict: str,
    reasons: list[str],
) -> None:
    conn.execute(
        """
        UPDATE listings
        SET no_broker_score = ?, broker_verdict = ?, verdict_reasons = ?
        WHERE id = ?
        """,
        (score, verdict, json.dumps(reasons), listing_id),
    )
    conn.commit()


def get_listing_by_id(conn: sqlite3.Connection, listing_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT l.*,
               s.status AS shortlist_status,
               s.updated_by AS shortlisted_by,
               (SELECT COUNT(*) FROM notes n WHERE n.listing_id = l.id) AS notes_count
        FROM listings l
        LEFT JOIN shortlist_entries s ON s.listing_id = l.id
        WHERE l.id = ?
        """,
        (listing_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_listing_dict(row)


def list_all_listings_raw(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM listings ORDER BY id ASC").fetchall()
    return [_row_to_listing_dict(r) for r in rows]


def query_listings(
    conn: sqlite3.Connection,
    locality: str | None = None,
    bhk: str | None = None,
    max_rent: int | None = None,
    max_deposit: int | None = None,
    furnishing: str | None = None,
    bachelor_friendly: bool | None = None,
    source: str | None = None,
    no_broker_only: bool = False,
    min_score: int | None = None,
    q: str | None = None,
    sort: str = "newest",
    include_brokers: bool = True,
) -> tuple[list[dict[str, Any]], int]:
    """Query listings with filters, FTS5 search, shortlist/notes join, and sorting."""
    where_clauses: list[str] = []
    params: list[Any] = []
    fts_join = ""

    safe_fts = sanitize_fts_query(q)
    if safe_fts:
        fts_join = "JOIN listings_fts ON listings_fts.rowid = l.id"
        where_clauses.append("listings_fts MATCH ?")
        params.append(safe_fts)
    elif q and q.strip():
        # Query had only punctuation/symbols with no searchable tokens
        return [], 0

    if locality and locality.strip() and locality.strip().lower() != "all":
        canonical = extract_locality(locality)
        normalized_locality = canonical if canonical != "Unknown" else locality.strip()
        where_clauses.append("LOWER(l.locality) = LOWER(?)")
        params.append(normalized_locality)

    if bhk and bhk.lower() != "all":
        where_clauses.append("LOWER(l.bhk) = LOWER(?)")
        params.append(bhk)

    if max_rent is not None:
        where_clauses.append("(l.monthly_rent_inr IS NOT NULL AND l.monthly_rent_inr <= ?)")
        params.append(max_rent)

    if max_deposit is not None:
        where_clauses.append("(l.deposit_inr IS NOT NULL AND l.deposit_inr <= ?)")
        params.append(max_deposit)

    if furnishing and furnishing.lower() != "all":
        where_clauses.append("l.furnishing = ?")
        params.append(furnishing)

    if bachelor_friendly is True:
        where_clauses.append("l.bachelor_friendly = 1")

    if source and source.lower() != "all":
        where_clauses.append("l.source = ?")
        params.append(source)

    if no_broker_only:
        where_clauses.append("l.no_broker_score >= 75")

    if min_score is not None:
        where_clauses.append("l.no_broker_score >= ?")
        params.append(min_score)

    if not include_brokers:
        where_clauses.append("l.broker_verdict != 'likely_broker'")

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    if sort == "rent_asc":
        order_sql = "ORDER BY (l.monthly_rent_inr IS NULL) ASC, l.monthly_rent_inr ASC, l.posted_at DESC"
    elif sort == "score_desc":
        order_sql = "ORDER BY l.no_broker_score DESC, l.posted_at DESC"
    else:
        order_sql = "ORDER BY l.posted_at DESC, l.id DESC"

    sql = f"""
        SELECT l.*,
               s.status AS shortlist_status,
               s.updated_by AS shortlisted_by,
               (SELECT COUNT(*) FROM notes n WHERE n.listing_id = l.id) AS notes_count
        FROM listings l
        {fts_join}
        LEFT JOIN shortlist_entries s ON s.listing_id = l.id
        {where_sql}
        {order_sql}
    """
    rows = conn.execute(sql, params).fetchall()
    items = [_row_to_listing_dict(r) for r in rows]
    return items, len(items)


def count_listings_by_phone_or_author(
    conn: sqlite3.Connection,
    phones: list[str] | set[str],
    author: str,
) -> tuple[int, int]:
    """Return (max_phone_listing_count, author_listing_count) across existing listings."""
    phone_count = 0
    for phone in phones:
        if not phone:
            continue
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM listings WHERE contact_hints LIKE ?",
            (f'%"{phone}"%',),
        ).fetchone()
        if row:
            phone_count = max(phone_count, int(row["cnt"]))

    author_count = 0
    author_norm = author.strip().lower() if author else ""
    if author_norm and author_norm not in {"manual import", "webhook push", "anonymous", "unknown"}:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM listings WHERE LOWER(author) = LOWER(?)",
            (author.strip(),),
        ).fetchone()
        if row:
            author_count = int(row["cnt"])

    return phone_count, author_count


def get_flagged_contacts_set(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT contact_value FROM flagged_contacts").fetchall()
    return {str(r["contact_value"]).lower() for r in rows}


def add_flagged_contact(
    conn: sqlite3.Connection,
    contact_value: str,
    flagged_by: str,
    reason: str | None = None,
) -> None:
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO flagged_contacts (contact_value, reason, flagged_by, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(contact_value) DO UPDATE SET
            reason = COALESCE(excluded.reason, flagged_contacts.reason),
            flagged_by = excluded.flagged_by
        """,
        (contact_value.strip().lower(), reason, flagged_by, now),
    )
    conn.commit()


def upsert_shortlist_entry(
    conn: sqlite3.Connection,
    listing_id: int,
    status: str,
    updated_by: str,
) -> dict[str, Any]:
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO shortlist_entries (listing_id, status, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(listing_id) DO UPDATE SET
            status = excluded.status,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
        """,
        (listing_id, status, updated_by, now),
    )
    conn.commit()
    return {
        "listingId": listing_id,
        "status": status,
        "updatedBy": updated_by,
        "updatedAt": now,
    }


def delete_shortlist_entry(conn: sqlite3.Connection, listing_id: int) -> bool:
    cur = conn.execute("DELETE FROM shortlist_entries WHERE listing_id = ?", (listing_id,))
    conn.commit()
    return cur.rowcount > 0


def add_note(
    conn: sqlite3.Connection,
    listing_id: int,
    author: str,
    content: str,
) -> dict[str, Any]:
    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO notes (listing_id, author, content, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (listing_id, author, content, now),
    )
    conn.commit()
    return {
        "id": int(cur.lastrowid),
        "listingId": listing_id,
        "author": author,
        "content": content,
        "createdAt": now,
    }


def get_notes_for_listing(conn: sqlite3.Connection, listing_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM notes WHERE listing_id = ? ORDER BY created_at ASC, id ASC",
        (listing_id,),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "listingId": r["listing_id"],
            "author": r["author"],
            "content": r["content"],
            "createdAt": r["created_at"],
        }
        for r in rows
    ]


def get_co_hunters(conn: sqlite3.Connection) -> dict[str, str]:
    row = conn.execute("SELECT me_name, friend_name FROM co_hunters WHERE id = 1").fetchone()
    if row is None:
        return {"meName": "Me", "friendName": "Friend"}
    return {"meName": row["me_name"], "friendName": row["friend_name"]}


def update_co_hunters(conn: sqlite3.Connection, me_name: str, friend_name: str) -> dict[str, str]:
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO co_hunters (id, me_name, friend_name, updated_at)
        VALUES (1, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            me_name = excluded.me_name,
            friend_name = excluded.friend_name,
            updated_at = excluded.updated_at
        """,
        (me_name, friend_name, now),
    )
    conn.commit()
    return {"meName": me_name, "friendName": friend_name}


def _row_to_alert_rule_dict(r: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": r["id"],
        "name": r["name"],
        "localities": json.loads(r["localities"] or "[]"),
        "bhk": json.loads(r["bhk"] or "[]"),
        "maxRentINR": r["max_rent_inr"],
        "maxDepositINR": r["max_deposit_inr"],
        "minNoBrokerScore": r["min_no_broker_score"],
        "bachelorFriendlyOnly": bool(r["bachelor_friendly_only"]),
        "furnishing": json.loads(r["furnishing"] or "[]"),
        "sources": json.loads(r["sources"] or "[]"),
        "webhookUrl": r["webhook_url"],
        "digestEnabled": bool(r["digest_enabled"]),
        "active": bool(r["active"]),
        "createdAt": r["created_at"],
        "updatedAt": r["updated_at"],
    }


def list_alert_rules(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM alert_rules ORDER BY id ASC").fetchall()
    return [_row_to_alert_rule_dict(r) for r in rows]


def get_alert_rule(conn: sqlite3.Connection, rule_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM alert_rules WHERE id = ?", (rule_id,)).fetchone()
    if row is None:
        return None
    return _row_to_alert_rule_dict(row)


def create_alert_rule(conn: sqlite3.Connection, data: dict[str, Any]) -> dict[str, Any]:
    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO alert_rules (
            name, localities, bhk, max_rent_inr, max_deposit_inr,
            min_no_broker_score, bachelor_friendly_only, furnishing,
            sources, webhook_url, digest_enabled, active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["name"],
            json.dumps(data.get("localities", [])),
            json.dumps(data.get("bhk", [])),
            data.get("maxRentINR"),
            data.get("maxDepositINR"),
            data.get("minNoBrokerScore", 70),
            1 if data.get("bachelorFriendlyOnly", False) else 0,
            json.dumps(data.get("furnishing", [])),
            json.dumps(data.get("sources", [])),
            data.get("webhookUrl"),
            1 if data.get("digestEnabled", False) else 0,
            1 if data.get("active", True) else 0,
            now,
            now,
        ),
    )
    conn.commit()
    rule = get_alert_rule(conn, int(cur.lastrowid))
    assert rule is not None
    return rule


def update_alert_rule(
    conn: sqlite3.Connection,
    rule_id: int,
    data: dict[str, Any],
) -> dict[str, Any] | None:
    existing = get_alert_rule(conn, rule_id)
    if existing is None:
        return None

    merged = {**existing, **data}
    now = utc_now_iso()
    conn.execute(
        """
        UPDATE alert_rules
        SET name = ?,
            localities = ?,
            bhk = ?,
            max_rent_inr = ?,
            max_deposit_inr = ?,
            min_no_broker_score = ?,
            bachelor_friendly_only = ?,
            furnishing = ?,
            sources = ?,
            webhook_url = ?,
            digest_enabled = ?,
            active = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            merged["name"],
            json.dumps(merged.get("localities", [])),
            json.dumps(merged.get("bhk", [])),
            merged.get("maxRentINR"),
            merged.get("maxDepositINR"),
            merged.get("minNoBrokerScore", 70),
            1 if merged.get("bachelorFriendlyOnly", False) else 0,
            json.dumps(merged.get("furnishing", [])),
            json.dumps(merged.get("sources", [])),
            merged.get("webhookUrl"),
            1 if merged.get("digestEnabled", False) else 0,
            1 if merged.get("active", True) else 0,
            now,
            rule_id,
        ),
    )
    conn.commit()
    return get_alert_rule(conn, rule_id)


def delete_alert_rule(conn: sqlite3.Connection, rule_id: int) -> bool:
    cur = conn.execute("DELETE FROM alert_rules WHERE id = ?", (rule_id,))
    conn.commit()
    return cur.rowcount > 0


def get_shortlist_entry(conn: sqlite3.Connection, listing_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT listing_id, status, updated_by, updated_at FROM shortlist_entries WHERE listing_id = ?",
        (listing_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "listingId": row["listing_id"],
        "status": row["status"],
        "updatedBy": row["updated_by"],
        "updatedAt": row["updated_at"],
    }


def query_shortlisted_listings(
    conn: sqlite3.Connection,
    status: str | None = None,
    added_by: str | None = None,
) -> list[dict[str, Any]]:
    where_clauses: list[str] = []
    params: list[Any] = []

    if status and status.lower() != "all":
        where_clauses.append("s.status = ?")
        params.append(status)

    if added_by and added_by.lower() != "all":
        where_clauses.append("LOWER(s.updated_by) = LOWER(?)")
        params.append(added_by)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    sql = f"""
        SELECT l.*,
               s.status AS shortlist_status,
               s.updated_by AS shortlisted_by,
               (SELECT COUNT(*) FROM notes n WHERE n.listing_id = l.id) AS notes_count
        FROM listings l
        INNER JOIN shortlist_entries s ON s.listing_id = l.id
        {where_sql}
        ORDER BY s.updated_at DESC, l.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_listing_dict(r) for r in rows]


def _row_to_notification_dict(r: sqlite3.Row) -> dict[str, Any]:
    keys = r.keys()
    return {
        "id": r["id"],
        "ruleId": r["rule_id"],
        "ruleName": r["rule_name"] if "rule_name" in keys else None,
        "listingId": r["listing_id"],
        "listingTitle": r["listing_title"] if "listing_title" in keys else None,
        "locality": r["locality"] if "locality" in keys else None,
        "monthlyRentINR": r["monthly_rent_inr"] if "monthly_rent_inr" in keys else None,
        "noBrokerScore": r["no_broker_score"] if "no_broker_score" in keys else None,
        "message": r["message"],
        "isRead": bool(r["is_read"]),
        "createdAt": r["created_at"],
    }


def insert_notification(
    conn: sqlite3.Connection,
    rule_id: int,
    listing_id: int,
    message: str,
) -> tuple[dict[str, Any] | None, bool]:
    """Idempotently insert a notification for (rule_id, listing_id). Returns (notification_dict, created)."""
    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO notifications (rule_id, listing_id, message, is_read, created_at)
        VALUES (?, ?, ?, 0, ?)
        """,
        (rule_id, listing_id, message, now),
    )
    conn.commit()
    created = cur.rowcount > 0
    row = conn.execute(
        """
        SELECT n.*,
               r.name AS rule_name,
               l.title AS listing_title,
               l.locality AS locality,
               l.monthly_rent_inr AS monthly_rent_inr,
               l.no_broker_score AS no_broker_score
        FROM notifications n
        LEFT JOIN alert_rules r ON r.id = n.rule_id
        LEFT JOIN listings l ON l.id = n.listing_id
        WHERE n.rule_id = ? AND n.listing_id = ?
        """,
        (rule_id, listing_id),
    ).fetchone()
    if row is None:
        return None, False
    return _row_to_notification_dict(row), created


def list_notifications(
    conn: sqlite3.Connection,
    unread_only: bool = False,
) -> tuple[list[dict[str, Any]], int]:
    where_sql = "WHERE n.is_read = 0" if unread_only else ""
    rows = conn.execute(
        f"""
        SELECT n.*,
               r.name AS rule_name,
               l.title AS listing_title,
               l.locality AS locality,
               l.monthly_rent_inr AS monthly_rent_inr,
               l.no_broker_score AS no_broker_score
        FROM notifications n
        LEFT JOIN alert_rules r ON r.id = n.rule_id
        LEFT JOIN listings l ON l.id = n.listing_id
        {where_sql}
        ORDER BY n.created_at DESC, n.id DESC
        """
    ).fetchall()
    unread_row = conn.execute("SELECT COUNT(*) AS cnt FROM notifications WHERE is_read = 0").fetchone()
    unread_count = int(unread_row["cnt"]) if unread_row else 0
    return [_row_to_notification_dict(r) for r in rows], unread_count


def mark_notification_read(conn: sqlite3.Connection, notification_id: int) -> dict[str, Any] | None:
    cur = conn.execute(
        "UPDATE notifications SET is_read = 1 WHERE id = ?",
        (notification_id,),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    row = conn.execute(
        """
        SELECT n.*,
               r.name AS rule_name,
               l.title AS listing_title,
               l.locality AS locality,
               l.monthly_rent_inr AS monthly_rent_inr,
               l.no_broker_score AS no_broker_score
        FROM notifications n
        LEFT JOIN alert_rules r ON r.id = n.rule_id
        LEFT JOIN listings l ON l.id = n.listing_id
        WHERE n.id = ?
        """,
        (notification_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_notification_dict(row)


def mark_all_notifications_read(conn: sqlite3.Connection) -> int:
    cur = conn.execute("UPDATE notifications SET is_read = 1 WHERE is_read = 0")
    conn.commit()
    return int(cur.rowcount)


def insert_delivery_log(
    conn: sqlite3.Connection,
    notification_id: int | None,
    rule_id: int | None,
    channel: str,
    status: str,
    target: str | None = None,
    detail: str | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO delivery_logs (notification_id, rule_id, channel, status, target, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (notification_id, rule_id, channel, status, target, detail, now),
    )
    conn.commit()
    return {
        "id": int(cur.lastrowid),
        "notificationId": notification_id,
        "ruleId": rule_id,
        "channel": channel,
        "status": status,
        "target": target,
        "detail": detail,
        "createdAt": now,
    }


def list_delivery_logs(conn: sqlite3.Connection, limit: int = 100) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM delivery_logs ORDER BY created_at DESC, id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "notificationId": r["notification_id"],
            "ruleId": r["rule_id"],
            "channel": r["channel"],
            "status": r["status"],
            "target": r["target"],
            "detail": r["detail"],
            "createdAt": r["created_at"],
        }
        for r in rows
    ]


def record_ingest_run(
    conn: sqlite3.Connection,
    source: str,
    mode: str,
    posts_fetched: int,
    new_listings: int,
    duplicates_merged: int,
    last_error: str | None,
    started_at: str,
    finished_at: str,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO ingest_runs (
            source, mode, posts_fetched, new_listings, duplicates_merged,
            last_error, started_at, finished_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            source,
            mode,
            posts_fetched,
            new_listings,
            duplicates_merged,
            last_error,
            started_at,
            finished_at,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_latest_source_statuses(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    canonical_sources = ["reddit", "twitter", "facebook"]
    extra_rows = conn.execute("SELECT DISTINCT source FROM ingest_runs").fetchall()
    seen = list(canonical_sources)
    for r in extra_rows:
        if r["source"] not in seen:
            seen.append(r["source"])

    statuses: list[dict[str, Any]] = []
    for src in seen:
        row = conn.execute(
            "SELECT * FROM ingest_runs WHERE source = ? ORDER BY id DESC LIMIT 1",
            (src,),
        ).fetchone()
        if row is None:
            statuses.append(
                {
                    "source": src,
                    "mode": "fallback_replay",
                    "lastSyncedAt": None,
                    "lastError": None,
                    "postsFetched": 0,
                }
            )
        else:
            statuses.append(
                {
                    "source": row["source"],
                    "mode": row["mode"],
                    "lastSyncedAt": row["finished_at"],
                    "lastError": row["last_error"],
                    "postsFetched": int(row["posts_fetched"]),
                }
            )
    return statuses


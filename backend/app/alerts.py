"""Alert rule matcher, idempotent notification generator, and multi-channel delivery logger."""

from __future__ import annotations

import sqlite3
from typing import Any

import httpx

from app.db import insert_delivery_log, insert_notification, list_alert_rules
from app.parser import extract_locality


def _normalize_locality(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return ""
    canonical = extract_locality(raw)
    if canonical != "Unknown":
        return canonical.lower()
    return raw.lower()


def matches_rule(listing: dict[str, Any], rule: dict[str, Any]) -> bool:
    """Return True if an active alert rule matches the given listing."""
    if not rule.get("active", True):
        return False

    rule_localities = [loc for loc in (rule.get("localities") or []) if str(loc).strip()]
    if rule_localities:
        listing_loc = _normalize_locality(str(listing.get("locality", "")))
        allowed_locs = {_normalize_locality(str(loc)) for loc in rule_localities}
        if not listing_loc or listing_loc not in allowed_locs:
            return False

    rule_bhks = [b for b in (rule.get("bhk") or []) if str(b).strip()]
    if rule_bhks:
        listing_bhk = str(listing.get("bhk", "")).strip().lower()
        allowed_bhks = {str(b).strip().lower() for b in rule_bhks}
        if listing_bhk not in allowed_bhks:
            return False

    max_rent = rule.get("maxRentINR")
    if max_rent is not None:
        rent = listing.get("monthlyRentINR")
        if rent is None or int(rent) > int(max_rent):
            return False

    max_deposit = rule.get("maxDepositINR")
    if max_deposit is not None:
        deposit = listing.get("depositINR")
        if deposit is None or int(deposit) > int(max_deposit):
            return False

    min_score = rule.get("minNoBrokerScore", 0)
    if min_score is not None:
        score = int(listing.get("noBrokerScore", 0))
        if score < int(min_score):
            return False

    if rule.get("bachelorFriendlyOnly", False):
        if not bool(listing.get("bachelorFriendly", True)):
            return False

    rule_furnishing = [f for f in (rule.get("furnishing") or []) if str(f).strip()]
    if rule_furnishing:
        listing_furn = str(listing.get("furnishing", "unknown")).strip().lower()
        allowed_furn = {str(f).strip().lower() for f in rule_furnishing}
        if listing_furn not in allowed_furn:
            return False

    rule_sources = [s for s in (rule.get("sources") or []) if str(s).strip()]
    if rule_sources:
        listing_src = str(listing.get("source", "")).strip().lower()
        allowed_srcs = {str(s).strip().lower() for s in rule_sources}
        if listing_src not in allowed_srcs:
            return False

    return True


async def _send_webhook(
    webhook_url: str,
    payload: dict[str, Any],
    http_client: httpx.AsyncClient | None = None,
) -> tuple[str, str]:
    """Send an async webhook POST and return (status, detail) without raising."""
    try:
        if http_client is not None:
            resp = await http_client.post(webhook_url, json=payload)
        else:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(webhook_url, json=payload)
        if 200 <= resp.status_code < 300:
            return "delivered", f"HTTP {resp.status_code}"
        return "failed", f"HTTP {resp.status_code}"
    except Exception as exc:
        return "failed", str(exc)


async def evaluate_alerts_for_listing(
    conn: sqlite3.Connection,
    listing: dict[str, Any],
    http_client: httpx.AsyncClient | None = None,
) -> int:
    """Evaluate all alert rules against listing, create idempotent notifications, and log deliveries."""
    rules = list_alert_rules(conn)
    created_count = 0

    for rule in rules:
        if not matches_rule(listing, rule):
            continue

        rent_part = (
            f", ₹{listing['monthlyRentINR']:,}/mo"
            if listing.get("monthlyRentINR") is not None
            else ""
        )
        message = (
            f"[{rule['name']}] {listing.get('title', 'Flat Listing')} "
            f"({listing.get('locality', 'Unknown')}{rent_part}, "
            f"No-Broker Score {listing.get('noBrokerScore', 0)}/100)"
        )
        notif, created = insert_notification(conn, int(rule["id"]), int(listing["id"]), message)
        if not created or notif is None:
            continue

        created_count += 1
        notif_id = int(notif["id"])
        rule_id = int(rule["id"])

        insert_delivery_log(
            conn,
            notification_id=notif_id,
            rule_id=rule_id,
            channel="in_app",
            status="delivered",
            target="in_app",
            detail=message,
        )

        webhook_url = rule.get("webhookUrl")
        if webhook_url:
            payload = {
                "event": "listing_match",
                "rule": {"id": rule_id, "name": rule["name"]},
                "listing": {
                    "id": listing["id"],
                    "title": listing.get("title"),
                    "locality": listing.get("locality"),
                    "bhk": listing.get("bhk"),
                    "monthlyRentINR": listing.get("monthlyRentINR"),
                    "noBrokerScore": listing.get("noBrokerScore"),
                    "source": listing.get("source"),
                    "sourceUrl": listing.get("sourceUrl"),
                },
                "notification": notif,
            }
            wh_status, wh_detail = await _send_webhook(webhook_url, payload, http_client=http_client)
            insert_delivery_log(
                conn,
                notification_id=notif_id,
                rule_id=rule_id,
                channel="webhook",
                status=wh_status,
                target=webhook_url,
                detail=wh_detail,
            )

        if rule.get("digestEnabled"):
            insert_delivery_log(
                conn,
                notification_id=notif_id,
                rule_id=rule_id,
                channel="digest",
                status="queued",
                target="email_digest",
                detail=f"Queued for digest: {listing.get('title', 'Flat Listing')}",
            )

    return created_count

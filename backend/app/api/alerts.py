"""Alert rules CRUD, notifications feed, and delivery log API routes."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_db
from app.db import (
    create_alert_rule,
    delete_alert_rule,
    list_alert_rules,
    list_delivery_logs,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    update_alert_rule,
)
from app.models import (
    AlertRuleIn,
    AlertRuleOut,
    AlertRuleUpdate,
    DeliveryLogOut,
    NotificationOut,
    NotificationsListOut,
)

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[AlertRuleOut])
def get_alerts(conn: sqlite3.Connection = Depends(get_db)) -> list[AlertRuleOut]:
    return [AlertRuleOut(**r) for r in list_alert_rules(conn)]


@router.post("/alerts", response_model=AlertRuleOut, status_code=201)
def post_alert(
    body: AlertRuleIn,
    conn: sqlite3.Connection = Depends(get_db),
) -> AlertRuleOut:
    created = create_alert_rule(conn, body.model_dump())
    return AlertRuleOut(**created)


@router.patch("/alerts/{rule_id}", response_model=AlertRuleOut)
def patch_alert(
    rule_id: int,
    body: AlertRuleUpdate,
    conn: sqlite3.Connection = Depends(get_db),
) -> AlertRuleOut:
    updated = update_alert_rule(conn, rule_id, body.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    return AlertRuleOut(**updated)


@router.delete("/alerts/{rule_id}")
def remove_alert(
    rule_id: int,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, bool]:
    deleted = delete_alert_rule(conn, rule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    return {"deleted": True}


@router.get("/notifications", response_model=NotificationsListOut)
def get_notifications(
    unreadOnly: bool = False,
    conn: sqlite3.Connection = Depends(get_db),
) -> NotificationsListOut:
    items, unread_count = list_notifications(conn, unread_only=unreadOnly)
    return NotificationsListOut(items=items, unreadCount=unread_count)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def read_notification(
    notification_id: int,
    conn: sqlite3.Connection = Depends(get_db),
) -> NotificationOut:
    updated = mark_notification_read(conn, notification_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return NotificationOut(**updated)


@router.post("/notifications/read-all")
def read_all_notifications(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, int]:
    updated = mark_all_notifications_read(conn)
    return {"updated": updated}


@router.get("/notifications/delivery-log", response_model=list[DeliveryLogOut])
def get_delivery_log(
    limit: int = 100,
    conn: sqlite3.Connection = Depends(get_db),
) -> list[DeliveryLogOut]:
    return [DeliveryLogOut(**row) for row in list_delivery_logs(conn, limit=limit)]

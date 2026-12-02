import { useCallback, useEffect, useState } from 'react';
import {
  fetchNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from '../api';
import type { NotificationOut } from '../types';
import { formatINR, formatRelativeDate } from '../utils/format';

interface NotificationDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onOpenListing: (listingId: number) => void;
  onUnreadCountChange: (count: number) => void;
}

export function NotificationDrawer({
  isOpen,
  onClose,
  onOpenListing,
  onUnreadCountChange,
}: NotificationDrawerProps) {
  const [items, setItems] = useState<NotificationOut[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [busyAll, setBusyAll] = useState(false);

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchNotifications(false);
      setItems(res.items);
      setUnreadCount(res.unreadCount);
      onUnreadCountChange(res.unreadCount);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to load notifications.',
      );
    } finally {
      setLoading(false);
    }
  }, [onUnreadCountChange]);

  useEffect(() => {
    if (isOpen) {
      void loadNotifications();
    }
  }, [isOpen, loadNotifications]);

  if (!isOpen) {
    return null;
  }

  const handleMarkRead = async (id: number) => {
    setBusyId(id);
    setError(null);
    try {
      const updated = await markNotificationRead(id);
      setItems((prev) => {
        const next = prev.map((item) => (item.id === id ? updated : item));
        const nextUnread = next.filter((item) => !item.isRead).length;
        setUnreadCount(nextUnread);
        onUnreadCountChange(nextUnread);
        return next;
      });
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to mark notification read.',
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleMarkAllRead = async () => {
    setBusyAll(true);
    setError(null);
    try {
      await markAllNotificationsRead();
      setItems((prev) => prev.map((item) => ({ ...item, isRead: true })));
      setUnreadCount(0);
      onUnreadCountChange(0);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to mark all notifications read.',
      );
    } finally {
      setBusyAll(false);
    }
  };

  const handleOpenListing = async (notification: NotificationOut) => {
    if (!notification.isRead) {
      try {
        const updated = await markNotificationRead(notification.id);
        setItems((prev) => {
          const next = prev.map((item) =>
            item.id === notification.id ? updated : item,
          );
          const nextUnread = next.filter((item) => !item.isRead).length;
          setUnreadCount(nextUnread);
          onUnreadCountChange(nextUnread);
          return next;
        });
      } catch {
        // still open the listing even if mark-read fails
      }
    }
    onClose();
    onOpenListing(notification.listingId);
  };

  return (
    <div
      className="backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <aside
        id="notification-drawer"
        className="drawer-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="notification-drawer-title"
      >
        <div className="drawer-header">
          <div>
            <h2 id="notification-drawer-title" className="drawer-title">
              Notifications
            </h2>
            <p className="notif-drawer-sub">
              <span className="mono-num">{unreadCount}</span> unread alert
              {unreadCount === 1 ? '' : 's'}
            </p>
          </div>
          <div className="notif-header-actions">
            <button
              id="notifications-mark-all-read-btn"
              type="button"
              className="btn btn-sm"
              disabled={busyAll || unreadCount === 0}
              onClick={() => void handleMarkAllRead()}
            >
              {busyAll ? 'Marking…' : 'Mark All Read'}
            </button>
            <button
              id="notification-drawer-close-btn"
              type="button"
              className="btn btn-sm"
              onClick={onClose}
              aria-label="Close notifications"
            >
              Close
            </button>
          </div>
        </div>

        <div className="drawer-body">
          {loading && <p className="card-snippet">Loading notifications…</p>}
          {error && <div className="error-banner">{error}</div>}

          {!loading && items.length === 0 ? (
            <div className="empty-state">
              <h2>No notifications yet</h2>
              <p>
                New direct-owner matches from social syncs or manual imports will
                appear here.
              </p>
            </div>
          ) : (
            <div className="notif-list">
              {items.map((n) => (
                <article
                  key={n.id}
                  id={`notification-item-${n.id}`}
                  className={`notif-item ${n.isRead ? 'is-read' : 'is-unread'}`}
                >
                  <div className="notif-item-top">
                    <span className="notif-rule-tag">
                      {n.ruleName ?? `Rule #${n.ruleId}`}
                    </span>
                    <span className="card-timestamp mono-num">
                      {formatRelativeDate(n.createdAt)}
                    </span>
                  </div>

                  <p className="notif-message">{n.message}</p>

                  <div className="notif-meta-row">
                    {n.locality && <span>{n.locality}</span>}
                    {n.monthlyRentINR !== null && (
                      <span className="mono-num">{formatINR(n.monthlyRentINR)}/mo</span>
                    )}
                    {n.noBrokerScore !== null && (
                      <span className="mono-num">Score {n.noBrokerScore}/100</span>
                    )}
                  </div>

                  <div className="notif-item-actions">
                    <button
                      id={`notification-open-listing-btn-${n.id}`}
                      type="button"
                      className="btn btn-sm btn-primary"
                      onClick={() => void handleOpenListing(n)}
                    >
                      Open Listing
                    </button>
                    {!n.isRead && (
                      <button
                        id={`notification-mark-read-btn-${n.id}`}
                        type="button"
                        className="btn btn-sm"
                        disabled={busyId === n.id}
                        onClick={() => void handleMarkRead(n.id)}
                      >
                        {busyId === n.id ? 'Saving…' : 'Mark Read'}
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}

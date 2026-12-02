import type { CoHuntersOut, SourceStatusOut } from '../types';
import { formatRelativeDate, formatSourceLabel } from '../utils/format';

export type ActiveTab = 'discover' | 'shortlist' | 'alerts';

interface HeaderProps {
  activeTab: ActiveTab;
  onTabChange: (tab: ActiveTab) => void;
  coHunters: CoHuntersOut;
  activeHunter: string;
  onHunterChange: (hunter: string) => void;
  isSyncing: boolean;
  onSync: () => void;
  sourceStatuses: SourceStatusOut[];
  unreadCount: number;
  onBellClick: () => void;
}

function formatModeLabel(mode: SourceStatusOut['mode']): string {
  switch (mode) {
    case 'live':
      return 'live';
    case 'fallback_replay':
      return 'fallback_replay';
    case 'manual_only':
      return 'manual_only';
  }
}

export function Header({
  activeTab,
  onTabChange,
  coHunters,
  activeHunter,
  onHunterChange,
  isSyncing,
  onSync,
  sourceStatuses,
  unreadCount,
  onBellClick,
}: HeaderProps) {
  const orderedSources = ['facebook', 'twitter', 'reddit', 'telegram'].map((key) => {
    const found = sourceStatuses.find((s) => s.source === key);
    return (
      found ?? {
        source: key,
        mode: 'fallback_replay' as const,
        lastSyncedAt: null,
        lastError: null,
        postsFetched: 0,
      }
    );
  });

  return (
    <header className="site-header">
      <div className="header-inner">
        <div className="brand-group">
          <span className="brand-mark" aria-hidden="true">
            NP
          </span>
          <div className="brand-text">
            <span className="brand-name">NestPulse Bangalore</span>
            <span className="brand-sub">Kadubeesanahalli · No-Broker Feed</span>
          </div>
        </div>

        <nav className="main-nav" aria-label="Primary">
          <button
            id="nav-tab-discover"
            type="button"
            className={`nav-tab ${activeTab === 'discover' ? 'is-active' : ''}`}
            onClick={() => onTabChange('discover')}
          >
            Discover
          </button>
          <button
            id="nav-tab-shortlist"
            type="button"
            className={`nav-tab ${activeTab === 'shortlist' ? 'is-active' : ''}`}
            onClick={() => onTabChange('shortlist')}
          >
            Shortlist
          </button>
          <button
            id="nav-tab-alerts"
            type="button"
            className={`nav-tab ${activeTab === 'alerts' ? 'is-active' : ''}`}
            onClick={() => onTabChange('alerts')}
          >
            Alerts
          </button>
        </nav>

        <div className="header-actions">
          <div className="cohunter-control">
            <span>Acting as</span>
            <div
              id="co-hunter-switcher"
              className="cohunter-switcher"
              role="group"
              aria-label="Acting as co-hunter"
            >
              <button
                id="co-hunter-me-btn"
                type="button"
                className={`cohunter-btn ${activeHunter === coHunters.meName ? 'is-active' : ''}`}
                aria-pressed={activeHunter === coHunters.meName}
                onClick={() => onHunterChange(coHunters.meName)}
              >
                {coHunters.meName}
              </button>
              <button
                id="co-hunter-friend-btn"
                type="button"
                className={`cohunter-btn ${activeHunter === coHunters.friendName ? 'is-active' : ''}`}
                aria-pressed={activeHunter === coHunters.friendName}
                onClick={() => onHunterChange(coHunters.friendName)}
              >
                {coHunters.friendName}
              </button>
            </div>
          </div>

          <button
            id="sync-sources-btn"
            type="button"
            className="btn"
            onClick={onSync}
            disabled={isSyncing}
          >
            {isSyncing ? 'Syncing…' : 'Sync Sources'}
          </button>

          <button
            id="notification-bell-btn"
            type="button"
            className="btn bell-btn"
            onClick={onBellClick}
            aria-label={`Notifications (${unreadCount} unread)`}
          >
            <span aria-hidden="true">Alerts</span>
            <span className="bell-badge">{unreadCount}</span>
          </button>
        </div>
      </div>

      <div id="sync-status-strip" className="sync-status-strip" aria-label="Source adapter status">
        <div className="sync-status-inner">
          <span className="sync-strip-label">Sources:</span>
          {orderedSources.map((src) => (
            <span
              key={src.source}
              id={`sync-source-${src.source}`}
              className={`sync-source-chip ${src.lastError ? 'has-error' : ''}`}
              title={src.lastError ?? undefined}
            >
              <strong>{formatSourceLabel(src.source)}</strong>
              <span className="sync-mode-tag">{formatModeLabel(src.mode)}</span>
              <span className="sync-time-tag mono-num">
                {src.lastSyncedAt ? formatRelativeDate(src.lastSyncedAt) : 'not synced'}
              </span>
              {src.lastError && <span className="sync-error-tag">· {src.lastError}</span>}
            </span>
          ))}
        </div>
      </div>
    </header>
  );
}

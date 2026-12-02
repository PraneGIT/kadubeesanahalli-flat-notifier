import { useCallback, useEffect, useState } from 'react';
import {
  fetchCoHunters,
  fetchListings,
  fetchNotifications,
  fetchSourcesStatus,
  syncSources,
  upsertShortlist,
} from './api';
import { AlertsView } from './components/AlertsView';
import {
  ALL_LISTINGS_FILTER,
  DEFAULT_DISCOVER_FILTER,
  FilterBar,
  KADUBEESANAHALLI_PRESET,
  type FilterState,
} from './components/FilterBar';
import { Header, type ActiveTab } from './components/Header';
import { ListingCard } from './components/ListingCard';
import { ListingDrawer } from './components/ListingDrawer';
import { ManualImportModal } from './components/ManualImportModal';
import { NotificationDrawer } from './components/NotificationDrawer';
import { ShortlistView } from './components/ShortlistView';
import type { CoHuntersOut, ListingOut, SourceStatusOut } from './types';
import { formatVerdictLabel } from './utils/format';

function fireBrowserNotification(title: string, body: string) {
  if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
    try {
      new Notification(title, { body });
    } catch {
      // ignore in restricted browser contexts
    }
  }
}

function toQueryParams(filters: FilterState) {
  const parsedRent = Number(filters.maxRent);
  const parsedDeposit = Number(filters.maxDeposit);

  return {
    locality: filters.locality !== 'All' ? filters.locality : undefined,
    bhk: filters.bhk !== 'All' ? filters.bhk : undefined,
    maxRent:
      filters.maxRent.trim() !== '' && Number.isFinite(parsedRent) && parsedRent > 0
        ? parsedRent
        : undefined,
    maxDeposit:
      filters.maxDeposit.trim() !== '' &&
      Number.isFinite(parsedDeposit) &&
      parsedDeposit > 0
        ? parsedDeposit
        : undefined,
    furnishing: filters.furnishing !== 'All' ? filters.furnishing : undefined,
    bachelorFriendly: filters.bachelorFriendly ? true : undefined,
    source: filters.source !== 'All' ? filters.source : undefined,
    noBrokerOnly: filters.noBrokerOnly,
    includeBrokers: filters.includeBrokers,
    q: filters.q.trim() || undefined,
    sort: filters.sort,
  };
}

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('discover');
  const [filters, setFilters] = useState<FilterState>(DEFAULT_DISCOVER_FILTER);
  const [listings, setListings] = useState<ListingOut[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [coHunters, setCoHunters] = useState<CoHuntersOut>({
    meName: 'Me',
    friendName: 'Friend',
  });
  const [activeHunter, setActiveHunter] = useState('Me');
  const [unreadCount, setUnreadCount] = useState(0);

  const [isSyncing, setIsSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [importMessage, setImportMessage] = useState<string | null>(null);
  const [sourceStatuses, setSourceStatuses] = useState<SourceStatusOut[]>([]);

  const [selectedListingId, setSelectedListingId] = useState<number | null>(null);
  const [isImportOpen, setIsImportOpen] = useState(false);
  const [isNotifOpen, setIsNotifOpen] = useState(false);
  const [busyShortlistId, setBusyShortlistId] = useState<number | null>(null);
  const [shortlistRefreshKey, setShortlistRefreshKey] = useState(0);

  const loadListings = useCallback(async (currentFilters: FilterState) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchListings(toQueryParams(currentFilters));
      setListings(data.items);
      setTotalCount(data.total);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Unable to load listings from server.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHeaderMeta = useCallback(async () => {
    try {
      const [hunters, notifRes, statuses] = await Promise.all([
        fetchCoHunters(),
        fetchNotifications(true),
        fetchSourcesStatus(),
      ]);
      setCoHunters(hunters);
      setActiveHunter((prev) =>
        prev === hunters.friendName ? hunters.friendName : hunters.meName,
      );
      setUnreadCount(notifRes.unreadCount);
      setSourceStatuses(statuses);
    } catch {
      // keep safe defaults if metadata call fails
    }
  }, []);

  useEffect(() => {
    void loadHeaderMeta();
  }, [loadHeaderMeta]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadListings(filters);
    }, 120);
    return () => window.clearTimeout(timer);
  }, [filters, loadListings]);

  const handleSync = async () => {
    setIsSyncing(true);
    setSyncMessage(null);
    setError(null);
    try {
      const result = await syncSources();
      setSourceStatuses(result.sourceStatuses);
      setSyncMessage(
        `Synced social sources: ${result.newListings} new, ${result.duplicatesMerged} merged, ${result.notificationsCreated} alerts.`,
      );
      if (result.notificationsCreated > 0) {
        fireBrowserNotification(
          'NestPulse Bangalore — New Flat Alerts',
          `${result.notificationsCreated} new matching listing alert${result.notificationsCreated === 1 ? '' : 's'} created.`,
        );
      }
      await Promise.all([loadListings(filters), loadHeaderMeta()]);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Source sync failed.');
    } finally {
      setIsSyncing(false);
    }
  };

  const handleQuickShortlist = async (listing: ListingOut) => {
    setBusyShortlistId(listing.id);
    setError(null);
    try {
      const nextStatus = listing.shortlistStatus ?? 'Interested';
      const entry = await upsertShortlist(listing.id, {
        status: nextStatus,
        updatedBy: activeHunter,
      });
      setListings((prev) =>
        prev.map((item) =>
          item.id === listing.id
            ? {
                ...item,
                shortlistStatus: entry.status,
                shortlistedBy: entry.updatedBy,
              }
            : item,
        ),
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to save shortlist.');
    } finally {
      setBusyShortlistId(null);
    }
  };

  const handleListingUpdated = (updated: ListingOut) => {
    setListings((prev) =>
      prev.map((item) => (item.id === updated.id ? { ...item, ...updated } : item)),
    );
    setShortlistRefreshKey((k) => k + 1);
  };

  const handleCoHuntersUpdated = (next: CoHuntersOut) => {
    setActiveHunter((prev) =>
      prev === coHunters.friendName ? next.friendName : next.meName,
    );
    setCoHunters(next);
  };

  return (
    <div className="app-shell">
      <Header
        activeTab={activeTab}
        onTabChange={(tab) => {
          setActiveTab(tab);
          setSelectedListingId(null);
        }}
        coHunters={coHunters}
        activeHunter={activeHunter}
        onHunterChange={setActiveHunter}
        isSyncing={isSyncing}
        onSync={() => void handleSync()}
        sourceStatuses={sourceStatuses}
        unreadCount={unreadCount}
        onBellClick={() => setIsNotifOpen(true)}
      />

      <main className="page-main">
        <div className="page-intro">
          <div>
            <h1 id="page-title" className="page-title">
              {activeTab === 'discover' && 'Kadubeesanahalli 2BHK No-Broker Feed'}
              {activeTab === 'shortlist' && 'Shared Co-Hunter Shortlist'}
              {activeTab === 'alerts' && 'Alert Rules & Notifications'}
            </h1>
            <p className="page-subtitle">
              {activeTab === 'discover' &&
                'Direct-owner flats aggregated from Facebook, Twitter/X, and Reddit with explainable broker filtering.'}
              {activeTab === 'shortlist' &&
                `Track Interested, Contacted, Visited, and Rejected flats together as ${coHunters.meName} & ${coHunters.friendName}.`}
              {activeTab === 'alerts' &&
                'Real-time rule matching and unread alerts for new Kadubeesanahalli listings.'}
            </p>
          </div>
        </div>

        {syncMessage && (
          <div className="sync-feedback-banner" role="status">
            <span>{syncMessage}</span>
            <button
              id="sync-feedback-dismiss-btn"
              type="button"
              className="btn btn-sm"
              onClick={() => setSyncMessage(null)}
            >
              Dismiss
            </button>
          </div>
        )}

        {importMessage && (
          <div id="import-feedback-banner" className="sync-feedback-banner" role="status">
            <span>{importMessage}</span>
            <button
              id="import-feedback-dismiss-btn"
              type="button"
              className="btn btn-sm"
              onClick={() => setImportMessage(null)}
            >
              Dismiss
            </button>
          </div>
        )}

        {error && <div className="error-banner">{error}</div>}

        {activeTab === 'discover' && (
          <>
            <FilterBar
              filters={filters}
              totalCount={totalCount}
              isLoading={loading}
              onChange={setFilters}
              onApplyPreset={() => setFilters(KADUBEESANAHALLI_PRESET)}
              onReset={() => setFilters(ALL_LISTINGS_FILTER)}
              onOpenManualImport={() => setIsImportOpen(true)}
            />

            {!loading && listings.length === 0 ? (
              <div className="empty-state">
                <h2>No listings match these filters</h2>
                <p>
                  Try broadening your locality, increasing the max rent, or resetting
                  all filters to inspect all aggregated social posts.
                </p>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setFilters(ALL_LISTINGS_FILTER)}
                >
                  Show All Listings
                </button>
              </div>
            ) : (
              <section className="listings-grid" aria-label="Matched flat listings">
                {listings.map((listing) => (
                  <ListingCard
                    key={listing.id}
                    listing={listing}
                    isShortlistBusy={busyShortlistId === listing.id}
                    onSelect={setSelectedListingId}
                    onQuickShortlist={(item) => void handleQuickShortlist(item)}
                  />
                ))}
              </section>
            )}
          </>
        )}

        {activeTab === 'shortlist' && (
          <ShortlistView
            coHunters={coHunters}
            activeHunter={activeHunter}
            refreshTrigger={shortlistRefreshKey}
            onCoHuntersUpdated={handleCoHuntersUpdated}
            onSelectListing={setSelectedListingId}
            onListingUpdated={handleListingUpdated}
          />
        )}

        {activeTab === 'alerts' && <AlertsView />}
      </main>

      <ListingDrawer
        listingId={selectedListingId}
        activeHunter={activeHunter}
        onClose={() => setSelectedListingId(null)}
        onListingUpdated={handleListingUpdated}
      />

      <NotificationDrawer
        isOpen={isNotifOpen}
        onClose={() => setIsNotifOpen(false)}
        onOpenListing={(id) => setSelectedListingId(id)}
        onUnreadCountChange={setUnreadCount}
      />

      <ManualImportModal
        isOpen={isImportOpen}
        onClose={() => setIsImportOpen(false)}
        onImported={(res) => {
          const verdictText = formatVerdictLabel(res.listing.brokerVerdict);
          setImportMessage(
            `${res.isDuplicate ? 'Merged duplicate listing' : 'Imported new listing'}: ${res.listing.title} (${res.listing.locality}) · Score ${res.listing.noBrokerScore} (${verdictText})`,
          );
          if (res.notificationsCreated > 0) {
            fireBrowserNotification(
              'NestPulse Bangalore — Imported Flat Matched Alert',
              `${res.listing.title} (${res.listing.locality}) triggered ${res.notificationsCreated} alert${res.notificationsCreated === 1 ? '' : 's'}.`,
            );
          }
          void loadListings(filters);
          void loadHeaderMeta();
        }}
        onViewListing={(id) => setSelectedListingId(id)}
      />
    </div>
  );
}

export default App;

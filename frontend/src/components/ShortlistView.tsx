import { useCallback, useEffect, useState, type FormEvent } from 'react';
import {
  fetchShortlist,
  removeShortlist,
  updateCoHunters,
  upsertShortlist,
} from '../api';
import type { CoHuntersOut, ListingOut, ShortlistStatus } from '../types';
import {
  formatFurnishingLabel,
  formatINR,
  formatRelativeDate,
  formatSourceLabel,
  formatVerdictLabel,
} from '../utils/format';

interface ShortlistViewProps {
  coHunters: CoHuntersOut;
  activeHunter: string;
  refreshTrigger: number;
  onCoHuntersUpdated: (next: CoHuntersOut) => void;
  onSelectListing: (id: number) => void;
  onListingUpdated: (updated: ListingOut) => void;
}

const STATUS_TABS: Array<'all' | ShortlistStatus> = [
  'all',
  'Interested',
  'Contacted',
  'Visited',
  'Rejected',
];

const SHORTLIST_STATUSES: ShortlistStatus[] = [
  'Interested',
  'Contacted',
  'Visited',
  'Rejected',
];

export function ShortlistView({
  coHunters,
  activeHunter,
  refreshTrigger,
  onCoHuntersUpdated,
  onSelectListing,
  onListingUpdated,
}: ShortlistViewProps) {
  const [statusFilter, setStatusFilter] = useState<'all' | ShortlistStatus>('all');
  const [contributorFilter, setContributorFilter] = useState<string>('all');
  const [items, setItems] = useState<ListingOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const [meInput, setMeInput] = useState(coHunters.meName);
  const [friendInput, setFriendInput] = useState(coHunters.friendName);
  const [savingNames, setSavingNames] = useState(false);
  const [namesSavedMsg, setNamesSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    setMeInput(coHunters.meName);
    setFriendInput(coHunters.friendName);
  }, [coHunters]);

  const loadShortlist = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchShortlist({
        status: statusFilter === 'all' ? undefined : statusFilter,
        addedBy: contributorFilter === 'all' ? undefined : contributorFilter,
      });
      setItems(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load shortlist.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, contributorFilter]);

  useEffect(() => {
    void loadShortlist();
  }, [loadShortlist, refreshTrigger]);

  const handleStatusChange = async (
    listing: ListingOut,
    nextStatus: ShortlistStatus,
  ) => {
    setBusyId(listing.id);
    setError(null);
    try {
      const entry = await upsertShortlist(listing.id, {
        status: nextStatus,
        updatedBy: activeHunter,
      });
      const updatedListing: ListingOut = {
        ...listing,
        shortlistStatus: entry.status,
        shortlistedBy: entry.updatedBy,
      };
      onListingUpdated(updatedListing);
      if (statusFilter !== 'all' && statusFilter !== entry.status) {
        setItems((prev) => prev.filter((item) => item.id !== listing.id));
      } else {
        setItems((prev) =>
          prev.map((item) => (item.id === listing.id ? updatedListing : item)),
        );
      }
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to update shortlist status.',
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleRemove = async (listing: ListingOut) => {
    setBusyId(listing.id);
    setError(null);
    try {
      await removeShortlist(listing.id);
      setItems((prev) => prev.filter((item) => item.id !== listing.id));
      onListingUpdated({
        ...listing,
        shortlistStatus: null,
        shortlistedBy: null,
      });
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to remove from shortlist.',
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleSaveNames = async (e: FormEvent) => {
    e.preventDefault();
    const me = meInput.trim();
    const friend = friendInput.trim();
    if (!me || !friend) {
      setError('Both co-hunter display names are required.');
      return;
    }
    setSavingNames(true);
    setError(null);
    setNamesSavedMsg(null);
    try {
      const updated = await updateCoHunters({ meName: me, friendName: friend });
      onCoHuntersUpdated(updated);
      setNamesSavedMsg(`Saved co-hunter names: ${updated.meName} & ${updated.friendName}`);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to save co-hunter names.',
      );
    } finally {
      setSavingNames(false);
    }
  };

  return (
    <div className="shortlist-view">
      {error && <div className="error-banner">{error}</div>}

      {/* Co-Hunter Display Names */}
      <section className="section-panel" aria-labelledby="cohunter-names-heading">
        <div className="section-panel-header">
          <div>
            <h2 id="cohunter-names-heading" className="section-heading">
              Co-Hunter Profiles
            </h2>
            <p className="section-desc">
              Customize display names for you and your flat-hunting partner. Notes and
              shortlist updates are tagged with the active co-hunter.
            </p>
          </div>
        </div>

        <form className="cohunter-form" onSubmit={(e) => void handleSaveNames(e)}>
          <div className="filter-field">
            <label className="filter-label" htmlFor="cohunter-me-name-input">
              First Co-Hunter Name
            </label>
            <input
              id="cohunter-me-name-input"
              type="text"
              className="input-control"
              value={meInput}
              onChange={(e) => setMeInput(e.target.value)}
              required
            />
          </div>

          <div className="filter-field">
            <label className="filter-label" htmlFor="cohunter-friend-name-input">
              Second Co-Hunter Name
            </label>
            <input
              id="cohunter-friend-name-input"
              type="text"
              className="input-control"
              value={friendInput}
              onChange={(e) => setFriendInput(e.target.value)}
              required
            />
          </div>

          <div className="cohunter-save-wrap">
            <button
              id="cohunter-save-names-btn"
              type="submit"
              className="btn btn-primary"
              disabled={savingNames}
            >
              {savingNames ? 'Saving…' : 'Save Names'}
            </button>
          </div>
        </form>

        {namesSavedMsg && (
          <p className="cohunter-saved-msg" role="status">
            {namesSavedMsg}
          </p>
        )}
      </section>

      {/* Filter Strip */}
      <section className="filter-panel" aria-label="Shortlist filters">
        <div className="shortlist-filters-row">
          <div className="preset-group" role="group" aria-label="Filter by status">
            {STATUS_TABS.map((tab) => (
              <button
                key={tab}
                id={`shortlist-status-filter-${tab}`}
                type="button"
                className={`preset-chip ${statusFilter === tab ? 'is-active' : ''}`}
                onClick={() => setStatusFilter(tab)}
              >
                {tab === 'all' ? 'All Statuses' : tab}
              </button>
            ))}
          </div>

          <div className="shortlist-contributor-wrap">
            <label className="filter-label" htmlFor="shortlist-contributor-filter">
              Added / Updated By
            </label>
            <select
              id="shortlist-contributor-filter"
              className="select-control"
              value={contributorFilter}
              onChange={(e) => setContributorFilter(e.target.value)}
            >
              <option value="all">Both Co-Hunters</option>
              <option value={coHunters.meName}>{coHunters.meName}</option>
              <option value={coHunters.friendName}>{coHunters.friendName}</option>
            </select>
          </div>
        </div>
      </section>

      {/* Shortlisted Flats */}
      {loading ? (
        <p className="card-snippet">Loading shared shortlist…</p>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <h2>No shortlisted flats match this view</h2>
          <p>
            Save flats from the Discover feed or broaden the status and contributor
            filters above.
          </p>
        </div>
      ) : (
        <div className="shortlist-list">
          {items.map((listing) => (
            <article
              key={listing.id}
              id={`shortlist-item-${listing.id}`}
              className="shortlist-card"
            >
              <header className="shortlist-card-main">
                <div className="card-source-meta">
                  <span className={`source-pill source-${listing.source}`}>
                    {formatSourceLabel(listing.source)}
                  </span>
                  <span className={`verdict-pill verdict-${listing.brokerVerdict}`}>
                    {formatVerdictLabel(listing.brokerVerdict)} ·{' '}
                    <span className="mono-num">{listing.noBrokerScore}</span>
                  </span>
                  {listing.shortlistedBy && (
                    <span className="shortlist-pill">
                      Updated by {listing.shortlistedBy}
                    </span>
                  )}
                </div>

                <h3 className="shortlist-card-title">{listing.title}</h3>

                <p className="card-snippet">{listing.rawText}</p>

                <div className="shortlist-card-specs">
                  <span>{listing.locality}</span>
                  <span>·</span>
                  <span>{listing.bhk}</span>
                  <span>·</span>
                  <span className="mono-num">{formatINR(listing.monthlyRentINR)}/mo</span>
                  <span>·</span>
                  <span>{formatFurnishingLabel(listing.furnishing)}</span>
                  <span>·</span>
                  <span className="mono-num">{listing.notesCount} notes</span>
                  <span>·</span>
                  <span>{formatRelativeDate(listing.postedAt)}</span>
                </div>
              </header>

              <div className="shortlist-card-actions">
                <select
                  id={`shortlist-status-select-${listing.id}`}
                  aria-label={`Shortlist status for ${listing.title}`}
                  className="select-control shortlist-status-select"
                  value={listing.shortlistStatus ?? 'Interested'}
                  disabled={busyId === listing.id}
                  onChange={(e) =>
                    void handleStatusChange(
                      listing,
                      e.target.value as ShortlistStatus,
                    )
                  }
                >
                  {SHORTLIST_STATUSES.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>

                <button
                  id={`shortlist-open-btn-${listing.id}`}
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() => onSelectListing(listing.id)}
                >
                  Open Details
                </button>

                <button
                  id={`shortlist-remove-btn-${listing.id}`}
                  type="button"
                  className="btn btn-sm btn-danger-soft"
                  disabled={busyId === listing.id}
                  onClick={() => void handleRemove(listing)}
                >
                  Remove
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

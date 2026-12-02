import { useEffect, useState, type FormEvent } from 'react';
import {
  addListingNote,
  fetchListingDetail,
  flagListingAsBroker,
  removeShortlist,
  upsertShortlist,
} from '../api';
import type { ListingDetailOut, ListingOut, ShortlistStatus } from '../types';
import {
  formatFurnishingLabel,
  formatINR,
  formatRelativeDate,
  formatSourceLabel,
  formatVerdictLabel,
} from '../utils/format';

interface ListingDrawerProps {
  listingId: number | null;
  activeHunter: string;
  onClose: () => void;
  onListingUpdated: (updated: ListingOut) => void;
}

const SHORTLIST_STATUSES: ShortlistStatus[] = [
  'Interested',
  'Contacted',
  'Visited',
  'Rejected',
];

export function ListingDrawer({
  listingId,
  activeHunter,
  onClose,
  onListingUpdated,
}: ListingDrawerProps) {
  const [detail, setDetail] = useState<ListingDetailOut | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [noteInput, setNoteInput] = useState('');

  useEffect(() => {
    if (listingId === null) {
      setDetail(null);
      setError(null);
      setNoteInput('');
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchListingDetail(listingId)
      .then((data) => {
        if (!cancelled) {
          setDetail(data);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : 'Failed to load listing details.',
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [listingId]);

  if (listingId === null) {
    return null;
  }

  const handleFlagBroker = async () => {
    if (!detail) return;
    setBusyAction('flag');
    setError(null);
    try {
      const updated = await flagListingAsBroker(detail.id, {
        flaggedBy: activeHunter,
        reason: 'Flagged by co-hunter in review drawer',
      });
      setDetail((prev) => (prev ? { ...prev, ...updated } : prev));
      onListingUpdated(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to flag listing.');
    } finally {
      setBusyAction(null);
    }
  };

  const handleStatusChange = async (status: ShortlistStatus) => {
    if (!detail) return;
    setBusyAction('shortlist');
    setError(null);
    try {
      const entry = await upsertShortlist(detail.id, {
        status,
        updatedBy: activeHunter,
      });
      const nextDetail: ListingDetailOut = {
        ...detail,
        shortlistStatus: entry.status,
        shortlistedBy: entry.updatedBy,
        shortlistEntry: entry,
      };
      setDetail(nextDetail);
      onListingUpdated(nextDetail);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to update shortlist.');
    } finally {
      setBusyAction(null);
    }
  };

  const handleRemoveShortlist = async () => {
    if (!detail) return;
    setBusyAction('remove');
    setError(null);
    try {
      await removeShortlist(detail.id);
      const nextDetail: ListingDetailOut = {
        ...detail,
        shortlistStatus: null,
        shortlistedBy: null,
        shortlistEntry: null,
      };
      setDetail(nextDetail);
      onListingUpdated(nextDetail);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to remove from shortlist.',
      );
    } finally {
      setBusyAction(null);
    }
  };

  const handleAddNote = async (e: FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    const content = noteInput.trim();
    if (!content) return;

    setBusyAction('note');
    setError(null);
    try {
      const created = await addListingNote(detail.id, {
        author: activeHunter,
        content,
      });
      const nextDetail: ListingDetailOut = {
        ...detail,
        notes: [...detail.notes, created],
        notesCount: detail.notesCount + 1,
      };
      setDetail(nextDetail);
      setNoteInput('');
      onListingUpdated(nextDetail);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to post note.');
    } finally {
      setBusyAction(null);
    }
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
        className="drawer-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-listing-title"
      >
        <div className="drawer-header">
          <div>
            {detail && (
              <>
                <div className="card-source-meta">
                  <span className={`source-pill source-${detail.source}`}>
                    {formatSourceLabel(detail.source)}
                  </span>
                  <span className={`verdict-pill verdict-${detail.brokerVerdict}`}>
                    {formatVerdictLabel(detail.brokerVerdict)} ·{' '}
                    <span className="mono-num">{detail.noBrokerScore}</span>
                  </span>
                </div>
                {detail.alsoPostedOn.length > 0 && (
                  <div className="card-meta-tags">
                    {detail.alsoPostedOn.map((cross) => (
                      <a
                        key={`${cross.source}-${cross.sourceUrl}`}
                        href={cross.sourceUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="crosspost-pill"
                      >
                        Also posted on {formatSourceLabel(cross.source)}
                      </a>
                    ))}
                  </div>
                )}
              </>
            )}
            <h2 id="drawer-listing-title" className="drawer-title">
              {detail ? detail.title : 'Listing Details'}
            </h2>
          </div>

          <button
            id="drawer-close-btn"
            type="button"
            className="btn btn-sm"
            onClick={onClose}
            aria-label="Close listing details"
          >
            Close
          </button>
        </div>

        <div className="drawer-body">
          {loading && <p>Loading full post and broker analysis…</p>}
          {error && <div className="error-banner">{error}</div>}

          {detail && (
            <>
              <section className="drawer-section">
                <h3 className="drawer-section-title">Extracted Details</h3>
                <div className="metadata-grid">
                  <div className="meta-kv">
                    <span className="meta-k">Locality</span>
                    <span className="meta-v">{detail.locality}</span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Configuration</span>
                    <span className="meta-v">{detail.bhk}</span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Monthly Rent</span>
                    <span className="meta-v mono-num">
                      {formatINR(detail.monthlyRentINR)}
                    </span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Security Deposit</span>
                    <span className="meta-v mono-num">
                      {formatINR(detail.depositINR)}
                    </span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Furnishing</span>
                    <span className="meta-v">
                      {formatFurnishingLabel(detail.furnishing)}
                    </span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Bachelor / Friends</span>
                    <span className="meta-v">
                      {detail.bachelorFriendly ? 'Yes' : 'Family / Restricted'}
                    </span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Posted By</span>
                    <span className="meta-v">
                      {detail.author} ({formatRelativeDate(detail.postedAt)})
                    </span>
                  </div>
                  <div className="meta-kv">
                    <span className="meta-k">Contact Hints</span>
                    <span className="meta-v mono-num">
                      {detail.contactHints.length > 0
                        ? detail.contactHints.join(', ')
                        : 'DM on platform'}
                    </span>
                  </div>
                </div>
              </section>

              <section className="drawer-section">
                <h3 className="drawer-section-title">Full Social Post</h3>
                <p className="drawer-raw-text">{detail.rawText}</p>
              </section>

              <section className="drawer-section">
                <h3 className="drawer-section-title">
                  No-Broker Score Breakdown ({detail.noBrokerScore}/100)
                </h3>
                {detail.verdictReasons.length > 0 ? (
                  <ul className="reasons-list">
                    {detail.verdictReasons.map((reason, idx) => (
                      <li key={`${idx}-${reason}`}>{reason}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="card-snippet">No strong broker or owner signals recorded.</p>
                )}
              </section>

              <section className="drawer-section">
                <h3 className="drawer-section-title">Co-Hunter Shortlist & Actions</h3>
                <div className="drawer-controls-row">
                  <button
                    id="drawer-shortlist-btn"
                    type="button"
                    className={`btn btn-sm ${detail.shortlistStatus ? '' : 'btn-primary'}`}
                    disabled={busyAction !== null}
                    onClick={() =>
                      void handleStatusChange(detail.shortlistStatus ?? 'Interested')
                    }
                  >
                    {detail.shortlistStatus ? 'Shortlisted' : 'Shortlist'}
                  </button>

                  <label htmlFor="drawer-shortlist-status-select" className="filter-label">
                    Status
                  </label>
                  <select
                    id="drawer-shortlist-status-select"
                    className="select-control"
                    style={{ width: 'auto', minWidth: '155px' }}
                    value={detail.shortlistStatus ?? ''}
                    disabled={busyAction !== null}
                    onChange={(e) => {
                      const val = e.target.value as ShortlistStatus | '';
                      if (val) {
                        void handleStatusChange(val);
                      }
                    }}
                  >
                    <option value="">Not Shortlisted</option>
                    {SHORTLIST_STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>

                  {detail.shortlistStatus && (
                    <button
                      id="drawer-shortlist-remove-btn"
                      type="button"
                      className="btn btn-sm"
                      disabled={busyAction !== null}
                      onClick={() => void handleRemoveShortlist()}
                    >
                      Remove
                    </button>
                  )}

                  <a
                    id="drawer-original-link"
                    href={detail.sourceUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-sm"
                    title={
                      detail.sourceUrl.includes('/search')
                        ? 'Sample listing — opens live search on this platform'
                        : 'Open original post'
                    }
                  >
                    {detail.sourceUrl.includes('/search')
                      ? `Search on ${detail.source === 'twitter' ? 'X' : detail.source.charAt(0).toUpperCase() + detail.source.slice(1)} ↗`
                      : 'View Original Post ↗'}
                  </a>

                  <button
                    id="drawer-flag-broker-btn"
                    type="button"
                    className="btn btn-sm btn-danger-soft"
                    disabled={busyAction !== null}
                    onClick={() => void handleFlagBroker()}
                  >
                    {busyAction === 'flag' ? 'Flagging…' : 'Flag as Broker'}
                  </button>
                </div>
              </section>

              <section className="drawer-section">
                <h3 className="drawer-section-title">
                  Co-Hunter Notes ({detail.notes.length})
                </h3>
                {detail.notes.length === 0 ? (
                  <p className="card-snippet">
                    No notes yet. Add a note below for your co-hunter.
                  </p>
                ) : (
                  detail.notes.map((note) => (
                    <div key={note.id} className="note-item">
                      <div className="note-meta">
                        <strong>{note.author}</strong> ·{' '}
                        <span className="mono-num">
                          {formatRelativeDate(note.createdAt)}
                        </span>
                      </div>
                      <div>{note.content}</div>
                    </div>
                  ))
                )}

                <form
                  id="drawer-note-form"
                  className="drawer-note-form"
                  onSubmit={(e) => void handleAddNote(e)}
                >
                  <label htmlFor="drawer-note-input" className="filter-label">
                    Add note as {activeHunter}
                  </label>
                  <textarea
                    id="drawer-note-input"
                    className="textarea-control"
                    rows={2}
                    placeholder="e.g. Called owner, visiting Saturday 11 AM..."
                    value={noteInput}
                    onChange={(e) => setNoteInput(e.target.value)}
                    disabled={busyAction !== null}
                  />
                  <div className="drawer-note-actions">
                    <button
                      id="drawer-note-submit-btn"
                      type="submit"
                      className="btn btn-sm btn-primary"
                      disabled={busyAction !== null || !noteInput.trim()}
                    >
                      {busyAction === 'note' ? 'Posting…' : `Post Note as ${activeHunter}`}
                    </button>
                  </div>
                </form>
              </section>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}

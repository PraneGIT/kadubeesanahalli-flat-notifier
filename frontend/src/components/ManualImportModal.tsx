import { useEffect, useState, type FormEvent } from 'react';
import { manualIngest } from '../api';
import type { ManualIngestOut, SourceType } from '../types';
import { formatINR, formatVerdictLabel } from '../utils/format';

interface ManualImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onImported: (result: ManualIngestOut) => void;
  onViewListing: (listingId: number) => void;
}

export function ManualImportModal({
  isOpen,
  onClose,
  onImported,
  onViewListing,
}: ManualImportModalProps) {
  const [source, setSource] = useState<SourceType>('facebook');
  const [rawText, setRawText] = useState('');
  const [sourceUrl, setSourceUrl] = useState('');
  const [author, setAuthor] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ManualIngestOut | null>(null);

  useEffect(() => {
    if (isOpen) {
      setRawText('');
      setSourceUrl('');
      setAuthor('');
      setError(null);
      setResult(null);
    }
  }, [isOpen]);

  if (!isOpen) {
    return null;
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmedText = rawText.trim();
    if (!trimmedText) {
      setError('Please paste the social media post text.');
      return;
    }

    const payload = {
      source,
      rawText: trimmedText,
      sourceUrl: sourceUrl.trim() || null,
      author: author.trim() || null,
    };

    setSubmitting(true);
    setError(null);
    onClose();
    try {
      const res = await manualIngest(payload);
      setResult(res);
      onImported(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to import post.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className="modal-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="import-modal-title"
      >
        <div className="modal-header">
          <h2 id="import-modal-title" className="modal-title">
            Import Social Post
          </h2>
          <button
            id="import-modal-close-btn"
            type="button"
            className="btn btn-sm"
            onClick={onClose}
          >
            Close
          </button>
        </div>

        <form className="form-stack" onSubmit={(e) => void handleSubmit(e)}>
          <div className="form-row-2">
            <div className="filter-field">
              <label className="filter-label" htmlFor="import-source-select">
                Source Platform
              </label>
              <select
                id="import-source-select"
                className="select-control"
                value={source}
                onChange={(e) => setSource(e.target.value as SourceType)}
              >
                <option value="facebook">Facebook Group</option>
                <option value="twitter">Twitter / X</option>
                <option value="reddit">Reddit</option>
                <option value="telegram">Telegram</option>
                <option value="manual">Manual / Other</option>
              </select>
            </div>

            <div className="filter-field">
              <label className="filter-label" htmlFor="import-author-input">
                Author (Optional)
              </label>
              <input
                id="import-author-input"
                type="text"
                className="input-control"
                placeholder="e.g. Rohan K"
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
              />
            </div>
          </div>

          <div className="filter-field">
            <label className="filter-label" htmlFor="import-source-url-input">
              Source Link (Optional)
            </label>
            <input
              id="import-source-url-input"
              type="url"
              className="input-control"
              placeholder="https://facebook.com/groups/... or https://x.com/..."
              value={sourceUrl}
              onChange={(e) => setSourceUrl(e.target.value)}
            />
          </div>

          <div className="filter-field">
            <label className="filter-label" htmlFor="import-raw-text-input">
              Post Text
            </label>
            <textarea
              id="import-raw-text-input"
              rows={5}
              className="textarea-control"
              placeholder="Paste the flat listing text (locality, BHK, rent, deposit, owner/broker note, contact)…"
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              required
            />
          </div>

          {error && <div className="error-banner">{error}</div>}

          <div className="drawer-controls-row">
            <button
              id="import-submit-btn"
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
            >
              {submitting ? 'Parsing & Scoring…' : 'Parse & Add to Feed'}
            </button>
          </div>
        </form>

        {result && (
          <div className="import-result-box" aria-live="polite">
            <div>
              <strong>
                {result.isDuplicate ? 'Merged with existing listing' : 'Imported new listing'}
              </strong>{' '}
              ({result.notificationsCreated} alert
              {result.notificationsCreated === 1 ? '' : 's'} triggered)
            </div>
            <div className="mono-num">
              {result.listing.locality} · {result.listing.bhk} ·{' '}
              {formatINR(result.listing.monthlyRentINR)} · Score{' '}
              {result.listing.noBrokerScore} (
              {formatVerdictLabel(result.listing.brokerVerdict)})
            </div>
            <div>
              <button
                id="import-view-listing-btn"
                type="button"
                className="btn btn-sm btn-primary"
                onClick={() => {
                  onViewListing(result.listing.id);
                  onClose();
                }}
              >
                View Listing
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

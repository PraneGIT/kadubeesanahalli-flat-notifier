import type { ListingOut } from '../types';
import {
  formatFurnishingLabel,
  formatINR,
  formatRelativeDate,
  formatSourceLabel,
  formatVerdictLabel,
} from '../utils/format';

interface ListingCardProps {
  listing: ListingOut;
  isShortlistBusy: boolean;
  onSelect: (listingId: number) => void;
  onQuickShortlist: (listing: ListingOut) => void;
}

export function ListingCard({
  listing,
  isShortlistBusy,
  onSelect,
  onQuickShortlist,
}: ListingCardProps) {
  return (
    <article
      id={`listing-card-${listing.id}`}
      className="listing-card"
      onClick={(e) => {
        const target = e.target as HTMLElement;
        if (target.closest('a, button, select, input, textarea, label')) {
          return;
        }
        onSelect(listing.id);
      }}
    >
      <div className="card-top-row">
        <div className="card-source-meta">
          <span className={`source-pill source-${listing.source}`}>
            {formatSourceLabel(listing.source)}
          </span>
          <span className="card-timestamp mono-num">
            {formatRelativeDate(listing.postedAt)}
          </span>
        </div>

        <span className={`verdict-pill verdict-${listing.brokerVerdict}`}>
          <span>{formatVerdictLabel(listing.brokerVerdict)}</span>
          <span className="mono-num">· {listing.noBrokerScore}</span>
        </span>
      </div>

      <button
        type="button"
        className="card-title-btn"
        onClick={() => onSelect(listing.id)}
      >
        {listing.title}
      </button>

      <div className="card-facts-strip">
        <div className="card-price-group">
          <span className="card-rent mono-num">
            {listing.monthlyRentINR !== null
              ? `${formatINR(listing.monthlyRentINR)}/mo`
              : 'Rent N/A'}
          </span>
          {listing.depositINR !== null && (
            <span className="card-deposit mono-num">
              Dep {formatINR(listing.depositINR)}
            </span>
          )}
        </div>
        <span className="card-specs">
          {listing.bhk} · {listing.locality} ·{' '}
          {formatFurnishingLabel(listing.furnishing)}
        </span>
      </div>

      <p className="card-snippet">{listing.rawText}</p>

      <div className="card-meta-tags">
        {listing.alsoPostedOn.map((cross) => (
          <span
            key={`${cross.source}-${cross.sourceUrl}`}
            className="crosspost-pill"
          >
            Also on {formatSourceLabel(cross.source)}
          </span>
        ))}
        {listing.bachelorFriendly && <span>Bachelor friendly</span>}
        {listing.contactHints.length > 0 && (
          <span className="mono-num">
            Contact: {listing.contactHints.slice(0, 2).join(', ')}
          </span>
        )}
      </div>

      <div className="card-actions">
        <div className="card-actions-left">
          <a
            id={`listing-original-link-${listing.id}`}
            href={listing.sourceUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-sm"
            title={
              listing.sourceUrl.includes('/search')
                ? 'Sample listing — opens live search on this platform'
                : 'Open original post'
            }
          >
            {listing.sourceUrl.includes('/search')
              ? `Search on ${listing.source === 'twitter' ? 'X' : listing.source.charAt(0).toUpperCase() + listing.source.slice(1)} ↗`
              : 'View Original Post ↗'}
          </a>
        </div>

        <div className="card-actions-right">
          {listing.shortlistStatus ? (
            <span className="shortlist-pill">{listing.shortlistStatus}</span>
          ) : null}
          <button
            id={`listing-shortlist-btn-${listing.id}`}
            type="button"
            className={`btn btn-sm ${listing.shortlistStatus ? '' : 'btn-primary'}`}
            disabled={isShortlistBusy}
            onClick={() => onQuickShortlist(listing)}
          >
            {listing.shortlistStatus ? 'Shortlisted' : 'Save to Shortlist'}
          </button>
          <button
            id={`listing-details-btn-${listing.id}`}
            type="button"
            className="btn btn-sm"
            onClick={() => onSelect(listing.id)}
          >
            Details
          </button>
        </div>
      </div>
    </article>
  );
}

import type { ListingSort } from '../types';

export interface FilterState {
  locality: string;
  bhk: string;
  maxRent: string;
  maxDeposit: string;
  furnishing: string;
  bachelorFriendly: boolean;
  source: string;
  noBrokerOnly: boolean;
  includeBrokers: boolean;
  q: string;
  sort: ListingSort;
}

export const KADUBEESANAHALLI_PRESET: FilterState = {
  locality: 'Kadubeesanahalli',
  bhk: '2BHK',
  maxRent: '',
  maxDeposit: '',
  furnishing: 'All',
  bachelorFriendly: false,
  source: 'All',
  noBrokerOnly: true,
  includeBrokers: false,
  q: '',
  sort: 'newest',
};

export const DEFAULT_DISCOVER_FILTER: FilterState = {
  locality: 'All',
  bhk: 'All',
  maxRent: '',
  maxDeposit: '',
  furnishing: 'All',
  bachelorFriendly: false,
  source: 'All',
  noBrokerOnly: false,
  includeBrokers: false,
  q: '',
  sort: 'newest',
};

export const ALL_LISTINGS_FILTER: FilterState = {
  locality: 'All',
  bhk: 'All',
  maxRent: '',
  maxDeposit: '',
  furnishing: 'All',
  bachelorFriendly: false,
  source: 'All',
  noBrokerOnly: false,
  includeBrokers: true,
  q: '',
  sort: 'newest',
};

const LOCALITIES = [
  'All',
  'Kadubeesanahalli',
  'Bellandur',
  'Panathur',
  'Marathahalli',
  'Munnekollal',
  'Brookefield',
  'Doddanekkundi',
  'Varthur',
  'HSR Layout',
  'Sarjapur Road',
  'Whitefield',
];

interface FilterBarProps {
  filters: FilterState;
  totalCount: number;
  isLoading: boolean;
  onChange: (next: FilterState) => void;
  onApplyPreset: () => void;
  onReset: () => void;
  onOpenManualImport: () => void;
}

export function FilterBar({
  filters,
  totalCount,
  isLoading,
  onChange,
  onApplyPreset,
  onReset,
  onOpenManualImport,
}: FilterBarProps) {
  const isPresetActive =
    filters.locality === 'Kadubeesanahalli' &&
    filters.bhk === '2BHK' &&
    filters.noBrokerOnly === true &&
    filters.includeBrokers === false &&
    filters.source === 'All' &&
    filters.furnishing === 'All' &&
    filters.maxRent === '' &&
    filters.maxDeposit === '' &&
    filters.q === '';

  const update = <K extends keyof FilterState>(key: K, value: FilterState[K]) => {
    onChange({ ...filters, [key]: value });
  };

  return (
    <section className="filter-panel" aria-label="Listing filters">
      <div className="filter-top-row">
        <div className="preset-group">
          <button
            id="preset-kadubeesanahalli-btn"
            type="button"
            className={`preset-chip ${isPresetActive ? 'is-active' : ''}`}
            onClick={onApplyPreset}
          >
            Kadubeesanahalli 2BHK • No Broker
          </button>
          <button
            id="filter-reset-btn"
            type="button"
            className="btn btn-sm"
            onClick={onReset}
          >
            Reset All
          </button>
        </div>

        <button
          id="open-manual-import-btn"
          type="button"
          className="btn btn-primary btn-sm"
          onClick={onOpenManualImport}
        >
          + Import Post
        </button>
      </div>

      <div className="filter-grid">
        <div className="filter-field filter-field-wide">
          <label className="filter-label" htmlFor="filter-keyword-input">
            Keyword Search
          </label>
          <input
            id="filter-keyword-input"
            type="search"
            className="input-control"
            placeholder="Search society, street, landmark, or text…"
            value={filters.q}
            onChange={(e) => update('q', e.target.value)}
          />
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-locality-select">
            Locality
          </label>
          <select
            id="filter-locality-select"
            className="select-control"
            value={filters.locality}
            onChange={(e) => update('locality', e.target.value)}
          >
            {LOCALITIES.map((loc) => (
              <option key={loc} value={loc}>
                {loc}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-bhk-select">
            BHK
          </label>
          <select
            id="filter-bhk-select"
            className="select-control"
            value={filters.bhk}
            onChange={(e) => update('bhk', e.target.value)}
          >
            <option value="All">All</option>
            <option value="1BHK">1BHK</option>
            <option value="2BHK">2BHK</option>
            <option value="3BHK">3BHK</option>
            <option value="Shared">Shared</option>
          </select>
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-max-rent-input">
            Max Rent (₹)
          </label>
          <input
            id="filter-max-rent-input"
            type="number"
            min={0}
            step={1000}
            className="input-control mono-num"
            placeholder="e.g. 38000"
            value={filters.maxRent}
            onChange={(e) => update('maxRent', e.target.value)}
          />
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-max-deposit-input">
            Max Deposit (₹)
          </label>
          <input
            id="filter-max-deposit-input"
            type="number"
            min={0}
            step={10000}
            className="input-control mono-num"
            placeholder="e.g. 150000"
            value={filters.maxDeposit}
            onChange={(e) => update('maxDeposit', e.target.value)}
          />
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-furnishing-select">
            Furnishing
          </label>
          <select
            id="filter-furnishing-select"
            className="select-control"
            value={filters.furnishing}
            onChange={(e) => update('furnishing', e.target.value)}
          >
            <option value="All">All</option>
            <option value="fully_furnished">Fully Furnished</option>
            <option value="semi_furnished">Semi-Furnished</option>
            <option value="unfurnished">Unfurnished</option>
          </select>
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-source-select">
            Source
          </label>
          <select
            id="filter-source-select"
            className="select-control"
            value={filters.source}
            onChange={(e) => update('source', e.target.value)}
          >
            <option value="All">All Sources</option>
            <option value="facebook">Facebook</option>
            <option value="twitter">Twitter / X</option>
            <option value="reddit">Reddit</option>
            <option value="telegram">Telegram</option>
            <option value="manual">Manual</option>
          </select>
        </div>

        <div className="filter-field">
          <label className="filter-label" htmlFor="filter-sort-select">
            Sort By
          </label>
          <select
            id="filter-sort-select"
            className="select-control"
            value={filters.sort}
            onChange={(e) => update('sort', e.target.value as ListingSort)}
          >
            <option value="newest">Newest First</option>
            <option value="rent_asc">Lowest Rent</option>
            <option value="score_desc">Highest No-Broker Score</option>
          </select>
        </div>
      </div>

      <div className="filter-toggles-row">
        <div className="toggle-group">
          <label className="checkbox-label" htmlFor="filter-no-broker-toggle">
            <input
              id="filter-no-broker-toggle"
              type="checkbox"
              checked={filters.noBrokerOnly}
              onChange={(e) =>
                onChange({
                  ...filters,
                  noBrokerOnly: e.target.checked,
                  includeBrokers: e.target.checked ? false : filters.includeBrokers,
                })
              }
            />
            <span>Direct Owner Only (Score ≥ 75)</span>
          </label>

          <label className="checkbox-label" htmlFor="filter-bachelor-toggle">
            <input
              id="filter-bachelor-toggle"
              type="checkbox"
              checked={filters.bachelorFriendly}
              onChange={(e) => update('bachelorFriendly', e.target.checked)}
            />
            <span>Bachelor / Friends Friendly</span>
          </label>

          <label className="checkbox-label" htmlFor="filter-include-brokers-toggle">
            <input
              id="filter-include-brokers-toggle"
              type="checkbox"
              checked={filters.includeBrokers}
              onChange={(e) =>
                onChange({
                  ...filters,
                  includeBrokers: e.target.checked,
                  noBrokerOnly: e.target.checked ? false : filters.noBrokerOnly,
                })
              }
            />
            <span>Include Filtered Brokers</span>
          </label>
        </div>

        <div className="results-meta mono-num" aria-live="polite">
          {isLoading
            ? 'Loading listings…'
            : `${totalCount} ${totalCount === 1 ? 'listing' : 'listings'} matched`}
        </div>
      </div>
    </section>
  );
}

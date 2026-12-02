import type { BrokerVerdict, FurnishingType, SourceType } from '../types';

const inrFormatter = new Intl.NumberFormat('en-IN');

export function formatINR(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) {
    return 'Not mentioned';
  }
  return `₹${inrFormatter.format(amount)}`;
}

export function formatRelativeDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  const diffMs = Date.now() - date.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 1) return 'Just now';
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDay = Math.floor(diffHr / 24);
  if (diffDay < 7) return `${diffDay}d ago`;
  return date.toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
  });
}

export function formatSourceLabel(source: SourceType | string): string {
  switch (source) {
    case 'facebook':
      return 'Facebook';
    case 'twitter':
      return 'Twitter / X';
    case 'reddit':
      return 'Reddit';
    case 'manual':
      return 'Manual';
    default:
      return source;
  }
}

export function formatFurnishingLabel(furnishing: FurnishingType): string {
  switch (furnishing) {
    case 'fully_furnished':
      return 'Fully Furnished';
    case 'semi_furnished':
      return 'Semi-Furnished';
    case 'unfurnished':
      return 'Unfurnished';
    default:
      return 'Furnishing N/A';
  }
}

export function formatVerdictLabel(verdict: BrokerVerdict): string {
  switch (verdict) {
    case 'direct_owner':
      return 'Direct Owner';
    case 'uncertain':
      return 'Uncertain';
    case 'likely_broker':
      return 'Likely Broker';
  }
}

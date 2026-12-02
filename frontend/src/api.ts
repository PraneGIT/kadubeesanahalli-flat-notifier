import type {
  AlertRuleIn,
  AlertRuleOut,
  AlertRuleUpdate,
  CoHuntersIn,
  CoHuntersOut,
  DeleteResult,
  DeliveryLogOut,
  FlagBrokerIn,
  ListingDetailOut,
  ListingOut,
  ListingQueryParams,
  ListingsListOut,
  ManualIngestIn,
  ManualIngestOut,
  NoteIn,
  NoteOut,
  NotificationOut,
  NotificationsListOut,
  ReadAllNotificationsOut,
  ShortlistEntryIn,
  ShortlistEntryOut,
  ShortlistQueryParams,
  SourceStatusOut,
  SyncResult,
} from './types';
import { handleStaticFallback } from './staticFallback';

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    if (url.startsWith('/api/')) {
      return handleStaticFallback<T>(url, init);
    }
    throw new ApiError(0, 'Network error');
  }

  if (!response.ok) {
    const contentType = response.headers.get('content-type') || '';
    if (
      (response.status === 404 || response.status === 405) &&
      !contentType.includes('application/json') &&
      url.startsWith('/api/')
    ) {
      return handleStaticFallback<T>(url, init);
    }
    let detail = `Request failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string };
      if (data?.detail) {
        detail = data.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(response.status, detail);
  }

  return (await response.json()) as T;
}

export function fetchListings(params: ListingQueryParams = {}): Promise<ListingsListOut> {
  const search = new URLSearchParams();
  if (params.locality && params.locality !== 'All') {
    search.set('locality', params.locality);
  }
  if (params.bhk && params.bhk !== 'All') {
    search.set('bhk', params.bhk);
  }
  if (params.maxRent !== undefined && params.maxRent > 0) {
    search.set('maxRent', String(params.maxRent));
  }
  if (params.maxDeposit !== undefined && params.maxDeposit > 0) {
    search.set('maxDeposit', String(params.maxDeposit));
  }
  if (params.furnishing && params.furnishing !== 'All') {
    search.set('furnishing', params.furnishing);
  }
  if (params.bachelorFriendly !== undefined) {
    search.set('bachelorFriendly', String(params.bachelorFriendly));
  }
  if (params.source && params.source !== 'All') {
    search.set('source', params.source);
  }
  if (params.noBrokerOnly !== undefined) {
    search.set('noBrokerOnly', String(params.noBrokerOnly));
  }
  if (params.minScore !== undefined) {
    search.set('minScore', String(params.minScore));
  }
  if (params.q && params.q.trim()) {
    search.set('q', params.q.trim());
  }
  if (params.sort) {
    search.set('sort', params.sort);
  }
  if (params.includeBrokers !== undefined) {
    search.set('includeBrokers', String(params.includeBrokers));
  }

  const qs = search.toString();
  return request<ListingsListOut>(`/api/listings${qs ? `?${qs}` : ''}`);
}

export function fetchListingDetail(id: number): Promise<ListingDetailOut> {
  return request<ListingDetailOut>(`/api/listings/${id}`);
}

export function flagListingAsBroker(
  id: number,
  payload: FlagBrokerIn,
): Promise<ListingOut> {
  return request<ListingOut>(`/api/listings/${id}/flag-broker`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function manualIngest(payload: ManualIngestIn): Promise<ManualIngestOut> {
  return request<ManualIngestOut>('/api/ingest/manual', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function syncSources(sources?: string[]): Promise<SyncResult> {
  return request<SyncResult>('/api/sync', {
    method: 'POST',
    body: JSON.stringify(sources ? { sources } : {}),
  });
}

export function fetchSourcesStatus(): Promise<SourceStatusOut[]> {
  return request<SourceStatusOut[]>('/api/sources/status');
}

export function fetchShortlist(
  params: ShortlistQueryParams = {},
): Promise<ListingOut[]> {
  const search = new URLSearchParams();
  if (params.status) {
    search.set('status', params.status);
  }
  if (params.addedBy) {
    search.set('addedBy', params.addedBy);
  }
  const qs = search.toString();
  return request<ListingOut[]>(`/api/shortlist${qs ? `?${qs}` : ''}`);
}

export function upsertShortlist(
  id: number,
  payload: ShortlistEntryIn,
): Promise<ShortlistEntryOut> {
  return request<ShortlistEntryOut>(`/api/shortlist/${id}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export function removeShortlist(id: number): Promise<DeleteResult> {
  return request<DeleteResult>(`/api/shortlist/${id}`, {
    method: 'DELETE',
  });
}

export function addListingNote(
  listingId: number,
  payload: NoteIn,
): Promise<NoteOut> {
  return request<NoteOut>(`/api/listings/${listingId}/notes`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function fetchAlerts(): Promise<AlertRuleOut[]> {
  return request<AlertRuleOut[]>('/api/alerts');
}

export function createAlert(payload: AlertRuleIn): Promise<AlertRuleOut> {
  return request<AlertRuleOut>('/api/alerts', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function updateAlert(
  id: number,
  payload: AlertRuleUpdate,
): Promise<AlertRuleOut> {
  return request<AlertRuleOut>(`/api/alerts/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export function deleteAlert(id: number): Promise<DeleteResult> {
  return request<DeleteResult>(`/api/alerts/${id}`, {
    method: 'DELETE',
  });
}

export function fetchNotifications(
  unreadOnly = false,
): Promise<NotificationsListOut> {
  const qs = unreadOnly ? '?unreadOnly=true' : '';
  return request<NotificationsListOut>(`/api/notifications${qs}`);
}

export function markNotificationRead(id: number): Promise<NotificationOut> {
  return request<NotificationOut>(`/api/notifications/${id}/read`, {
    method: 'PATCH',
  });
}

export function markAllNotificationsRead(): Promise<ReadAllNotificationsOut> {
  return request<ReadAllNotificationsOut>('/api/notifications/read-all', {
    method: 'POST',
  });
}

export function fetchDeliveryLog(limit = 100): Promise<DeliveryLogOut[]> {
  return request<DeliveryLogOut[]>(`/api/notifications/delivery-log?limit=${limit}`);
}

export function fetchCoHunters(): Promise<CoHuntersOut> {
  return request<CoHuntersOut>('/api/co-hunters');
}

export function updateCoHunters(payload: CoHuntersIn): Promise<CoHuntersOut> {
  return request<CoHuntersOut>('/api/co-hunters', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

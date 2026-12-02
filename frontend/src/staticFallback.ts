import type {
  AlertRuleIn,
  AlertRuleOut,
  AlertRuleUpdate,
  BHKType,
  BrokerVerdict,
  CoHuntersIn,
  CoHuntersOut,
  DeleteResult,
  DeliveryLogOut,
  FlagBrokerIn,
  FurnishingType,
  ListingDetailOut,
  ListingOut,
  ManualIngestIn,
  ManualIngestOut,
  NoteIn,
  NoteOut,
  NotificationOut,
  NotificationsListOut,
  ReadAllNotificationsOut,
  ShortlistEntryIn,
  ShortlistEntryOut,
  ShortlistStatus,
  SourceStatusOut,
  SyncResult,
} from './types';

interface StaticState {
  listings: ListingOut[];
  notes: Record<number, NoteOut[]>;
  alerts: AlertRuleOut[];
  notifications: NotificationOut[];
  deliveryLog: DeliveryLogOut[];
  coHunters: CoHuntersOut;
  nextId: number;
}

const STORAGE_KEY = 'kadu_flats_static_state_v2';

const SEED_LISTINGS: ListingOut[] = [
  {
    id: 1,
    externalId: 'rd-kadu-001',
    source: 'reddit',
    author: 'u/blr_owner_kadu',
    sourceUrl: 'https://www.reddit.com/r/bangalore/search/?q=Kadubeesanahalli+2BHK+no+broker&restrict_sr=1&sort=new',
    postedAt: '2026-12-01T16:30:00Z',
    rawText:
      'Direct owner 2BHK in Kadubeesanahalli near Cessna Business Park. Rent 34k, deposit 1.2L. Semi-furnished, covered parking, bachelors welcome. Zero brokerage, no broker please. Call 9845011223.',
    title: '2BHK in Kadubeesanahalli — ₹34,000/mo',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: 34000,
    depositINR: 120000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['9845011223'],
    noBrokerScore: 95,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"direct owner"', '"zero brokerage"', '"no broker"'],
    alsoPostedOn: [
      {
        source: 'twitter',
        sourceUrl: 'https://x.com/search?q=Kadubeesanahalli%202BHK%20no%20broker&f=live',
      },
    ],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 2,
    externalId: 'fb-kadu-002',
    source: 'facebook',
    author: 'Ananya Rao',
    sourceUrl: 'https://www.facebook.com/search/posts/?q=Kadubeesanahalli%202BHK%20no%20broker',
    postedAt: '2026-12-01T15:10:00Z',
    rawText:
      'Spacious 2BHK in Kadubesanhalli (5 min walk from Prestige Tech Park). Fully furnished with fridge, washing machine, beds. Rent 38,000 including maintenance. Direct owner posting, no brokerage.',
    title: '2BHK in Kadubeesanahalli — ₹38,000/mo',
    locality: 'Kadubeesanahalli',
    bhk: '2BHK',
    monthlyRentINR: 38000,
    depositINR: 150000,
    furnishing: 'fully_furnished',
    bachelorFriendly: true,
    availableFrom: 'Jan 1',
    contactHints: ['DM on Facebook'],
    noBrokerScore: 90,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"direct owner"', '"no brokerage"'],
    alsoPostedOn: [],
    shortlistStatus: 'Interested',
    shortlistedBy: 'Me',
    notesCount: 1,
  },
  {
    id: 3,
    externalId: 'tw-pan-003',
    source: 'twitter',
    author: '@siddharth_blr',
    sourceUrl: 'https://x.com/search?q=Panathur%20Kadubeesanahalli%202BHK%20rent&f=live',
    postedAt: '2026-12-01T14:20:00Z',
    rawText:
      'Moving out of our 2BHK near New Horizon / Panathur Main Road (bordering Kadubeesanahalli). Owner is chill, bachelors allowed. Rent 31k, deposit 90k. Direct handover, zero brokerage! DM or WA 9900112233.',
    title: '2BHK in Panathur — ₹31,000/mo',
    locality: 'Panathur',
    bhk: '2BHK',
    monthlyRentINR: 31000,
    depositINR: 90000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Dec 15',
    contactHints: ['9900112233'],
    noBrokerScore: 92,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"direct handover"', '"zero brokerage"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 4,
    externalId: 'rd-bel-004',
    source: 'reddit',
    author: 'u/bellandur_flatmate',
    sourceUrl: 'https://www.reddit.com/r/bangalore/search/?q=Bellandur+2BHK+no+broker&restrict_sr=1&sort=new',
    postedAt: '2026-12-01T12:45:00Z',
    rawText:
      '2BHK in Bellandur Ecospace back gate, 10 mins to Kadubeesanahalli ORR. Rent 36k, semi-furnished, power backup + lift. Owner lives abroad, zero brokerage. Contact 9880114455.',
    title: '2BHK in Bellandur — ₹36,000/mo',
    locality: 'Bellandur',
    bhk: '2BHK',
    monthlyRentINR: 36000,
    depositINR: 100000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['9880114455'],
    noBrokerScore: 88,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"zero brokerage"', 'owner contact'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 5,
    externalId: 'rd-mun-014',
    source: 'reddit',
    author: 'u/deepak_munnekollal',
    sourceUrl: 'https://www.reddit.com/r/bangalore/search/?q=Munnekollal+flat+rent+no+broker&restrict_sr=1&sort=new',
    postedAt: '2026-12-01T18:00:00Z',
    rawText:
      '1BHK in Munnekollal, 10 mins to Kadubeesanahalli. Rent 19k, deposit 60k. Semi-furnished, bachelors welcome. Direct owner, zero brokerage. WhatsApp 9448011223.',
    title: '1BHK in Munnekollal — ₹19,000/mo',
    locality: 'Munnekollal',
    bhk: '1BHK',
    monthlyRentINR: 19000,
    depositINR: 60000,
    furnishing: 'semi_furnished',
    bachelorFriendly: true,
    availableFrom: 'Immediate',
    contactHints: ['9448011223'],
    noBrokerScore: 91,
    brokerVerdict: 'direct_owner',
    verdictReasons: ['"direct owner"', '"zero brokerage"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
  {
    id: 6,
    externalId: 'fb-mar-006',
    source: 'facebook',
    author: 'ORR Properties',
    sourceUrl: 'https://www.facebook.com/search/posts/?q=Marathahalli%202BHK%20rent',
    postedAt: '2026-12-01T11:00:00Z',
    rawText:
      'Multiple 2BHK flats available in Marathahalli & Kadubeesanahalli. Rent 35k-42k. 1 month brokerage applicable. Call agent immediately for site visit.',
    title: '2BHK in Marathahalli — ₹35,000/mo',
    locality: 'Marathahalli',
    bhk: '2BHK',
    monthlyRentINR: 35000,
    depositINR: 140000,
    furnishing: 'semi_furnished',
    bachelorFriendly: false,
    availableFrom: 'Immediate',
    contactHints: ['Agent'],
    noBrokerScore: 15,
    brokerVerdict: 'likely_broker',
    verdictReasons: ['"1 month brokerage"', '"call agent"', '"multiple flats"'],
    alsoPostedOn: [],
    shortlistStatus: null,
    shortlistedBy: null,
    notesCount: 0,
  },
];

const DEFAULT_STATE: StaticState = {
  listings: SEED_LISTINGS,
  notes: {
    2: [
      {
        id: 1,
        listingId: 2,
        author: 'Me',
        content: '5 min walk to Prestige Tech Park — let us check this out on Saturday!',
        createdAt: '2026-12-01T15:30:00Z',
      },
    ],
  },
  alerts: [
    {
      id: 1,
      name: 'Kadubeesanahalli 2BHK Owner Only',
      localities: ['Kadubeesanahalli', 'Panathur', 'Bellandur'],
      bhk: ['2BHK'],
      maxRentINR: 40000,
      maxDepositINR: 150000,
      minNoBrokerScore: 70,
      bachelorFriendlyOnly: true,
      furnishing: [],
      sources: ['reddit', 'twitter', 'facebook', 'manual'],
      webhookUrl: null,
      digestEnabled: false,
      active: true,
      createdAt: '2026-12-01T10:00:00Z',
      updatedAt: '2026-12-01T10:00:00Z',
    },
  ],
  notifications: [
    {
      id: 1,
      ruleId: 1,
      ruleName: 'Kadubeesanahalli 2BHK Owner Only',
      listingId: 1,
      listingTitle: '2BHK in Kadubeesanahalli — ₹34,000/mo',
      locality: 'Kadubeesanahalli',
      monthlyRentINR: 34000,
      noBrokerScore: 95,
      message: 'New 2BHK in Kadubeesanahalli (₹34,000/mo, No-Broker Score 95) from Reddit',
      isRead: false,
      createdAt: '2026-12-01T16:31:00Z',
    },
  ],
  deliveryLog: [],
  coHunters: { meName: 'Me', friendName: 'Friend' },
  nextId: 100,
};

function loadState(): StaticState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      return JSON.parse(raw) as StaticState;
    }
  } catch {
    // ignore storage parse error
  }
  return structuredClone(DEFAULT_STATE);
}

function saveState(state: StaticState): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore storage quota error
  }
}

function parseLocality(text: string): string {
  const lower = text.toLowerCase();
  if (lower.includes('kadube') || lower.includes('cessna') || lower.includes('prestige tech')) {
    return 'Kadubeesanahalli';
  }
  if (lower.includes('panathur')) return 'Panathur';
  if (lower.includes('bellandur') || lower.includes('ecospace')) return 'Bellandur';
  if (lower.includes('marathahalli')) return 'Marathahalli';
  if (lower.includes('munnekollal')) return 'Munnekollal';
  return 'Kadubeesanahalli';
}

function parseBhk(text: string): BHKType {
  const m = text.match(/([123])\s*bhk/i);
  if (m) return `${m[1]}BHK` as BHKType;
  if (/shared|flatmate/i.test(text)) return 'Shared';
  return '2BHK';
}

function parseRent(text: string): number | null {
  const m = text.match(/rent\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*(\d{2,5})\s*(k)?/i);
  if (!m) return null;
  const val = Number(m[1]);
  return m[2] ? val * 1000 : val < 200 ? val * 1000 : val;
}

function scoreBroker(text: string): { score: number; verdict: BrokerVerdict; reasons: string[] } {
  const lower = text.toLowerCase();
  let score = 65;
  const reasons: string[] = [];
  if (/no\s*broker|zero\s*brokerage|direct\s*owner|owner\s*post/i.test(lower)) {
    score += 25;
    reasons.push('Owner / no-broker signal');
  }
  if (/brokerage\s*applicable|1\s*month\s*brokerage|contact\s*agent|commission/i.test(lower)) {
    score -= 50;
    reasons.push('Brokerage / agent keyword detected');
  }
  score = Math.max(0, Math.min(100, score));
  const verdict: BrokerVerdict =
    score >= 70 ? 'direct_owner' : score >= 45 ? 'uncertain' : 'likely_broker';
  return { score, verdict, reasons };
}

export function handleStaticFallback<T>(url: string, init?: RequestInit): T {
  const state = loadState();
  const method = (init?.method || 'GET').toUpperCase();
  const parsedUrl = new URL(url, 'https://example.local');
  const path = parsedUrl.pathname;
  const qs = parsedUrl.searchParams;
  const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};

  if (path === '/api/listings' && method === 'GET') {
    const locality = qs.get('locality');
    const bhk = qs.get('bhk');
    const maxRent = qs.get('maxRent') ? Number(qs.get('maxRent')) : null;
    const furnishing = qs.get('furnishing');
    const bachelor = qs.get('bachelorFriendly');
    const source = qs.get('source');
    const noBrokerOnly = qs.get('noBrokerOnly') !== 'false';
    const includeBrokers = qs.get('includeBrokers') === 'true';
    const minScore = qs.get('minScore') ? Number(qs.get('minScore')) : 0;
    const q = (qs.get('q') || '').trim().toLowerCase();
    const sort = qs.get('sort') || 'newest';

    let items = state.listings.filter((item) => {
      if (locality && locality !== 'All' && item.locality.toLowerCase() !== locality.toLowerCase()) {
        return false;
      }
      if (bhk && bhk !== 'All' && item.bhk !== bhk) return false;
      if (maxRent && item.monthlyRentINR && item.monthlyRentINR > maxRent) return false;
      if (furnishing && furnishing !== 'All' && item.furnishing !== furnishing) return false;
      if (bachelor === 'true' && !item.bachelorFriendly) return false;
      if (source && source !== 'All' && item.source !== source) return false;
      if (!includeBrokers && noBrokerOnly && item.noBrokerScore < 60) return false;
      if (item.noBrokerScore < minScore) return false;
      if (q && !`${item.title} ${item.rawText} ${item.locality}`.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });

    items = [...items].sort((a, b) => {
      if (sort === 'rent_asc') {
        return (a.monthlyRentINR ?? 999999) - (b.monthlyRentINR ?? 999999);
      }
      if (sort === 'score_desc') {
        return b.noBrokerScore - a.noBrokerScore;
      }
      return b.postedAt.localeCompare(a.postedAt);
    });

    return { items, total: items.length } as T;
  }

  const detailMatch = path.match(/^\/api\/listings\/(\d+)$/);
  if (detailMatch && method === 'GET') {
    const id = Number(detailMatch[1]);
    const item = state.listings.find((l) => l.id === id) ?? state.listings[0];
    const detail: ListingDetailOut = {
      ...item,
      notes: state.notes[item.id] ?? [],
      shortlistEntry: item.shortlistStatus
        ? {
            listingId: item.id,
            status: item.shortlistStatus,
            updatedBy: item.shortlistedBy ?? state.coHunters.meName,
            updatedAt: item.postedAt,
          }
        : null,
    };
    return detail as T;
  }

  const flagMatch = path.match(/^\/api\/listings\/(\d+)\/flag-broker$/);
  if (flagMatch && method === 'POST') {
    const id = Number(flagMatch[1]);
    const payload = body as unknown as FlagBrokerIn;
    const item = state.listings.find((l) => l.id === id);
    if (item) {
      item.noBrokerScore = 10;
      item.brokerVerdict = 'likely_broker';
      item.verdictReasons = [`Flagged by ${payload.flaggedBy}: ${payload.reason || 'Broker'}`];
      saveState(state);
    }
    return item as T;
  }

  if (path === '/api/ingest/manual' && method === 'POST') {
    const payload = body as unknown as ManualIngestIn;
    const id = state.nextId++;
    const locality = parseLocality(payload.rawText);
    const bhk = parseBhk(payload.rawText);
    const rent = parseRent(payload.rawText);
    const { score, verdict, reasons } = scoreBroker(payload.rawText);
    const newListing: ListingOut = {
      id,
      externalId: `manual-${id}`,
      source: payload.source,
      author: payload.author || 'Manual Import',
      sourceUrl: payload.sourceUrl || `https://manual.local/post/${id}`,
      postedAt: new Date().toISOString(),
      rawText: payload.rawText,
      title: payload.title || `${bhk} in ${locality}${rent ? ` — ₹${rent.toLocaleString('en-IN')}/mo` : ''}`,
      locality,
      bhk,
      monthlyRentINR: rent,
      depositINR: null,
      furnishing: (/fully/i.test(payload.rawText)
        ? 'fully_furnished'
        : /semi/i.test(payload.rawText)
          ? 'semi_furnished'
          : 'unknown') as FurnishingType,
      bachelorFriendly: !/family only|no bachelors/i.test(payload.rawText),
      availableFrom: 'Immediate',
      contactHints: [],
      noBrokerScore: score,
      brokerVerdict: verdict,
      verdictReasons: reasons,
      alsoPostedOn: [],
      shortlistStatus: null,
      shortlistedBy: null,
      notesCount: 0,
    };
    state.listings.unshift(newListing);
    saveState(state);
    const res: ManualIngestOut = {
      listing: newListing,
      isDuplicate: false,
      notificationsCreated: 0,
    };
    return res as T;
  }

  if (path === '/api/sync' && method === 'POST') {
    const now = new Date().toISOString();
    const res: SyncResult = {
      newListings: 0,
      duplicatesMerged: 0,
      notificationsCreated: 0,
      sourceStatuses: [
        { source: 'reddit', mode: 'fallback_replay', lastSyncedAt: now, lastError: null, postsFetched: 3 },
        { source: 'twitter', mode: 'fallback_replay', lastSyncedAt: now, lastError: null, postsFetched: 1 },
        { source: 'facebook', mode: 'fallback_replay', lastSyncedAt: now, lastError: null, postsFetched: 2 },
      ],
    };
    return res as T;
  }

  if (path === '/api/sources/status' && method === 'GET') {
    const now = new Date().toISOString();
    const statuses: SourceStatusOut[] = [
      { source: 'reddit', mode: 'fallback_replay', lastSyncedAt: now, lastError: null, postsFetched: 3 },
      { source: 'twitter', mode: 'fallback_replay', lastSyncedAt: now, lastError: null, postsFetched: 1 },
      { source: 'facebook', mode: 'fallback_replay', lastSyncedAt: now, lastError: null, postsFetched: 2 },
    ];
    return statuses as T;
  }

  if (path === '/api/shortlist' && method === 'GET') {
    const status = qs.get('status');
    const addedBy = qs.get('addedBy');
    const items = state.listings.filter((l) => {
      if (!l.shortlistStatus) return false;
      if (status && l.shortlistStatus !== status) return false;
      if (addedBy && l.shortlistedBy !== addedBy) return false;
      return true;
    });
    return items as T;
  }

  const slMatch = path.match(/^\/api\/shortlist\/(\d+)$/);
  if (slMatch && method === 'PUT') {
    const id = Number(slMatch[1]);
    const payload = body as unknown as ShortlistEntryIn;
    const item = state.listings.find((l) => l.id === id);
    if (item) {
      item.shortlistStatus = payload.status as ShortlistStatus;
      item.shortlistedBy = payload.updatedBy;
      saveState(state);
    }
    const entry: ShortlistEntryOut = {
      listingId: id,
      status: payload.status,
      updatedBy: payload.updatedBy,
      updatedAt: new Date().toISOString(),
    };
    return entry as T;
  }

  if (slMatch && method === 'DELETE') {
    const id = Number(slMatch[1]);
    const item = state.listings.find((l) => l.id === id);
    if (item) {
      item.shortlistStatus = null;
      item.shortlistedBy = null;
      saveState(state);
    }
    return { deleted: true } as DeleteResult as T;
  }

  const noteMatch = path.match(/^\/api\/listings\/(\d+)\/notes$/);
  if (noteMatch && method === 'POST') {
    const listingId = Number(noteMatch[1]);
    const payload = body as unknown as NoteIn;
    const note: NoteOut = {
      id: state.nextId++,
      listingId,
      author: payload.author,
      content: payload.content,
      createdAt: new Date().toISOString(),
    };
    state.notes[listingId] = [...(state.notes[listingId] ?? []), note];
    const item = state.listings.find((l) => l.id === listingId);
    if (item) item.notesCount = state.notes[listingId].length;
    saveState(state);
    return note as T;
  }

  if (path === '/api/alerts' && method === 'GET') {
    return state.alerts as T;
  }

  if (path === '/api/alerts' && method === 'POST') {
    const payload = body as unknown as AlertRuleIn;
    const now = new Date().toISOString();
    const rule: AlertRuleOut = {
      ...payload,
      id: state.nextId++,
      createdAt: now,
      updatedAt: now,
    };
    state.alerts.unshift(rule);
    saveState(state);
    return rule as T;
  }

  const alertMatch = path.match(/^\/api\/alerts\/(\d+)$/);
  if (alertMatch && method === 'PATCH') {
    const id = Number(alertMatch[1]);
    const payload = body as unknown as AlertRuleUpdate;
    const rule = state.alerts.find((a) => a.id === id);
    if (rule) {
      Object.assign(rule, payload, { updatedAt: new Date().toISOString() });
      saveState(state);
    }
    return rule as T;
  }

  if (alertMatch && method === 'DELETE') {
    const id = Number(alertMatch[1]);
    state.alerts = state.alerts.filter((a) => a.id !== id);
    saveState(state);
    return { deleted: true } as DeleteResult as T;
  }

  if (path === '/api/notifications' && method === 'GET') {
    const unreadOnly = qs.get('unreadOnly') === 'true';
    const items = unreadOnly
      ? state.notifications.filter((n) => !n.isRead)
      : state.notifications;
    const unreadCount = state.notifications.filter((n) => !n.isRead).length;
    return { items, unreadCount } as NotificationsListOut as T;
  }

  const readMatch = path.match(/^\/api\/notifications\/(\d+)\/read$/);
  if (readMatch && method === 'PATCH') {
    const id = Number(readMatch[1]);
    const notif = state.notifications.find((n) => n.id === id);
    if (notif) {
      notif.isRead = true;
      saveState(state);
    }
    return notif as T;
  }

  if (path === '/api/notifications/read-all' && method === 'POST') {
    let updated = 0;
    for (const n of state.notifications) {
      if (!n.isRead) {
        n.isRead = true;
        updated += 1;
      }
    }
    saveState(state);
    return { updated } as ReadAllNotificationsOut as T;
  }

  if (path === '/api/notifications/delivery-log' && method === 'GET') {
    return state.deliveryLog as T;
  }

  if (path === '/api/co-hunters' && method === 'GET') {
    return state.coHunters as T;
  }

  if (path === '/api/co-hunters' && method === 'PUT') {
    const payload = body as unknown as CoHuntersIn;
    state.coHunters = { meName: payload.meName, friendName: payload.friendName };
    saveState(state);
    return state.coHunters as T;
  }

  return {} as T;
}

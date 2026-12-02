export type SourceType = 'facebook' | 'twitter' | 'reddit' | 'telegram' | 'manual';
export type BHKType = '1BHK' | '2BHK' | '3BHK' | 'Shared' | 'Unknown';
export type FurnishingType =
  | 'fully_furnished'
  | 'semi_furnished'
  | 'unfurnished'
  | 'unknown';
export type BrokerVerdict = 'direct_owner' | 'uncertain' | 'likely_broker';
export type ShortlistStatus = 'Interested' | 'Contacted' | 'Visited' | 'Rejected';
export type AdapterMode = 'live' | 'fallback_replay' | 'manual_only';
export type ListingSort = 'newest' | 'rent_asc' | 'score_desc';

export interface AlsoPostedOn {
  source: string;
  sourceUrl: string;
}

export interface ShortlistEntryIn {
  status: ShortlistStatus;
  updatedBy: string;
}

export interface ShortlistEntryOut {
  listingId: number;
  status: ShortlistStatus;
  updatedBy: string;
  updatedAt: string;
}

export interface NoteIn {
  author: string;
  content: string;
}

export interface NoteOut {
  id: number;
  listingId: number;
  author: string;
  content: string;
  createdAt: string;
}

export interface ListingOut {
  id: number;
  externalId: string;
  source: SourceType;
  author: string;
  sourceUrl: string;
  postedAt: string;
  rawText: string;
  title: string;
  locality: string;
  bhk: BHKType;
  monthlyRentINR: number | null;
  depositINR: number | null;
  furnishing: FurnishingType;
  bachelorFriendly: boolean;
  availableFrom: string | null;
  contactHints: string[];
  noBrokerScore: number;
  brokerVerdict: BrokerVerdict;
  verdictReasons: string[];
  alsoPostedOn: AlsoPostedOn[];
  shortlistStatus: ShortlistStatus | null;
  shortlistedBy: string | null;
  notesCount: number;
}

export interface ListingDetailOut extends ListingOut {
  notes: NoteOut[];
  shortlistEntry: ShortlistEntryOut | null;
}

export interface ListingsListOut {
  items: ListingOut[];
  total: number;
}

export interface FlagBrokerIn {
  reason?: string | null;
  flaggedBy: string;
}

export interface ManualIngestIn {
  source: SourceType;
  rawText: string;
  sourceUrl?: string | null;
  author?: string | null;
  title?: string | null;
}

export interface ManualIngestOut {
  listing: ListingOut;
  isDuplicate: boolean;
  notificationsCreated: number;
}

export interface SyncRequest {
  sources?: string[] | null;
}

export interface SourceStatusOut {
  source: string;
  mode: AdapterMode;
  lastSyncedAt: string | null;
  lastError: string | null;
  postsFetched: number;
}

export interface SyncResult {
  newListings: number;
  duplicatesMerged: number;
  notificationsCreated: number;
  sourceStatuses: SourceStatusOut[];
}

export interface CoHuntersIn {
  meName: string;
  friendName: string;
}

export interface CoHuntersOut {
  meName: string;
  friendName: string;
}

export interface AlertRuleIn {
  name: string;
  localities: string[];
  bhk: string[];
  maxRentINR: number | null;
  maxDepositINR: number | null;
  minNoBrokerScore: number;
  bachelorFriendlyOnly: boolean;
  furnishing: string[];
  sources: string[];
  webhookUrl: string | null;
  digestEnabled: boolean;
  active: boolean;
}

export interface AlertRuleUpdate {
  name?: string;
  localities?: string[];
  bhk?: string[];
  maxRentINR?: number | null;
  maxDepositINR?: number | null;
  minNoBrokerScore?: number;
  bachelorFriendlyOnly?: boolean;
  furnishing?: string[];
  sources?: string[];
  webhookUrl?: string | null;
  digestEnabled?: boolean;
  active?: boolean;
}

export interface AlertRuleOut extends AlertRuleIn {
  id: number;
  createdAt: string;
  updatedAt: string;
}

export interface NotificationOut {
  id: number;
  ruleId: number;
  ruleName: string | null;
  listingId: number;
  listingTitle: string | null;
  locality: string | null;
  monthlyRentINR: number | null;
  noBrokerScore: number | null;
  message: string;
  isRead: boolean;
  createdAt: string;
}

export interface NotificationsListOut {
  items: NotificationOut[];
  unreadCount: number;
}

export interface ReadAllNotificationsOut {
  updated: number;
}

export interface DeleteResult {
  deleted: boolean;
}

export interface DeliveryLogOut {
  id: number;
  notificationId: number | null;
  ruleId: number | null;
  channel: string;
  status: string;
  target: string | null;
  detail: string | null;
  createdAt: string;
}

export interface ListingQueryParams {
  locality?: string;
  bhk?: string;
  maxRent?: number;
  maxDeposit?: number;
  furnishing?: string;
  bachelorFriendly?: boolean;
  source?: string;
  noBrokerOnly?: boolean;
  minScore?: number;
  q?: string;
  sort?: ListingSort;
  includeBrokers?: boolean;
}

export interface ShortlistQueryParams {
  status?: ShortlistStatus;
  addedBy?: string;
}

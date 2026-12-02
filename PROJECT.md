# Project: Kadubeesanahalli 2BHK Flat-Hunting Notifier (No-Broker)

## Architecture
A single-origin full-stack web application for two friends ("Me" & "Friend") hunting for a **2BHK flat in Kadubeesanahalli, Bangalore** (and nearby ORR/East Bangalore localities) without brokers, aggregating listings from **Facebook, Twitter/X, and Reddit**.

- **Backend**: Python 3.12 + **FastAPI** + **Uvicorn** on port `8000`, using **SQLite 3 (with FTS5)** at `data/flats.db` and an in-process `asyncio` background sync loop inside FastAPI `lifespan`.
- **Ingestion & Scoring Pipeline**: Pluggable `SourceAdapter` layer (`RedditAdapter`, `TwitterAdapter`, `FacebookAdapter`, `ReplayFeedAdapter`, `ManualImportAdapter`) running in `auto` mode (attempts live/configured endpoints with short timeout, falls back deterministically to `ReplayFeedAdapter` + `ManualImportAdapter` when blocked/unconfigured). Every post—live, replayed, webhooked, or manually imported—flows through the exact same normalization, fuzzy locality matcher (`kadubesanhalli` → `Kadubeesanahalli`), negation-aware `noBrokerScore` (`0–100`) engine, cross-platform deduplicator, SQLite FTS5 storage, and alert rule evaluator.
- **Frontend**: **React 18 + TypeScript + Vite + Vanilla CSS** (strictly following `web-app-development` skill: Vanilla CSS, warm light-mode editorial aesthetic, no TailwindCSS, no dashboard/card-nesting clichés, semantic HTML5, unique element IDs). Built to `frontend/dist` and served statically by FastAPI on port `8000` (with Vite dev proxy `/api -> http://127.0.0.1:8000`).
- **Testing**: `pytest` + `httpx` for backend unit/API tests; `playwright` (Chromium via `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`) for browser E2E tests.

## Code Layout
```text
/home/antigravity/
├── PROJECT.md
├── TEST_INFRA.md                  # Created by E2E Testing Track
├── TEST_READY.md                  # Created by E2E Testing Track when suite is ready
├── .gitignore                     # Excludes .agents/, .gemini/, .venv/, data/, node_modules/, dist/, dotfiles
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI app, lifespan scheduler, static frontend mount
│   │   ├── db.py                  # SQLite schema, FTS5 virtual table, seed & repository functions
│   │   ├── models.py              # Pydantic v2 request/response & domain schemas
│   │   ├── parser.py              # Locality fuzzy matcher, BHK/rent/deposit/furnishing/contact extraction
│   │   ├── broker_scorer.py       # Negation-aware 0-100 noBrokerScore, reasons, phone/author frequency check
│   │   ├── deduplicator.py        # Cross-platform fingerprinting & merging (alsoPostedOn)
│   │   ├── alerts.py              # Alert rule matcher, notification generator, webhook/digest delivery log
│   │   ├── scheduler.py           # In-process asyncio periodic sync & sync status tracking
│   │   ├── sources/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # SourceAdapter protocol & RawSocialPost model
│   │   │   ├── reddit.py          # Reddit public JSON/RSS + optional OAuth2 + fallback
│   │   │   ├── twitter.py         # Twitter/X v2 / Nitter RSS + fallback
│   │   │   ├── facebook.py        # Facebook webhook/manual + fallback
│   │   │   └── replay_data.py     # Deterministic realistic Bangalore/Kadubeesanahalli social posts
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── listings.py        # /api/listings, /api/listings/{id}, flag-broker
│   │       ├── ingest.py          # /api/sync, /api/ingest/manual, /api/ingest/webhook, /api/sources/status
│   │       ├── alerts.py          # /api/alerts CRUD, /api/notifications, /api/notifications/delivery-log
│   │       └── shortlist.py       # /api/shortlist, /api/listings/{id}/notes, /api/co-hunters
├── frontend/
│   ├── package.json
│   ├── index.html
│   ├── vite.config.ts
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api.ts                 # Typed API client
│       ├── types.ts               # Shared TS interfaces
│       ├── styles/
│       │   └── index.css          # Vanilla CSS design system (tokens, layout, responsive, no clichés)
│       └── components/
│           ├── Header.tsx         # Brand, nav (Discover/Shortlist/Alerts), Co-Hunter switcher, Sync, Bell
│           ├── FilterBar.tsx      # Kadubeesanahalli 2BHK preset + multi-faceted filters
│           ├── ListingCard.tsx    # Clean 2-level card with source badge, broker verdict, metadata, actions
│           ├── ListingDrawer.tsx  # Full post, broker score breakdown, status, Friend Notes thread
│           ├── ManualImportModal.tsx # Paste FB/X/Reddit post or URL to ingest through pipeline
│           ├── ShortlistView.tsx  # Shared shortlist with status & contributor filters
│           ├── AlertsView.tsx     # Alert rules CRUD, browser notification opt-in, delivery log
│           └── NotificationDrawer.tsx # Unread feed, mark read / read-all, jump to listing
├── tests/
│   ├── unit/                      # Backend unit & API tests (pytest + httpx)
│   └── e2e/                       # Opaque-box E2E test suite (owned by E2E Testing Track)
└── data/                          # Runtime SQLite DB (flats.db)
```

## Feature Inventory
Every Survey feature assigned a milestone (none unassigned).

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | SQLite Schema & FTS5 Search | Persistent `listings`, `alert_rules`, `notifications`, `delivery_logs`, `shortlist_entries`, `notes`, `ingest_runs`, `flagged_contacts` + FTS5 full-text index | M1 | survey-1,2,3 |
| 2 | Pluggable Social Adapters & Replay | `RedditAdapter`, `TwitterAdapter`, `FacebookAdapter` with `auto` fallback to deterministic `ReplayFeedAdapter` + `ManualImportAdapter` | M1 | survey-2 |
| 3 | Fuzzy Locality & Metadata Parser | Normalizes `"kadubesanhalli"` → `Kadubeesanahalli` + ORR hubs; extracts BHK, rent vs deposit, furnishing, bachelor/friends preference, availability, contact | M1 | survey-2,3 |
| 4 | Negation-Aware No-Broker Scorer | `0–100` `noBrokerScore` (`direct_owner` / `uncertain` / `likely_broker`), explainable `verdictReasons[]`, multi-post phone/author frequency penalty | M1 | survey-2,3 |
| 5 | Cross-Platform Deduplicator | Merges cross-posted FB/X/Reddit listings by phone+locality+BHK or text Jaccard similarity, preserving `alsoPostedOn[]` | M1 | survey-2 |
| 6 | Listings Search & Filter API | `GET /api/listings` (locality, BHK, maxRent, maxDeposit, furnishing, bachelorFriendly, source, noBrokerOnly, minScore, q, sort), `GET /api/listings/{id}`, `POST /api/listings/{id}/flag-broker` | M2 | survey-2,3 |
| 7 | Sync Engine & Manual/Webhook Ingest | `POST /api/sync` (all or per-source), `POST /api/ingest/manual`, `POST /api/ingest/webhook`, `GET /api/sources/status`, in-process `asyncio` scheduler | M2 | survey-1,2,3 |
| 8 | Alert Rules & Multi-Channel Notifier API | Pre-seeded Kadubeesanahalli 2BHK No-Broker rule; `/api/alerts` CRUD; rule evaluator on new listings; `/api/notifications` + `delivery_logs` (in-app, webhook, digest simulation) | M2 | survey-2,3 |
| 9 | Co-Hunter Shortlist & Notes API | `/api/shortlist` status pipeline (`Interested`, `Contacted`, `Visited`, `Rejected`), `/api/listings/{id}/notes` with `Me`/`Friend` author attribution, `/api/co-hunters` profile names | M2 | survey-3 |
| 10 | Vanilla CSS Editorial UI & Discover Feed | Responsive React+TS+Vanilla CSS app (`web-app-development` compliant), `Kadubeesanahalli 2BHK • No Broker` quick preset, multi-faceted FilterBar, 2-level ListingCards, ListingDrawer with broker breakdown | M3 | survey-3 |
| 11 | Manual Post/URL Import UI | Modal/form to paste a Facebook/Twitter/Reddit post + URL and ingest it live through the parser/scorer/alert pipeline | M3 | survey-2 |
| 12 | Notifier & Sync Controls UI | Alert Rules CRUD view, Notification Bell with unread badge, NotificationDrawer (mark read / read-all / jump), Browser Notification opt-in + test button, Delivery Log view, Sync Sources button + status | M4 | survey-2,3 |
| 13 | Co-Hunter Shortlist & Notes UI | Co-Hunter switcher (`Me` / `Friend`), Shared Shortlist view with status/contributor filters, status transitions, and collaborative notes thread in ListingDrawer | M4 | survey-3 |
| 14 | Full E2E Suite & Tier 5 Hardening | Pass 100% of E2E Testing Track Tiers 1–4 + Tier 5 adversarial white-box coverage hardening | M5 | survey-1,2,3 |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Backend Core: Storage, Ingestion, Parser, Scorer & Dedup | `backend/pyproject.toml`, `.venv` setup, `.gitignore`, `db.py`, `models.py`, `parser.py`, `broker_scorer.py`, `deduplicator.py`, `sources/*`, unit tests | none | DONE (10/10 pytest, Gate PASS) |
| M2 | Backend API, Sync Engine & Alert/Shortlist System | `main.py`, `alerts.py`, `scheduler.py`, `api/listings.py`, `api/ingest.py`, `api/alerts.py`, `api/shortlist.py`, API integration tests | M1 | DONE (15/15 pytest, Gate PASS) |
| M3 | Frontend Foundation, Vanilla CSS & Discover Feed | `frontend/` Vite+React+TS scaffold, `styles/index.css`, `Header`, `FilterBar`, `ListingCard`, `ListingDrawer`, `ManualImportModal`, FastAPI static mount | M2 | DONE (build+15/15 pytest, Gate PASS) |
| M4 | Frontend Notifier, Sync Controls & Co-Hunter Shortlist | `AlertsView`, `NotificationDrawer`, `ShortlistView`, Co-Hunter switcher, browser notifications, full UI integration | M3 | DONE (build+15/15 pytest+Playwright, Gate PASS) |
| M5 | Final Milestone: E2E Pass (Tiers 1–4) & Tier 5 Hardening | Pass 100% of `TEST_READY.md` E2E suite (Tiers 1–4) + Tier 5 adversarial hardening | M4, E2E Track | IN_PROGRESS (Phase 1: Tiers 1-4) |

## Interface Contracts

### 1. Canonical Listing Schema (`ListingOut`)
- `id`: `int`
- `externalId`: `str`
- `source`: `"facebook" | "twitter" | "reddit" | "manual"`
- `author`: `str`
- `sourceUrl`: `str`
- `postedAt`: `str` (ISO-8601 UTC)
- `rawText`: `str`
- `title`: `str`
- `locality`: `str` (canonical, e.g., `"Kadubeesanahalli"`, `"Bellandur"`, `"Panathur"`, `"Marathahalli"`)
- `bhk`: `"1BHK" | "2BHK" | "3BHK" | "Shared" | "Unknown"`
- `monthlyRentINR`: `int | null`
- `depositINR`: `int | null`
- `furnishing`: `"fully_furnished" | "semi_furnished" | "unfurnished" | "unknown"`
- `bachelorFriendly`: `bool`
- `availableFrom`: `str | null`
- `contactHints`: `list[str]`
- `noBrokerScore`: `int` (0–100)
- `brokerVerdict`: `"direct_owner" | "uncertain" | "likely_broker"` (`>=75` direct_owner, `50-74` uncertain, `<50` likely_broker)
- `verdictReasons`: `list[str]`
- `alsoPostedOn`: `list[{ "source": str, "sourceUrl": str }]`
- `shortlistStatus`: `"Interested" | "Contacted" | "Visited" | "Rejected" | null`
- `shortlistedBy`: `str | null`
- `notesCount`: `int`

### 2. REST API Endpoints (`/api/*`)
- `GET /api/health` -> `{ "status": "ok" }`
- `GET /api/listings` -> query params: `locality`, `bhk`, `maxRent`, `maxDeposit`, `furnishing`, `bachelorFriendly`, `source`, `noBrokerOnly` (bool), `minScore` (int), `q`, `sort` (`newest` | `rent_asc` | `score_desc`), `includeBrokers` (bool) -> `{ "items": ListingOut[], "total": int }`
- `GET /api/listings/{id}` -> `ListingDetailOut` (includes `notes[]`, `shortlistEntry`)
- `POST /api/listings/{id}/flag-broker` -> `{ "reason"?: str, "flaggedBy": str }` -> blacklists phone/author, recalculates score -> `ListingOut`
- `POST /api/sync` -> `{ "sources"?: str[] }` -> `{ "newListings": int, "duplicatesMerged": int, "notificationsCreated": int, "sourceStatuses": ... }`
- `POST /api/ingest/manual` -> `{ "source": "facebook"|"twitter"|"reddit", "rawText": str, "sourceUrl"?: str, "author"?: str }` -> `{ "listing": ListingOut, "isDuplicate": bool, "notificationsCreated": int }`
- `POST /api/ingest/webhook` -> same payload for automated push
- `GET /api/sources/status` -> per-source adapter mode (`live` | `fallback_replay` | `manual_only`), lastSyncedAt, lastError
- `GET /api/alerts` -> `AlertRuleOut[]`
- `POST /api/alerts` -> create rule -> `AlertRuleOut` (201)
- `PATCH /api/alerts/{id}` -> update/toggle `active` -> `AlertRuleOut`
- `DELETE /api/alerts/{id}` -> `{ "deleted": true }`
- `GET /api/notifications` -> `{ "items": NotificationOut[], "unreadCount": int }`
- `PATCH /api/notifications/{id}/read` -> `NotificationOut`
- `POST /api/notifications/read-all` -> `{ "updated": int }`
- `GET /api/notifications/delivery-log` -> `DeliveryLogOut[]`
- `GET /api/shortlist` -> query params: `status`, `addedBy` -> `ListingOut[]`
- `PUT /api/shortlist/{listingId}` -> `{ "status": "Interested"|"Contacted"|"Visited"|"Rejected", "updatedBy": str }` -> `ShortlistEntryOut`
- `DELETE /api/shortlist/{listingId}` -> `{ "deleted": true }`
- `POST /api/listings/{listingId}/notes` -> `{ "author": str, "content": str }` -> `NoteOut` (201)
- `GET /api/co-hunters` & `PUT /api/co-hunters` -> `{ "meName": str, "friendName": str }`

### 3. Single-Origin Serving
- FastAPI serves `/api/*` and mounts `frontend/dist` at `/` (with SPA fallback to `index.html` for non-API routes) on `http://127.0.0.1:8000`.

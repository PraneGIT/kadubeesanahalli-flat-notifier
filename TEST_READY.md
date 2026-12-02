# E2E Test Suite Ready (`TEST_READY.md`)

The independent opaque-box E2E test suite for **Kadubeesanahalli 2BHK Flat-Hunting Notifier (No-Broker)** is ready under `tests/e2e/`.

## 1. Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `BASE_URL` | `http://127.0.0.1:8000` | Single-origin FastAPI + static React UI base URL |
| `PLAYWRIGHT_BROWSERS_PATH` | `/opt/ms-playwright` | Path to preinstalled Playwright Chromium binary |
| `E2E_REQUIRE_SERVER` | `0` | Set to `1` in CI / Milestone M5 so unreachable server or unmounted UI fails instead of skipping |
| `E2E_HEADLESS` | `1` | Set to `0` to run Chromium headed for local debugging |

## 2. Exact Test Runner Commands

### Run Full E2E Suite (against running server on port 8000)
```bash
PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
E2E_REQUIRE_SERVER=1 \
BASE_URL=http://127.0.0.1:8000 \
/home/antigravity/.venv/bin/pytest tests/e2e/ -v
```

### Run by Tier or Layer
```bash
# API tests only (Tiers 1, 2, 3)
/home/antigravity/.venv/bin/pytest tests/e2e/ -m api -v

# Playwright UI tests only (Tiers 1, 2, 4)
PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
/home/antigravity/.venv/bin/pytest tests/e2e/ -m ui -v

# Specific Tier
PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
/home/antigravity/.venv/bin/pytest tests/e2e/ -m tier4 -v
```

### Static & Collection Verification
```bash
/home/antigravity/.venv/bin/pytest --collect-only tests/e2e/ -q
/opt/pipx/bin/ruff check tests/e2e/
/home/antigravity/.venv/bin/python -m compileall -q tests/e2e/
```

## 3. Coverage Summary

| Tier | Description | Test Count |
|------|-------------|------------|
| Tier 1 (`tier1`) | Core Feature Coverage (Features #1–#13) | 70 |
| Tier 2 (`tier2`) | Boundary, Corner Cases, Security & Responsive | 72 |
| Tier 3 (`tier3`) | Cross-Feature Pipeline Combinations | 7 |
| Tier 4 (`tier4`) | Real-World Chromium + API User Journeys | 6 |
| **Total** | **12 Test Modules** | **155** |

## 4. Feature Inventory Checklist
- [x] #1 SQLite Schema & FTS5 Search (`test_api_storage_sync.py`)
- [x] #2 Pluggable Social Adapters & Replay (`test_api_storage_sync.py`)
- [x] #3 Fuzzy Locality & Metadata Parser (`test_api_parser_scorer.py`)
- [x] #4 Negation-Aware No-Broker Scorer (`test_api_parser_scorer.py`)
- [x] #5 Cross-Platform Deduplicator (`test_api_dedup.py`)
- [x] #6 Listings Search & Filter API (`test_api_listings.py`)
- [x] #7 Sync Engine & Manual/Webhook Ingest (`test_api_storage_sync.py`)
- [x] #8 Alert Rules & Multi-Channel Notifier API (`test_api_alerts.py`)
- [x] #9 Co-Hunter Shortlist & Notes API (`test_api_shortlist.py`)
- [x] #10 Vanilla CSS Editorial UI & Discover Feed (`test_ui_discover.py`)
- [x] #11 Manual Post/URL Import UI (`test_ui_manual_import.py`)
- [x] #12 Notifier & Sync Controls UI (`test_ui_notifier_sync.py`)
- [x] #13 Co-Hunter Shortlist & Notes UI (`test_ui_shortlist.py`)
- [x] #14 Full E2E Suite Readiness (`tests/e2e/`, `TEST_INFRA.md`, `TEST_READY.md`)

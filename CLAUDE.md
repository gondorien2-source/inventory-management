# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Factory Inventory Management System Demo with GitHub integration - Full-stack application with Vue 3 frontend, Python FastAPI backend, and in-memory mock data (no database).

> ⚠️ **This repository and any fork you create are PUBLIC.** Do not commit credentials, internal hostnames, or private registry URLs. `client/.npmrc` pins the public npm registry and `client/package-lock.json` is gitignored to prevent locally-configured registries from leaking into commits — leave both in place.

## Critical Tool Usage Rules

### Subagents
Use the Task tool with these specialized subagents for appropriate tasks:

- **vue-expert**: Use for Vue 3 frontend features, UI components, styling, and client-side functionality
  - Examples: Creating components, fixing reactivity issues, performance optimization, complex state management
  - **MANDATORY RULE: ANY time you need to create or significantly modify a .vue file, you MUST delegate to vue-expert**
- **code-reviewer**: Use after writing significant code to review quality and best practices
- **Explore**: Use for understanding codebase structure, searching for patterns, or answering questions about how components work
- **general-purpose**: Use for complex multi-step tasks or when other agents don't fit

### Skills
- **backend-api-test** skill: Use when writing or modifying tests in `tests/backend` directory with pytest and FastAPI TestClient

### MCP Tools
- **ALWAYS use GitHub MCP tools** (`mcp__github__*`) for ALL GitHub operations
  - Exception: Local branches only - use `git checkout -b` instead of `mcp__github__create_branch`
- **ALWAYS use Playwright MCP tools** (`mcp__playwright__*`) for browser testing
  - Test against: `http://localhost:3000` (frontend), `http://localhost:8001` (API)

### Code Comments
- Always document non-obvious logic changes with comments

## Stack
- **Frontend**: Vue 3 + Composition API + Vite (port 3000)
- **Backend**: Python FastAPI (port 8001)
- **Data**: JSON files in `server/data/` loaded via `server/mock_data.py`

## Commands

Requires `uv` (Python >=3.11) and Node `^20.19 || >=22.12`. The GitHub/Playwright MCP servers in `.mcp.json` launch via `npx`, so they fail to connect if Node is missing.

```bash
./scripts/start.sh / ./scripts/stop.sh     # both servers (or the /start, /stop commands)

cd server && uv sync && uv run python main.py   # backend :8001, docs at /docs
cd client && npm install && npm run dev         # frontend :3000
cd client && npm run build                      # production build -> client/dist/
```

Tests (backend only; there are no frontend tests and no linter is configured). `tests/` has no pyproject of its own, so run pytest through the server's environment; `cd tests && uv run pytest` fails:

```bash
cd server && uv run pytest ../tests                       # all tests
cd server && uv run pytest ../tests/backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory
```

`tests/backend/conftest.py` puts `server/` on `sys.path` and imports `main.app` into a `TestClient` fixture named `client`. `tests/README.md` lists a `test_orders.py` that does not exist.

## Architecture

**Filter System**: 4 filters (Time Period, Warehouse, Category, Order Status) apply to all data via query params
**Data Flow**: Vue filters → `client/src/api.js` → FastAPI → In-memory filtering → Pydantic validation → Computed properties
**Reactivity**: Raw data in refs (`allOrders`, `inventoryItems`), derived data in computed properties

- **Shared state is module-level singletons.** `useFilters`, `useI18n` and `useAuth` declare their refs outside the exported function, so every component shares one instance. `FilterBar.vue` writes the filter refs; views watch them and call `getCurrentFilters()`, which maps `selectedLocation` → `warehouse` and `selectedPeriod` → `month`. The value `'all'` means "no filter" at every layer: `api.js` omits it and the backend skips it.
- **Backend is a single file.** `server/main.py` holds the Pydantic models, the `apply_filters` / `filter_by_month` helpers and all routes. `mock_data.py` loads `server/data/*.json` once at import time, and nothing is persisted. `month` accepts `YYYY-MM` or a quarter key from `QUARTER_MAP`, which is hard-coded to `Q1-2025`…`Q4-2025`. Month filtering is a substring match on `order_date`. `server/generate_data.py` regenerates the JSON data.
- **i18n and currency.** UI strings go through `t('section.key')` from `useI18n`, with locales in `client/src/locales/en.js` and `ja.js` (English is the fallback). Locale is stored in `localStorage` under `app-locale`. Switching to `ja` also switches currency to JPY: format money with `formatCurrency` in `client/src/utils/currency.js`, which converts at a fixed rate of 150. Add new strings to both locale files.
- **Client/server drift.** `api.js` calls `/api/tasks` (used in `App.vue`) and `/api/purchase-orders`, but neither route exists in `main.py`. `views/Backlog.vue` exists but has no route in `client/src/main.js`.
- `client/CLAUDE.md` and `server/CLAUDE.md` hold per-side conventions.

## API Endpoints
- `GET /api/inventory` - Filters: warehouse, category
- `GET /api/orders` - Filters: warehouse, category, status, month
- `GET /api/dashboard/summary` - All filters
- `GET /api/demand`, `/api/backlog` - No filters
- `GET /api/spending/*` - Summary, monthly, categories, transactions
- `GET /api/inventory/{id}`, `/api/orders/{id}` - 404 if missing
- `GET /api/reports/quarterly`, `/api/reports/monthly-trends` - computed from orders
- `GET /api/restocking/recommendations?budget=` - greedy pick of demand-forecast items within budget (uses `unit_cost`, `lead_time_days` in `demand_forecasts.json`)
- `GET`/`POST /api/restocking-orders` - submitted restocking orders, kept in a server-memory list (reset on restart, separate from `/api/orders`)

## Common Issues
1. Use unique keys in v-for (not `index`) - use `sku`, `month`, etc.
2. Validate dates before `.getMonth()` calls
3. Update Pydantic models when changing JSON data structure
4. Inventory filters don't support month (no time dimension)
5. Revenue goals: $800K/month single, $9.6M YTD all months

## File Locations
- Views: `client/src/views/*.vue`
- API Client: `client/src/api.js`
- Backend: `server/main.py`, `server/mock_data.py`
- Data: `server/data/*.json`
- Styles: `client/src/App.vue`

## Design System
- Colors: Slate/gray (#0f172a, #64748b, #e2e8f0)
- Status: green/blue/yellow/red
- Charts: Custom SVG, CSS Grid for layouts
- No emojis in UI

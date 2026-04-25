# Architecture

This project is organized around three products: corn, rice, and palm oil. Shared tooling lives in `core/`; product-specific raw data, cleaned data, reports, and strategy logic live under each product directory.

## Directory Contract

```text
core/
  ingestion/
    report_downloader.py
  preprocessing/
  backtesting/
  signals/
  risk/
  utils/

corn/
  data/raw/
  data/cleaned/
  data/preprocessed/
  reports/
  strategies/

rice/
  data/raw/
  data/cleaned/
  data/preprocessed/
  reports/
  strategies/

palm_oil/
  data/raw/
  data/cleaned/
  data/preprocessed/
  reports/
  strategies/
```

## Core Data Rules

Every dataset must carry both economic time and availability time:

- `event_ts`: when the real-world event or observation applies.
- `release_ts`: when the data became public.
- `ingested_at`: when our system fetched it.
- `effective_ts`: first timestamp at which a strategy is allowed to use it.
- `source_url` and `source_version`: provenance.
- `revision_id`: report/version identifier when values can be revised.

Backtests must join features using `effective_ts <= decision_ts`. Never join monthly or weekly data by calendar date alone.

## Raw, Cleaned, Preprocessed

- `raw/`: immutable source downloads or API responses. Do not manually edit.
- `cleaned/`: parsed tables with units normalized and source metadata preserved.
- `preprocessed/`: model-ready features, futures curves, aligned panels, and labels.

If a report is converted from PDF to text/CSV, store the original in `reports/` and derived structured outputs in `data/cleaned/`.

Raw files may be reliable source downloads, proxy market data, or seed/reference tables. Proxy and seed files must be explicitly labeled in product docs and must not be promoted into `cleaned/` or `preprocessed/` until their source, coverage, units, and `effective_ts` rules pass audit. Continuous futures proxies from Yahoo-style sources are directional research inputs only; executable futures strategies require contract-level exchange or broker data.

## Ingestion Manifests

Use `uv run python` for project scripts so ingestion, preprocessing, backtests, and notebooks share the same locked environment.

Public report downloads are driven by product manifests, starting with `corn/reports/report_manifest.json`.
Each row must include `id`, `url`, `path`, `source`, `release_ts`, `category`, and `strategy_use`.

Use:

```bash
uv run python core/ingestion/report_downloader.py corn/reports/report_manifest.json --root . --replace-metadata-log
```

Use `--backend curl` for official sites that hang on Python `urllib`, such as some USDA historical CSV/ZIP endpoints.
The metadata log records status, URL, local path, `release_ts`, `ingested_at`, size, and SHA-256. Keep this log clean enough to audit what was actually available locally before parsing.

Palm oil uses the same pattern:

```bash
uv run python core/ingestion/build_palm_oil_manifest.py --root . --start-year 2006
uv run python core/ingestion/report_downloader.py palm_oil/reports/report_manifest.json --root . --replace-metadata-log --backend curl
uv run python core/ingestion/report_downloader.py palm_oil/reports/historical_manifest.json --root . --replace-metadata-log --backend curl
uv run python core/preprocessing/build_palm_oil_market_panels.py --root .
uv run python core/ingestion/audit_palm_oil_data.py --root . --output palm_oil/data/preprocessed/palm_oil_coverage.json
```

Do not treat a manifest as available data. A product is only backtest-ready when the matching `*.downloaded.jsonl` audit has no critical failures and the product coverage review says the minimum trading-data gates are met.

Rice uses the same pattern:

```bash
uv run python core/ingestion/build_rice_manifest.py --root . --start-year 2006
uv run python core/ingestion/report_downloader.py rice/reports/report_manifest.json --root . --replace-metadata-log --backend curl
uv run python core/ingestion/report_downloader.py rice/reports/historical_manifest.json --root . --replace-metadata-log --backend curl
uv run python core/preprocessing/build_rice_market_panels.py --root .
uv run python core/preprocessing/build_rice_fundamental_panels.py --root .
uv run python core/ingestion/audit_rice_data.py --root . --output rice/data/preprocessed/rice_coverage.json
```

## Backtest Rules

- Use real contracts for calendar spread strategies. Continuous futures are allowed for directional research only.
- Specify roll rule explicitly: volume, open interest, fixed calendar, or first-notice-date-aware.
- Include commissions, bid-ask, slippage, limit-move behavior, FX conversion, and contract multipliers.
- Rice strategies need stricter liquidity filters than corn and FCPO.
- Weather backtests must distinguish observations from forecasts. Historical observed weather cannot substitute for forecasts that were unavailable at the decision time.
- Event studies must use official release timestamps and should test `0d`, `1d`, `3d`, `5d`, and `20d` horizons.

## Strategy Interface

Each strategy folder should eventually expose:

- `config.yaml`: instrument universe, data dependencies, parameters, costs, and risk limits.
- `signal.py`: deterministic signal calculation.
- `backtest.py`: reproducible backtest entrypoint.
- `README.md`: concise strategy logic, expected failure modes, and required data.
- `results/`: generated outputs, not source of truth.

Shared functions should move to `core/` only after at least two strategies need them.

## Minimum Verification

Before recording a strategy result in `EVALUATION.md`:

- Data availability checks pass.
- No look-ahead audit violations.
- Unit normalization is verified.
- Roll and execution costs are documented.
- Walk-forward or out-of-sample results are present.
- A simple baseline is included.

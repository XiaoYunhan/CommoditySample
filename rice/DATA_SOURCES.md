# Rice Data Sources

Research status: initial archive and proxy panel build, 2026-04-25  
Trading scope: spot, forwards, and CBOT Rough Rice futures research only

Supplementary review migration, 2026-04-25: accepted useful raw/reference files into permanent `rice/data/raw/` locations, but only the Yahoo ZR file has long market-price coverage. The FAO, NOAA, and policy-event files are intentionally marked as recent/seed inputs and must not be promoted to cleaned strategy features until independently extended and timestamp-audited.

## Priority Order

| Rank | Source | Local status | Strategy use | Notes |
|---:|---|---|---|---|
| 1 | CBOT Rough Rice contract-level market data | Missing | Tradable returns, spreads, roll rules, liquidity | Required before robust futures backtests. Need settlements, volume, open interest, first notice/last trade, contract specs, and roll rules. |
| 2 | USDA ERS Rice Yearbook | Downloaded and partly cleaned | Origin export prices, U.S./world supply, stocks, trade, U.S. prices | Best machine-readable long-history rice source in the current archive. |
| 3 | USDA WASDE historical as-released CSV | Downloaded | U.S./world rice balance revision event studies | 2010-04 through 2026-04 as-released data, useful for avoiding revision look-ahead. |
| 4 | USDA FAS Grain: World Markets and Trade / ESMIS | Current and historical PDFs downloaded | Point-in-time trade/origin competition archive | 233 as-released PDFs from 2006-01 through 2025-08. |
| 5 | USDA FAS PSD Online | Downloaded | Revised global supply-demand panel | Revised history only; do not use as an event-surprise source. |
| 6 | FRED / IMF rice and FX series | Downloaded and cleaned | Thai rice benchmark, origin FX, Brent/freight proxy | FRED rice starts in 2010; FX/energy history is longer. |
| 7 | World Bank Pink Sheet | Downloaded and cleaned | Thai/Vietnam rice benchmarks and cross-checks | Monthly and annual XLSX parsed into cleaned market tables. |
| 8 | CFTC Disaggregated COT | Downloaded and audited | Rough rice positioning filter | 2010 through current 2026 file, 851 rough rice weekly rows. |
| 9 | FAO Rice Price Update / FARPI | Current pages downloaded | FAO index and origin quote methodology | Useful methodology and release calendar; structured FARPI data is not yet local. |
| 10 | Yahoo Finance ZR continuous proxy | `rice/data/raw/yahoo/ZR_F_continuous_proxy.csv` | Directional proxy research and sanity checks only | Continuous proxy, not contract-level CBOT data; contains bad/zero-volume rows and no roll metadata. |
| 11 | Weather, hydrology, and policy event data | Seed files migrated | Monsoon/flood/import-demand/export-policy shocks | Recent NOAA/FAO/policy seed files exist, but robust backtests still need point-in-time history. |

## Local Manifests

| Manifest | Rows | Status |
|---|---:|---|
| `rice/reports/report_manifest.json` | 8 | Current/reference reports and pages. 8/8 downloaded, 0 failures. |
| `rice/reports/historical_manifest.json` | 344 | Long-history archive. 344/344 downloaded, 0 failures. |

Commands:

```bash
uv run python core/ingestion/build_rice_manifest.py --root . --start-year 2006 --timeout 12
uv run python core/ingestion/report_downloader.py rice/reports/report_manifest.json --root . --replace-metadata-log --timeout 60 --progress --backend curl
uv run python core/ingestion/report_downloader.py rice/reports/historical_manifest.json --root . --replace-metadata-log --timeout 90 --progress --backend curl
uv run python core/preprocessing/build_rice_market_panels.py --root .
uv run python core/preprocessing/build_rice_fundamental_panels.py --root .
uv run python core/ingestion/audit_rice_data.py --root . --output rice/data/preprocessed/rice_coverage.json
```

## Downloaded Historical Archive

Coverage highlights from `rice/data/preprocessed/rice_coverage.json`:

- Historical download log: 344 rows, 0 failures, 484.7 MB.
- WASDE rice as-released data: 76,734 rice rows, 190 release dates, 2010-04-09 through 2026-04-09.
- USDA FAS Grain WMT ESMIS archive: 233 as-released PDFs, 2006-01-01 through 2025-08-12.
- CFTC rough rice positioning: 851 rows, 2010-01-05 through 2026-04-21.
- ERS Rice Yearbook export prices: 13,131 rows, 1985 through 2025.
- ERS world rice supply/use: 660 rows, 1960 through 2025.
- FRED Thai rice benchmark: 2010-05 through 2026-03.

## Migrated Supplementary Raw Files

| File | Coverage | Reliability | Use rule |
|---|---|---|---|
| `rice/data/raw/yahoo/ZR_F_continuous_proxy.csv` | 6,670 daily rows, 1999-09-14 through 2026-04-24 | Medium-low: long history but Yahoo continuous proxy, not exchange contract history | Raw proxy only; do not use for futures roll/carry/slippage results |
| `rice/data/raw/noaa/nino34_recent_external_seed.csv` | 74 monthly rows, 2020-01 through 2026-02 | Medium-low: NOAA-derived but externally gathered and short history | Seed/reference only until replaced by official long ONI/RONI/Nino 3.4 archive |
| `rice/data/raw/fao/fao_all_rice_price_index_recent.csv` | 13 monthly rows, 2025-03 through 2026-03 | Medium: FAO values but short recent slice | Seed/reference only; not enough for 10-20 year tests |
| `rice/data/raw/policy_events/rice_policy_events_seed.csv` | 10 rows, 2011-09-08 through 2024-01-12 | Low-medium: useful event seed but lacks row-level citations and exact timestamps | Candidate event list only; every row needs source verification before modeling |

## Cleaned Market Outputs

| File | Rows | Use |
|---|---:|---|
| `rice/data/cleaned/market/fred_prices_fx_energy.csv` | 46,011 | FRED Thai rice, THB/USD, INR/USD, CNY/USD, Brent. |
| `rice/data/cleaned/market/world_bank_monthly_rice_prices.csv` | 2,010 | Monthly Pink Sheet Thai 5%, Thai 25%, Thai A1, Vietnam 5%. |
| `rice/data/cleaned/market/world_bank_annual_rice_prices.csv` | 159 | Annual Pink Sheet sanity checks. |
| `rice/data/cleaned/market/ers_origin_export_prices.csv` | 7,826 | Monthly ERS origin export prices for Thailand, Vietnam, India, and Pakistan. |
| `rice/data/cleaned/fundamentals/world_supply_use_annual.csv` | 66 | Annual current-vintage ERS world supply/use regime features. |
| `rice/data/preprocessed/rice_proxy_panel_monthly.csv` | 795 | Monthly proxy panel with origin spreads. |
| `rice/data/preprocessed/rice_supply_regime_panel_monthly.csv` | 795 | Monthly proxy panel joined to delayed annual world supply/use regime features. |
| `rice/data/preprocessed/rice_market_panel_summary.json` | 1 | Parser run summary and timestamp policy. |

Timestamp policy for cleaned proxy data:

- Monthly benchmark/export prices use `effective_ts = month_end + 15 days`.
- Daily FX/energy prices use `effective_ts = observation_date + 1 day`.
- These are conservative proxy timestamps, not exchange execution timestamps.

## Current Verdict

Spot/proxy research is ready, but robust CBOT Rough Rice futures backtesting is not ready. Remaining hard blockers:

- Contract-level ZR futures settlements, volume, open interest, first notice/last trade, and roll metadata.
- Cash/forward/basis data if strategies are intended to trade physical or forward rice.
- Structured policy event table for India export controls, major importer tenders, and origin restrictions.
- Point-in-time monsoon, hydrology, flood, and crop-condition forecasts.

The migrated supplementary files reduce discovery work, but they do not change the verdict above.

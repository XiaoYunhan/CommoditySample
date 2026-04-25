# Palm Oil Data Sources

Research status: initial archive build, 2026-04-24  
Trading scope: spot, forwards, and Bursa Malaysia FCPO futures research only

Supplementary review note, 2026-04-25: the added `fred_global_palmoil_price.csv` was byte-identical to the existing `palm_oil/data/raw/fred/PPOILUSDM.csv`, so no duplicate file was migrated. The Yahoo FCPO and MPOB helper scripts did not produce local structured data and were not retained as source data.

## Priority Order

| Rank | Source | Local status | Strategy use | Notes |
|---:|---|---|---|---|
| 1 | Bursa Malaysia FCPO contract-level market data | Missing | Tradable returns, spreads, roll rules, liquidity | Required before any robust futures backtest. Need settlements, volume, open interest, first notice/last trade, contract multiplier, FX conversion. |
| 2 | MPOB Monthly Release / BEPI | Current snapshot downloaded | Inventory surprise, production/export/stocks event study | Core palm oil monthly event. Public BEPI page exposes recent releases and archive pages, but full structured 10-20 year monthly history is not yet local. |
| 3 | USDA FAS Oilseeds: World Markets and Trade | Current downloaded; 2006-2025 ESMIS archive downloaded | Palm oil balance, vegetable oil substitutes, trade/stocks point-in-time archive | 233 as-released PDFs are local and can support release-safe revision features after parsing. |
| 4 | USDA FAS PSD Online | Downloaded | Revised global supply-demand panel | Good for historical official panels, not event-surprise backtests because it is revised history. |
| 5 | FRED / IMF commodity series | Downloaded | Palm oil spot proxy, soybean oil spread, FX, energy | Long-history market context is available locally for proxy research. |
| 6 | World Bank Pink Sheet | Downloaded | Monthly commodity cross-checks | Includes palm oil, soybean oil, energy, fertilizer context. |
| 7 | USDA ERS Oil Crops Outlook / Yearbook | Downloaded | Soy oil and vegetable oil context | Useful for U.S./global oilseed context. |
| 8 | USDA FAS GAIN Indonesia/Malaysia | Downloaded | Biodiesel policy, production constraints, exportable surplus | Narrative and table extraction source; not sufficient alone for backtests. |
| 9 | Weather and climate data | Missing | ENSO/IOD/rainfall lagged production model | Need observed weather and point-in-time forecasts split by `effective_ts`. |

## Local Manifests

| Manifest | Rows | Status |
|---|---:|---|
| `palm_oil/reports/report_manifest.json` | 9 | Current/reference reports and discovery pages. 9/9 downloaded or already present, 0 failures. |
| `palm_oil/reports/historical_manifest.json` | 244 | Long-history archive. 244/244 downloaded or already present, 0 failures. |

Download commands:

```bash
python3 core/ingestion/build_palm_oil_manifest.py --root . --start-year 2006 --timeout 12
python3 core/ingestion/report_downloader.py palm_oil/reports/report_manifest.json --root . --replace-metadata-log --timeout 60 --progress --backend curl
python3 core/ingestion/report_downloader.py palm_oil/reports/historical_manifest.json --root . --replace-metadata-log --timeout 90 --progress --backend curl
/Users/xiaoyunhan/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 core/preprocessing/build_palm_oil_market_panels.py --root .
python3 core/ingestion/audit_palm_oil_data.py --root . --output palm_oil/data/preprocessed/palm_oil_coverage.json
```

## Downloaded Current Files

| File | Use |
|---|---|
| `palm_oil/data/raw/mpob/monthly_release/latest_infoticker.html` | Latest MPOB production/export/import/stocks snapshot. |
| `palm_oil/reports/mpob/home_release_calendar_snapshot.html` | Release timing/source audit. |
| `palm_oil/reports/mpob/archive_release_list.html` | MPOB history discovery. |
| `palm_oil/reports/mpob/archive_production_list.html` | MPOB production history discovery. |
| `palm_oil/reports/usda_fas/oilseeds_wmt/2026-04_oilseeds.pdf` | Current global oilseeds/palm oil balance. |
| `palm_oil/reports/usda_ers/oil_crops_outlook/2026_oil_crops_outlook_april_2026.pdf` | Current oil crops context. |
| `palm_oil/reports/usda_ers/oil_crops_outlook/2026-04_oil_crops_outlook_tables.xlsx` | Structured current oil crops tables. |
| `palm_oil/reports/usda_fas/gain/2026_indonesia_oilseeds_and_products_annual_2026.pdf` | Indonesia production and biodiesel policy. |
| `palm_oil/reports/usda_fas/gain/2025_malaysia_oilseeds_and_products_annual.pdf` | Malaysia production and policy context. |

## Downloaded Historical Archive

`historical_manifest.json` includes:

- 6 FRED CSV series: palm oil, soybean oil, soybean, USD/MYR, Brent, WTI.
- 2 World Bank Pink Sheet XLSX files: monthly and annual commodity prices.
- 1 USDA FAS PSD all-data CSV zip.
- 2 USDA ERS Oil Crops Yearbook files.
- 233 USDA FAS ESMIS Oilseeds: World Markets and Trade as-released PDFs from 2006-01 through 2025-08.

Coverage highlights from `palm_oil/data/preprocessed/palm_oil_coverage.json`:

- FRED palm oil, soybean oil, and soybean monthly series: 1992-01 through 2026-03.
- USD/MYR daily series: 1971-01-04 through 2026-04-17.
- Brent and WTI daily series: 1987/1986 through 2026-04-20.
- USDA ESMIS Oilseeds WMT as-released archive: 233 PDFs, 2006-01-01 through 2025-08-12.
- Historical download log: 244 rows, 0 failures, 362.6 MB.

## Cleaned Market Outputs

| File | Rows | Use |
|---|---:|---|
| `palm_oil/data/cleaned/market/fred_prices_fx_energy.csv` | 35,093 | Long-format FRED price, FX, Brent, and WTI observations. |
| `palm_oil/data/cleaned/market/world_bank_monthly_prices.csv` | 6,749 | Long-format monthly Pink Sheet prices for palm oil, soybean oil, energy, and substitute oils. |
| `palm_oil/data/cleaned/market/world_bank_annual_prices.csv` | 536 | Annual Pink Sheet sanity-check data. |
| `palm_oil/data/preprocessed/palm_oil_proxy_panel_monthly.csv` | 795 | Monthly proxy panel with palm-soyoil spread, ratio, and palm-Brent ratio. |
| `palm_oil/data/preprocessed/palm_oil_market_panel_summary.json` | 1 | Parser run summary and timestamp policy. |

Timestamp policy for these cleaned outputs:

- Monthly benchmark prices use `effective_ts = month_end + 15 days`.
- Daily FX/energy prices use `effective_ts = observation_date + 1 day`.
- These are research-safe proxy timestamps, not exchange execution timestamps.

## Current Verdict

Do not start FCPO strategy backtests yet. The project now has a good official source map, current reports, a long-history proxy/balance archive, and a cleaned proxy market panel, but robust 10-20 year tradable backtests still require:

- FCPO contract-level settlements, volume, open interest, first notice/last trade, and roll calendar.
- Structured monthly MPOB history for production, exports, imports, closing stocks, and prices.
- Historical consensus or a clear `revision_only` label for event studies.
- Point-in-time weather forecasts, not only observed weather.

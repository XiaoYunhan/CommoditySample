# Corn Data Sources

Status date: 2026-04-25  
Scope: corn/maize strategies C1, C2, and C3 from `STRATEGIES.md`.

## Local Archive Status

The first corn archive pass is complete.

- Manifest: `corn/reports/report_manifest.json`
- Historical manifest: `corn/reports/historical_manifest.json`
- Latest metadata log: `corn/reports/report_manifest.downloaded.jsonl`
- Historical metadata log: `corn/reports/historical_manifest.downloaded.jsonl`
- Current files in manifest: 39
- Historical files in manifest: 82
- Latest run status: both manifests have 0 failed rows
- Approximate local size: 48 MB in `corn/reports/`, 63 MB in historical WASDE raw data, 28 MB in CFTC raw data
- Supplementary review migration: accepted FRED/IMF corn benchmark into `corn/data/raw/fred/PMAIZMTUSDM.csv`

The downloader is `core/ingestion/report_downloader.py`.

```bash
uv run python core/ingestion/report_downloader.py corn/reports/report_manifest.json --root . --replace-metadata-log
uv run python core/ingestion/report_downloader.py corn/reports/historical_manifest.json --root . --replace-metadata-log --backend curl --progress
```

Coverage audit:

```bash
uv run python core/ingestion/audit_corn_historical_data.py --root . --output corn/data/preprocessed/corn_historical_coverage.json
```

## Strategy Data Map

| Strategy | Required data | Current local target | Status |
|---|---|---|---|
| C1 WASDE/NASS surprise | WASDE, ERS Feed Outlook, NASS Prospective Plantings, Grain Stocks, Crop Production, Export Sales, ethanol demand, market consensus | `corn/reports/usda_*`, `corn/data/raw/usda_*`, `corn/data/raw/eia`, `corn/data/raw/fred/PMAIZMTUSDM.csv` | Official reports and structured files archived; FRED benchmark available for proxy context; consensus still provider-dependent |
| C2 Weather risk premium | Crop Progress, Weekly Weather and Crop Bulletin, NOAA CPC ENSO, crop calendars, soil moisture/drought/precipitation | `corn/reports/usda_nass/crop_progress`, `corn/reports/usda_waob`, `corn/reports/noaa_cpc` | Seed reports archived; gridded weather and point-in-time forecast pipeline still needed |
| C3 Calendar/carry/basis | Contract-level ZC futures prices, volume, OI, local basis, storage/financing, stocks-to-use, CFTC COT, export pace, freight/logistics | `corn/data/raw/cftc`, `corn/reports/usda_ams`, future `corn/data/raw/prices` | CFTC, GTR, export sales archived; futures/basis require data provider |

## Source Priority

Ranked by expected trading value and reliability. Generic landing pages are intentionally excluded unless they are needed for an API or release workflow.

| Rank | Source | Local files | Strategy use |
|---:|---|---|---|
| 1 | CME/broker ZC futures, spreads, volume, OI, cash basis | Not downloaded; provider required | Required for every executable backtest |
| 2 | USDA WASDE April 2026 PDF/TXT/XLS/XML | `corn/reports/usda_wasde`, `corn/data/raw/usda_wasde` | Monthly balance-sheet event, stocks/use, global revisions |
| 3 | USDA NASS Prospective Plantings, Grain Stocks, Crop Production | `corn/reports/usda_nass` | Acreage, stocks, production/yield event surprises |
| 4 | USDA NASS Crop Progress and WAOB Weekly Weather and Crop Bulletin | `corn/reports/usda_nass/crop_progress`, `corn/data/raw/usda_nass/crop_progress`, `corn/reports/usda_waob` | Planting pace, condition, fieldwork days, regional weather narrative |
| 5 | USDA ERS Feed Outlook and tables | `corn/reports/usda_ers`, `corn/data/raw/usda_ers` | Feed/residual, ethanol/industrial use, ending-stocks interpretation |
| 6 | USDA FAS Export Sales ESRQS reports | `corn/reports/usda_fas/export_sales`, `corn/data/raw/usda_fas/export_sales` | Weekly sales/shipments, destination demand, export pace |
| 7 | EIA weekly fuel ethanol production/stocks | `corn/data/raw/eia/ethanol` | Ethanol-demand proxy and inventory pressure |
| 8 | USDA FAS Grain WMT, World Agricultural Production, GAIN | `corn/reports/usda_fas` | Global trade, Brazil/Argentina/South Africa production and export competition |
| 9 | CFTC disaggregated futures-only COT | `corn/data/raw/cftc` | Managed-money crowding filter and risk overlay |
| 10 | FRED/IMF global corn price (`PMAIZMTUSDM`) | `corn/data/raw/fred/PMAIZMTUSDM.csv` | Long monthly benchmark for proxy context and sanity checks; not tradable execution data |
| 11 | NOAA CPC ENSO discussion/evolution | `corn/reports/noaa_cpc` | Weather regime filter, especially U.S./South America risk windows |
| 12 | USDA AMS Grain Transportation Report | `corn/reports/usda_ams` | Freight/logistics and basis/carry context |
| 13 | AMIS Market Monitor | `corn/reports/amis` | Cross-market context: fertilizer, energy, global maize commentary |

## Downloaded Source Set

The manifest currently archives:

1. USDA WASDE April 2026 PDF/TXT/XLS/XML.
2. USDA ERS Feed Outlook April 2026 PDF and monthly tables XLSX.
3. USDA FAS Grain: World Markets and Trade April 2026.
4. USDA FAS World Agricultural Production April 2026.
5. USDA NASS Prospective Plantings March 31, 2026.
6. USDA NASS Grain Stocks March 31, 2026.
7. USDA NASS Crop Production April 9, 2026.
8. USDA NASS Crop Progress April 6, April 13, and April 20, 2026; April 20 includes TXT/PDF/ZIP.
9. USDA WAOB Weekly Weather and Crop Bulletin April 21, 2026.
10. USDA NASS ASB briefing for March 31, 2026.
11. USDA FAS GAIN Brazil, Argentina, and South Africa 2026 Grain and Feed Annual reports.
12. USDA FAS Export Sales ESRQS commodity summary and country-by-commodity reports.
13. EIA weekly U.S. and Midwest fuel ethanol production/stocks XLS files.
14. USDA AMS Grain Transportation Report April 23, 2026.
15. AMIS Market Monitor April 2026.
16. NOAA CPC ENSO Diagnostic Discussion and ENSO evolution/status/forecast PDF.
17. CFTC disaggregated futures-only historical files for 2024-2026.

## Historical Backtest Archive

The long-horizon public archive currently adds:

1. USDA Historical WASDE as-released data from April 2010 through April 2026.
2. CFTC disaggregated futures-only annual files from 2010 through 2026.
3. FRED/IMF global corn monthly benchmark from 1992-01 through 2026-03.

Latest audit (`corn/data/preprocessed/corn_historical_coverage.json`):

| Dataset | Coverage | Rows relevant to corn | Use |
|---|---|---:|---|
| WASDE as-released | 2010-04-09 to 2026-04-09; 190 unique corn release dates | 88,064 | C1 balance-sheet revision history |
| CFTC disaggregated futures-only | 2010-01-05 to 2026-04-14; 850 weekly CBOT corn rows | 850 | C1/C2/C3 positioning overlay |
| FRED/IMF global corn price | 1992-01-01 to 2026-03-01; 411 observations | 411 | Proxy benchmark and cross-check only |

Important: this improves the fundamental history but does not make the project backtest-ready by itself. See `corn/DATA_COVERAGE_REVIEW.md`.

## Important Non-Downloaded Sources

| Source | Need | Reason |
|---|---|---|
| CME DataMine / broker feed | ZC contract OHLCV, settlements, volume, open interest, bid/ask | Required for robust outright, roll, and calendar spread backtests |
| U.S. cash basis provider / AMS Market News API | Local elevator/river/export basis | Required for C3 basis/carry and convergence tests |
| NASS Quick Stats API | Historical crop progress, acreage, stocks, yields | Needed for structured historical panels; preserve release timestamps |
| USDA FAS PS&D point-in-time handling | Historical global supply/demand revisions | Useful, but revised history must not be treated as originally known |
| Brazil CONAB | Brazil crop estimates, especially safrinha | Required for South America weather/revision module |
| Brazil SECEX / customs | Brazil corn export pace | Required for export-competition signals |
| NOAA/NCEI/NASA/ECMWF weather data | Observed and forecast weather panels | Required for serious C2 backtesting |
| U.S. Drought Monitor GIS | Drought severity by crop region | Needed for state/region weather stress features |
| Reuters/Bloomberg/DTN surveys | WASDE/NASS market consensus | Needed for true surprise; revisions are only fallback |

## Timestamp Rules

- WASDE: use 12:00 ET release time.
- NASS Prospective Plantings and Grain Stocks: use 12:00 ET release time.
- NASS Crop Production: use 12:00 ET release time.
- NASS Crop Progress: use 16:00 ET release time.
- FAS Export Sales: use 08:30 ET unless the specific ESRQS file timestamp proves otherwise.
- EIA weekly petroleum/ethanol data: use the EIA release timestamp, not the week-ending observation date.
- ERS outlook PDFs are often dated by release day without exact intraday time; set `effective_ts` to next U.S. trading session unless exact time is captured.
- Versionless URLs such as FAS circular PDFs, ESRQS reports, NOAA CPC PDFs, and AMS GTR must be archived with local release-date filenames because remote files may be overwritten.
- Do not use revised PS&D, Quick Stats, or vendor history as if it were known on historical report dates.

## First Parsing Targets

1. WASDE U.S. corn table: production, feed/residual, ethanol/FSI, exports, ending stocks, season-average farm price.
2. WASDE world corn table: global production, trade, ending stocks, Brazil/Argentina/South Africa changes.
3. NASS Grain Stocks: total, on-farm, off-farm, indicated disappearance.
4. NASS Prospective Plantings: U.S. and state corn intended acres.
5. Crop Progress: planted, emerged, condition good/excellent once available, fieldwork days.
6. EIA ethanol: weekly U.S./Midwest production and stocks, week-over-week and year-over-year changes.
7. FAS Export Sales: weekly exports, accumulated exports, net sales, outstanding sales by current/next marketing year and destination.
8. CFTC COT: managed-money net position for CBOT corn and positioning percentile.

## Next Collection Step

Before implementing C1/C2/C3, add a structured ingestion pass for:

1. Contract-level ZC settlement/volume/open-interest history.
2. NASS Quick Stats historical crop progress and condition.
3. Historical WASDE as-released CSV/XML where available.
4. Export Sales historical API/query output from ESRQS once the endpoint schema is stable.
5. NOAA gridded observed weather plus point-in-time forecast products for Corn Belt and South America regions.

Current sufficiency verdict: parse WASDE and CFTC next, but do not start robust strategy backtests until contract-level ZC market data, historical NASS/crop progress, weather forecast/observation panels, and event-consensus or revision-only rules are available.

# Rice Data Coverage Review

Review date: 2026-04-25  
Backtest target: at least 10 years, preferably 20 years  
Product: rice / rough rice  
Tradable instruments: spot, forwards, CBOT Rough Rice futures

Supplementary review update, 2026-04-25: raw/reference files from `rice/supplementary/` were migrated into `rice/data/raw/`. They are useful discovery inputs, but they do not remove the contract-level futures, policy timestamp, or point-in-time weather blockers.

## Coverage Summary

| Dataset group | Current local coverage | Long-history coverage | Backtest status |
|---|---|---|---|
| CBOT Rough Rice market data | Yahoo continuous proxy migrated | `rice/data/raw/yahoo/ZR_F_continuous_proxy.csv`, 1999-09-14 to 2026-04-24 | Still a hard blocker for tradable futures backtests because this is not contract-level exchange data |
| USDA ERS Rice Yearbook | Downloaded and partly cleaned | Export prices 1985-2025; world supply/use 1960-2025 | Proxy research ready |
| USDA WASDE as-released CSV | Current report downloaded | Rice rows 2010-04 to 2026-04 | Event-revision research ready |
| USDA FAS Grain WMT / ESMIS | Current and archive downloaded | 233 PDFs from 2006-01 to 2025-08 | Research ready after PDF/table parsing |
| USDA FAS PSD | Downloaded | Full PSD all-data zip downloaded | Research ready after parsing |
| FRED / World Bank prices | Downloaded and cleaned | Monthly rice benchmarks plus FX/energy | Proxy research ready |
| CFTC COT | Downloaded and audited | Rough rice rows 2010-01 to 2026-04 | Positioning filter ready after parsing |
| FAO Rice Price Update | Current page/metadata downloaded; recent FARPI seed migrated | FARPI structured history not local; seed covers 2025-03 to 2026-03 | Partial |
| Weather / hydrology / policy | Recent NOAA and policy seed files migrated | NOAA seed covers 2020-01 to 2026-02; policy seed has 10 rows | Hard blocker for policy/weather strategies until extended and timestamp-audited |

## Strategy Readiness

### R1. Export Policy Shock

Status: research ready, not tradable futures backtest ready.

Available:

- ERS origin export prices for Thailand, Vietnam, India, and Pakistan.
- FAS Grain WMT historical archive.
- Current FAO Rice Price Update page and metadata.
- Seed event table at `rice/data/raw/policy_events/rice_policy_events_seed.csv`.

Required before implementation:

- Verified timestamped India export ban/tax/minimum export price event table with row-level sources.
- Import tender event table for Indonesia, Philippines, and large African buyers.
- CBOT ZR futures prices and liquidity filters if traded via futures.

### R2. Supply Glut / Origin Spread

Status: proxy research ready.

Available:

- Monthly `rice_proxy_panel_monthly.csv` with World Bank, FRED, and ERS origin prices.
- ERS world supply/use and world trade tables.

Required before tradable backtest:

- ZR contract-level futures data or executable spot/forward prices.
- Explicit execution assumptions because rice futures liquidity is thin.

### R3. Hydrology / Import Demand

Status: not ready.

Required:

- Point-in-time monsoon, typhoon, flood, reservoir, and crop-condition data.
- Importer policy and tender timing.
- Origin-specific production and export availability features.

## Think-Twice Verdict

Rice has enough official long-history data for spot/proxy research and fundamental feature engineering. The migrated Yahoo ZR proxy can help sanity-check directional timing, but rice is still not ready for robust tradable backtesting because CBOT Rough Rice contract-level market data and liquidity metadata are missing.

Do not promote a rice strategy to `EVALUATION.md` until these gates pass:

1. At least 10 years of ZR contract-level settlements, volume, open interest, and roll metadata.
2. Cleaned supply/use, origin price, and trade panels join only with `effective_ts <= decision_ts`.
3. Event labels distinguish `policy_event`, `revision_surprise`, `level_signal`, and `origin_spread`.
4. Liquidity/slippage filters are stricter than corn.
5. Weather and hydrology features distinguish observations from forecasts.

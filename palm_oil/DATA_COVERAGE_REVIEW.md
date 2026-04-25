# Palm Oil Data Coverage Review

Review date: 2026-04-24  
Backtest target: at least 10 years, preferably 20 years  
Product: crude palm oil / palm oil complex  
Tradable instruments: spot, forwards, Bursa Malaysia FCPO futures

Supplementary review note, 2026-04-25: the additional FRED palm oil CSV duplicated `palm_oil/data/raw/fred/PPOILUSDM.csv` exactly. No new FCPO or MPOB history was available from the supplementary folder.

## Coverage Summary

| Dataset group | Current local coverage | Long-history coverage | Backtest status |
|---|---|---|---|
| MPOB monthly event | Latest ticker snapshot and archive pages downloaded | Not yet structured locally | Not ready |
| USDA FAS Oilseeds WMT | Current April 2026 PDF downloaded | 233 ESMIS PDFs downloaded from 2006-01 to 2025-08 | Research ready after parsing |
| USDA FAS PSD | Downloaded | Full PSD all-data zip downloaded | Research ready after parsing |
| FRED / IMF price and FX | Downloaded and cleaned | Palm oil, soybean oil, soybean, USD/MYR, Brent, WTI parsed | Proxy research ready |
| World Bank Pink Sheet | Downloaded and cleaned | Monthly and annual XLSX parsed | Cross-check ready |
| USDA ERS Oil Crops | Current PDF/XLSX downloaded | Yearbook XLSX/ZIP downloaded | Research ready after parsing |
| Indonesia/Malaysia GAIN | Indonesia 2026 and Malaysia 2025 downloaded | Annual/semiannual history not yet built | Partial |
| FCPO futures market data | Missing | Missing | Hard blocker |
| Weather / ENSO / IOD / rainfall | Missing | Missing | Hard blocker for weather strategies |

## Strategy Readiness

### P1. MPOB Inventory Surprise

Status: not backtest ready.

Required before implementation:

- Monthly MPOB production, exports, imports, closing stocks, domestic consumption, and local price series with release timestamps.
- Consensus or pre-release expectation history. If unavailable, label the strategy `revision_only` and avoid calling it a surprise strategy.
- Tradable FCPO contract series and deterministic execution timestamp after 12:30 Malaysia time.

### P2. Indonesia Biodiesel Policy / Exportable Surplus

Status: research ready, not backtest ready.

What is available:

- Indonesia 2026 USDA GAIN report is local.
- USDA FAS Oilseeds WMT current report is local.

Required before implementation:

- Historical Indonesia production, domestic consumption, biodiesel mandate, levy/tax, and export policy event table.
- Local-language policy source cross-checks with exact announcement timestamps.
- FCPO and CPO spot/FOB price series.

### P3. Palm-Soyoil Spread / Energy Channel

Status: proxy research ready, not tradable futures backtest ready.

Required before implementation:

- Use `palm_oil/data/preprocessed/palm_oil_proxy_panel_monthly.csv` for initial spot-proxy research.
- FCPO futures prices if the strategy is traded through futures, not spot proxies.
- Energy series and biodiesel margin assumptions.

### P4. ENSO/IOD/Rainfall Lagged Production Model

Status: not ready.

Required before implementation:

- Malaysia/Indonesia plantation-region rainfall and flood data.
- Separate observed weather from point-in-time forecasts.
- Production response lags by 3/6/9/12 months.
- Crop-region weights for Peninsular Malaysia, Sabah, Sarawak, Sumatra, and Kalimantan.

## Think-Twice Verdict

The palm oil folder is not ready for robust tradable FCPO backtesting yet. The price/FX proxy panel is now parsed, so the minimum safe next step is to parse balance-sheet archives and obtain FCPO contract-level market data. Without contract-level FCPO data, any signal can only be evaluated as a fundamental indicator against spot proxies, not as an implementable futures strategy.

Do not promote a palm oil strategy to `EVALUATION.md` until these gates pass:

1. At least 10 years of tradable FCPO prices, volume, open interest, and roll metadata.
2. At least 10 years of structured MPOB monthly data or a documented substitute.
3. Price/FX/substitute series parsed into cleaned tables. This now passes for proxy market data.
4. All joins use `effective_ts <= decision_ts`.
5. Event strategy labels distinguish `consensus_surprise`, `revision_surprise`, and `level_signal`.

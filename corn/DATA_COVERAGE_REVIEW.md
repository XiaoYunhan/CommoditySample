# Corn Data Coverage Review

Status date: 2026-04-25  
Backtest requirement: at least 10-20 years where the strategy logic is meant to be robust.

## Coverage Summary

| Area | Local coverage | Status |
|---|---|---|
| Current official report archive | 39 manifest rows, 0 failures | Complete for April 2026 seed set |
| Historical WASDE as-released data | 2010-04-09 to 2026-04-09; 65 files; 88,064 corn rows; 190 unique corn release dates | Good for C1 balance-sheet revision history |
| CFTC disaggregated futures-only COT | 2010-01-05 to 2026-04-14; 17 annual zips; 850 CBOT corn rows | Good for positioning/crowding filters |
| FRED/IMF global corn price | 1992-01-01 to 2026-03-01; 411 monthly observations | Good proxy benchmark; not executable market data |
| EIA ethanol history | XLS history files archived for U.S./Midwest production and stocks | Needs parser/date audit |
| FAS export sales | Current ESRQS summary and country detail archived | Current only; historical export pace still missing |
| NASS crop progress/history | April 2026 seed files only | Not enough for C2 |
| Tradable ZC futures data | Not local | Blocking for any executable backtest |
| Cash basis/carry inputs | Not local | Blocking for C3 |
| Point-in-time weather forecasts | Not local | Blocking for robust C2 |
| Market consensus | Not local | Blocking for true C1 surprise; revision-only fallback possible |

Machine-readable audit: `corn/data/preprocessed/corn_historical_coverage.json`.

## Sufficiency By Strategy

| Strategy | Fundamental data sufficiency | Backtest sufficiency | Verdict |
|---|---|---|---|
| C1 WASDE/NASS surprise | Partial: WASDE long history is strong; NASS historical events and consensus missing | Not ready without ZC prices and consensus/revision fallback rules | Parse WASDE/CFTC next, but do not run final backtest |
| C2 Weather risk premium | Weak: only current Crop Progress/WWCB and NOAA ENSO PDFs | Not ready without historical crop progress, observed weather, and point-in-time forecasts | Data collection still required |
| C3 Calendar/carry/basis | Weak to partial: CFTC and balance sheets available | Not ready without contract-level futures curve, volume/OI, basis, financing/storage assumptions | Data collection still required |

## Minimum Gate Before Strategy Backtests

Do not treat corn as backtest-ready until these are local and timestamp-safe:

1. Contract-level CBOT ZC futures settlements, volume, open interest, first notice date, last trade date, and contract specs for at least 2010-present.
2. A deterministic roll and spread construction rule using actual contracts, not only continuous futures.
3. Historical NASS crop progress/condition data from Quick Stats or equivalent, with release timestamps.
4. Historical event calendar for WASDE, Grain Stocks, Prospective Plantings, Acreage, Crop Production, and Crop Progress.
5. Weather features split into observations and forecasts; historical observed weather cannot be used as if it were a prior forecast.
6. Export sales historical data or a documented decision to exclude export pace from first-pass C1/C3 models.
7. Consensus survey history for true event surprise, or an explicit `revision_only` label for weaker tests.

## Current Verdict

Corn now has enough public long-history fundamental data to start parsers for WASDE and CFTC, and the FRED/IMF monthly corn benchmark is local for proxy context. It is still not enough for a robust tradable backtest. The next data step should be market data and historical NASS/weather, not strategy implementation.

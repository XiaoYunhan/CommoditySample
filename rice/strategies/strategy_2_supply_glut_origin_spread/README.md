# Rice Supply Glut / Origin Spread Proxy Strategy

Status: proxy research backtest, not tradable futures backtest

## Idea

The strategy tests whether an unusually wide Thai 5% rice premium versus Vietnam 5% rice marks weakening Thai export competitiveness and subsequent downside risk in the Thai benchmark. It goes short the Thai benchmark proxy when the Thai-Vietnam spread is high versus its prior 36-month history, and long when the spread is unusually low.

## Data

Primary input:

- `rice/data/preprocessed/rice_proxy_panel_monthly.csv`

Source documents and data notes:

- `rice/DATA_SOURCES.md`
- `rice/DATA_COVERAGE_REVIEW.md`
- `rice/reports/usda_ers/rice_outlook/2026-04_rice_outlook.pdf`
- `rice/reports/usda_fas/grain_wmt/2026-04_grain_world_markets_trade.pdf`
- `rice/reports/fao/rice_price_update/rice_price_update_metadata.html`

## Timestamp Policy

The input panel uses conservative proxy timestamps:

- Monthly benchmark/export prices: `effective_ts = month_end + 15 days`.
- Daily FX/energy prices: `effective_ts = observation_date + 1 day`.

The backtest uses a one-month skip and evaluates returns on the next complete monthly price bar. This keeps the test away from look-ahead caused by monthly-average prices.

## Outputs

Generated outputs are written to `results/`:

- `signals.csv`
- `backtest.csv`
- `metrics.json`
- `optimization_summary.csv`
- `optimization_top_configs.csv`
- `optimization_report.json`
- `walk_forward_folds.csv`
- `walk_forward_returns.csv`
- `walk_forward_selected_configs.csv`
- `walk_forward_report.json`

## Optimization

The optimization keeps the same strategy idea and varies only conservative parameters:

- Spread variants: Thai-Vietnam, Thai-India, Thai-Pakistan.
- Lookback windows: 24, 36, 48, 60 months.
- Z-score scales: 1.5, 2.0, 2.5, 3.0.
- Neutral thresholds: 0.0, 0.25, 0.5, 0.75.
- Max absolute positions: 0.5, 1.0.

The fixed-split optimization uses 2020-01 as OOS. It ranks configurations by OOS Sharpe with penalties for IS/OOS instability and OOS drawdown.

The anchored annual walk-forward is the main robustness check. For each test year, it selects parameters using only prior data, tests the next year, and stitches all test years into one OOS sequence.

Current walk-forward aggregate:

- Test folds: 17.
- Observations: 194 monthly proxy returns.
- Sharpe: 0.54.
- Max drawdown: -14.8%.
- Selected variants: Thai-Vietnam 11 years, Thai-Pakistan 5 years, Thai-India 1 year.

## Limitations

- This is not a CBOT Rough Rice futures backtest.
- Monthly benchmark prices are proxy averages, not executable spot or futures fills.
- ZR contract-level settlements, volume, open interest, roll rules, and slippage are still required before tradable evaluation.

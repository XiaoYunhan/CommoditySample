# Evaluation

This file records completed strategy evaluation results. Keep entries concise, comparable, and ordered by product.

## Summary

| Product | Strategy | Status | Best OOS Sharpe | Max Drawdown | Main Risk | Last Updated |
|---|---|---:|---:|---:|---|---|
| Corn | TBD | Not started | - | - | - | - |
| Rice | Supply Glut / Origin Spread | Proxy research + optimization | 0.54 WF | -14.8% WF | Proxy benchmark, not ZR futures | 2026-04-25 |
| Palm oil | TBD | Not started | - | - | - | - |

## Corn

### Strategy: TBD

- Status:
- Instruments:
- Data period:
- Decision frequency:
- Backtest type:
- Costs:
- Key metrics:
- Interpretation:
- Known weaknesses:

## Rice

### Strategy: Supply Glut / Origin Spread

- Status: Proxy research backtest.
- Instruments: Thai 5% rice monthly benchmark proxy; not CBOT Rough Rice futures.
- Data period: 247 monthly evaluated returns after rolling-window warmup.
- Decision frequency: Monthly.
- Backtest type: Timestamp-conservative monthly proxy test using `effective_ts` and a one-month skip.
- Costs: 10 bps turnover cost.
- Key metrics: baseline full-sample Sharpe 0.43; fixed 2020 OOS Sharpe 0.54; anchored annual walk-forward Sharpe 0.54, max drawdown -14.8%, 194 monthly OOS proxy returns.
- Optimization summary: 320 valid parameter sets; OOS Sharpe median 0.53; positive OOS fraction 100%; strongest fixed-split variant was Thai-Pakistan, while walk-forward selected Thai-Vietnam most often.
- Interpretation: Origin-spread mean reversion has persistent proxy signal value across parameter sets, but the result is still modest and proxy-only.
- Known weaknesses: Not executable without ZR contract-level prices, volume/OI, roll rules, and liquidity/slippage filters.
- Artifacts: `rice/strategies/strategy_2_supply_glut_origin_spread/README.md`, `rice/strategies/strategy_2_supply_glut_origin_spread/research_notebook.ipynb`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/metrics.json`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/optimization_report.json`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/walk_forward_report.json`.

## Palm Oil

### Strategy: TBD

- Status:
- Instruments:
- Data period:
- Decision frequency:
- Backtest type:
- Costs:
- Key metrics:
- Interpretation:
- Known weaknesses:

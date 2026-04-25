# Evaluation

This file records completed strategy evaluation results. Keep entries concise, comparable, and ordered by product.

## Summary

| Product | Strategy | Status | Best OOS Sharpe | Max Drawdown | Main Risk | Last Updated |
|---|---|---:|---:|---:|---|---|
| Corn | TBD | Not started | - | - | - | - |
| Rice | Supply Glut / Origin Spread | Proxy research + ZR proxy check | 0.54 WF | -14.8% WF | ZR proxy does not confirm spot-proxy result | 2026-04-25 |
| Rice | World Supply Regime Price Bias | Tested, not promoted | 0.20 WF | -31.3% WF | Fixed OOS grid fails; current-vintage fundamentals | 2026-04-25 |
| Rice | Origin Spread + Supply Regime Filter | Tested overlay candidate | 0.31 WF | -18.9% WF | Fixed split improves, but WF lags strategy 2 | 2026-04-25 |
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
- ZR proxy alignment: 192 OOS aligned observations using the Yahoo ZR continuous proxy; Sharpe 0.01, ending equity 0.94, max drawdown -41.0%, signal/future-return correlation 0.01.
- Interpretation: Origin-spread mean reversion has persistent value in spot/origin proxy data, but the migrated ZR proxy does not confirm the signal as a futures-tradability result.
- Known weaknesses: Not executable without ZR contract-level prices, volume/OI, roll rules, and liquidity/slippage filters; Yahoo ZR proxy has zero-volume rows and quality anomalies.
- Artifacts: `rice/strategies/strategy_2_supply_glut_origin_spread/README.md`, `rice/strategies/strategy_2_supply_glut_origin_spread/research_notebook.ipynb`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/metrics.json`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/optimization_report.json`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/walk_forward_report.json`, `rice/strategies/strategy_2_supply_glut_origin_spread/results/zr_proxy_alignment_report.json`.

### Strategy: World Supply Regime Price Bias

- Status: Tested proxy research; not promoted as standalone alpha.
- Instruments: Thai 5% rice monthly benchmark proxy; ZR Yahoo proxy used only for alignment check.
- Data period: 650 monthly evaluated baseline returns; annual ERS world supply/use regime features from current-vintage history.
- Decision frequency: Monthly signal from delayed annual supply/use regime.
- Backtest type: Timestamp-conservative monthly proxy test using `effective_ts` and a one-month skip.
- Costs: 10 bps turnover cost.
- Key metrics: baseline full-sample Sharpe -0.11; fixed 2015 OOS grid positive OOS fraction 0%; anchored annual walk-forward Sharpe 0.20, max drawdown -31.3%, 372 monthly OOS proxy returns.
- ZR proxy alignment: 316 OOS aligned observations; Sharpe 0.14, max drawdown -31.9%, signal/future-return correlation 0.05.
- Interpretation: World supply/use regime is too weak as direct standalone timing, but may be useful as a slow filter or risk overlay for stronger rice strategies.
- Known weaknesses: Annual ERS supply/use data is current-vintage and can embed revisions; fixed OOS optimization fails across all tested parameter sets; not executable without ZR contract-level data.
- Artifacts: `rice/strategies/strategy_3_supply_regime_price_bias/README.md`, `rice/strategies/strategy_3_supply_regime_price_bias/research_notebook.ipynb`, `rice/strategies/strategy_3_supply_regime_price_bias/results/metrics.json`, `rice/strategies/strategy_3_supply_regime_price_bias/results/optimization_report.json`, `rice/strategies/strategy_3_supply_regime_price_bias/results/walk_forward_report.json`, `rice/strategies/strategy_3_supply_regime_price_bias/results/zr_proxy_alignment_report.json`.

### Strategy: Origin Spread + Supply Regime Filter

- Status: Tested proxy research; overlay candidate, not promoted over the origin-spread baseline.
- Instruments: Thai 5% rice monthly benchmark proxy; ZR Yahoo proxy used only for alignment check.
- Data period: 247 monthly evaluated baseline returns; 182 stitched walk-forward OOS proxy returns.
- Decision frequency: Monthly origin-spread signal with delayed annual supply-regime filter.
- Backtest type: Timestamp-conservative monthly proxy test using `effective_ts` and a one-month skip.
- Costs: 10 bps turnover cost.
- Key metrics: baseline full-sample Sharpe 0.39; fixed 2020 OOS best grid Sharpe 1.13 with -7.9% OOS max drawdown; anchored annual walk-forward Sharpe 0.31, max drawdown -18.9%.
- Optimization summary: 4,608 effective parameter sets; positive OOS fraction 88.6%; OOS Sharpe median 0.33; best fixed-split config used Thai-Pakistan spread plus world stocks-to-use level in `bearish_glut_only` mode.
- ZR proxy alignment: 181 OOS aligned observations; Sharpe -0.04, max drawdown -40.0%, signal/future-return correlation -0.01.
- Interpretation: The slow supply-regime overlay can improve selected fixed-split drawdown and OOS results, but it weakens anchored walk-forward performance versus strategy 2. Use it as a portfolio overlay candidate rather than a replacement.
- Known weaknesses: Annual ERS supply/use data is current-vintage and can embed revisions; fixed-split selection is optimistic; not executable without contract-level ZR or executable spot/forward data.
- Artifacts: `rice/strategies/strategy_4_origin_spread_regime_filter/README.md`, `rice/strategies/strategy_4_origin_spread_regime_filter/research_notebook.ipynb`, `rice/strategies/strategy_4_origin_spread_regime_filter/results/metrics.json`, `rice/strategies/strategy_4_origin_spread_regime_filter/results/optimization_report.json`, `rice/strategies/strategy_4_origin_spread_regime_filter/results/walk_forward_report.json`, `rice/strategies/strategy_4_origin_spread_regime_filter/results/zr_proxy_alignment_report.json`.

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

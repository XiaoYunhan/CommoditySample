# Rice World Supply Regime Price Bias

Status: tested proxy research, not promoted as standalone alpha

## Idea

The strategy tests whether global rice supply regime can create a slow directional bias in the Thai 5% rice benchmark proxy. It uses ERS world rice supply/use history:

- High or rising world stocks-to-use is treated as bearish.
- Low or falling world stocks-to-use is treated as bullish.
- Production surplus is tested as an alternative loose-supply feature.

## Data

Primary input:

- `rice/data/preprocessed/rice_supply_regime_panel_monthly.csv`

Source panel:

- `rice/data/cleaned/fundamentals/world_supply_use_annual.csv`
- `rice/data/raw/usda_ers/rice_yearbook/world-rice-supply-and-utilization-196061-to-present.csv`
- `rice/data/preprocessed/rice_proxy_panel_monthly.csv`

## Timestamp Policy

The annual ERS world supply/use data is current-vintage history, not report-as-released history. To reduce look-ahead risk, each marketing year is conservatively treated as available on January 1 of `year + 2`, after the August-July marketing year has fully ended.

This is still a regime proxy. It should not be used as an event-surprise dataset.

## Reproduction

Run from project root:

```bash
uv sync
uv run python core/preprocessing/build_rice_fundamental_panels.py --root .
uv run python rice/strategies/strategy_3_supply_regime_price_bias/backtest.py --root .
uv run python rice/strategies/strategy_3_supply_regime_price_bias/optimize.py --root .
uv run python rice/strategies/strategy_3_supply_regime_price_bias/walk_forward.py --root .
uv run python rice/strategies/strategy_3_supply_regime_price_bias/zr_proxy_alignment.py --root .
uv run jupyter nbconvert --to notebook --execute rice/strategies/strategy_3_supply_regime_price_bias/research_notebook.ipynb --output /tmp/rice_strategy_3_executed.ipynb
```

## Results

Baseline `stock_to_use_level` result:

- Observations: 650 monthly proxy returns.
- Full-sample Sharpe: -0.11.
- 2015 OOS Sharpe: -0.20.
- Full max drawdown: -90.6%.

Fixed-split optimization:

- Parameter sets tested: 384.
- Positive OOS fraction: 0.0%.
- OOS Sharpe median: -0.26.
- Best robust-score config still had OOS Sharpe -0.03.

Anchored annual walk-forward:

- Test folds: 31.
- Observations: 372.
- Sharpe: 0.20.
- Max drawdown: -31.3%.
- Selected variants: production surplus 23 years, stock-to-use change 8 years.

ZR proxy alignment:

- Observations: 316.
- Sharpe: 0.14.
- Max drawdown: -31.9%.
- Signal/future-return correlation: 0.05.

## Interpretation

This strategy is not strong enough as a standalone allocation. The fixed-split optimization fails across the full grid, and the walk-forward result is small relative to drawdown. The useful takeaway is diagnostic: world supply/use regime may be better used as a filter or risk overlay for origin-spread strategies than as a direct directional signal.

## Limitations

- ERS annual supply/use history is current-vintage and can embed revisions.
- Monthly benchmark prices are proxy averages, not executable spot or futures fills.
- ZR proxy alignment uses Yahoo continuous data, not contract-level CBOT Rough Rice futures.

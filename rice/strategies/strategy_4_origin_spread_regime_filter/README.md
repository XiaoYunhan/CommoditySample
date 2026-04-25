# Rice Origin Spread with Supply Regime Filter

Status: tested proxy research, overlay candidate

## Idea

This strategy keeps the origin-spread mean-reversion signal from strategy 2 as the primary signal, then uses the slow world supply regime from strategy 3 as an exposure filter.

- Origin spread rich versus competing origins: short the Thai 5% benchmark proxy.
- Origin spread cheap versus competing origins: long the Thai 5% benchmark proxy.
- Loose world supply regime: reduce or block bullish spread trades, or confirm bearish trades depending on the filter mode.

The purpose is not to replace the origin-spread strategy. It tests whether the annual supply regime improves drawdown and robustness when used as a slow overlay.

## Data

Primary input:

- `rice/data/preprocessed/rice_supply_regime_panel_monthly.csv`

Source panels:

- `rice/data/preprocessed/rice_proxy_panel_monthly.csv`
- `rice/data/cleaned/fundamentals/world_supply_use_annual.csv`
- `rice/data/raw/usda_ers/rice_yearbook/world-rice-supply-and-utilization-196061-to-present.csv`

## Timestamp Policy

Monthly rice price and origin-spread signals use the panel `effective_ts` and a one-month skip before return measurement.

Annual ERS world supply/use features are current-vintage history, not report-as-released history. Each marketing year is delayed to January 1 of `year + 2`, after the August-July marketing year has ended. This reduces but does not eliminate revision/look-ahead risk.

## Reproduction

Run from project root:

```bash
uv sync
uv run python core/preprocessing/build_rice_fundamental_panels.py --root .
uv run python rice/strategies/strategy_4_origin_spread_regime_filter/backtest.py --root .
uv run python rice/strategies/strategy_4_origin_spread_regime_filter/optimize.py --root .
uv run python rice/strategies/strategy_4_origin_spread_regime_filter/walk_forward.py --root .
uv run python rice/strategies/strategy_4_origin_spread_regime_filter/zr_proxy_alignment.py --root .
uv run jupyter nbconvert --to notebook --execute rice/strategies/strategy_4_origin_spread_regime_filter/research_notebook.ipynb --output /tmp/rice_strategy_4_executed.ipynb
```

## Results

Baseline config:

- Observations: 247 monthly proxy returns.
- Full-sample Sharpe: 0.39.
- 2020 OOS Sharpe: 0.38.
- Full max drawdown: -26.7%.

Fixed-split optimization:

- Effective parameter sets tested: 4,608.
- Positive OOS fraction: 88.6%.
- OOS Sharpe median: 0.33.
- Best fixed-split config: Thai-Pakistan spread with stocks-to-use level in `bearish_glut_only` mode.
- Best fixed-split OOS Sharpe: 1.13.
- Best fixed-split OOS max drawdown: -7.9%.

Anchored annual walk-forward:

- Test folds: 16.
- Observations: 182.
- Sharpe: 0.31.
- Max drawdown: -18.9%.
- Selected variants: `bearish_glut_only` dominated, selected in 11 of 16 folds.

ZR proxy alignment:

- Observations: 181.
- Sharpe: -0.04.
- Max drawdown: -40.0%.
- Signal/future-return correlation: -0.01.

## Interpretation

The regime filter improves some fixed-split drawdown and OOS results, but the anchored walk-forward result is weaker than the strategy 2 origin-spread baseline. It should remain an overlay candidate and diagnostic combination test, not the main rice strategy.

The best use is portfolio construction research: compare strategy 2 alone versus strategy 2 with regime-based position scaling, especially once contract-level ZR or executable spot/forward prices are available.

## Limitations

- ERS annual supply/use history is current-vintage and can embed revisions.
- Monthly benchmark prices are proxy averages, not executable spot or futures fills.
- ZR proxy alignment uses Yahoo continuous data, not contract-level CBOT Rough Rice futures.
- The fixed 2020 split can overstate robustness; walk-forward should drive promotion decisions.

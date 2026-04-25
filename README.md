# StrategySample

Fundamental trading research workspace for corn, rice, and palm oil using spot, forward, and futures instruments.

## Environment

Use `uv` for the project Python environment:

```bash
uv sync
uv run python rice/strategies/strategy_2_supply_glut_origin_spread/backtest.py --root .
```

## Structure

- `core/` - shared code for data ingestion, preprocessing, backtesting, signals, and risk tools.
- `corn/` - corn data, reports, and strategy implementations.
- `rice/` - rice data, reports, and strategy implementations.
- `palm_oil/` - palm oil data, reports, and strategy implementations.
- `STRATEGIES.md` - strategy research, source priority, and strategy portfolio.
- `ARCHITECTURE.md` - coding architecture and data/backtest rules.
- `EVALUATION.md` - strategy evaluation log and product summaries.

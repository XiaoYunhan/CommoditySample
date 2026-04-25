"""Backtest the rice origin-spread proxy strategy."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.backtesting.monthly import backtest_next_complete_month, split_trade_rows, summarize_trade_rows, write_csv_rows, write_json
from rice.strategies.strategy_2_supply_glut_origin_spread.signal import build_signal_rows, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).with_name("results"))
    args = parser.parse_args()

    root = args.root.resolve()
    config = load_config(args.config)
    signal_rows = build_signal_rows(root, config)

    args.results_dir.mkdir(parents=True, exist_ok=True)
    write_csv_rows(args.results_dir / "signals.csv", signal_rows, list(signal_rows[0].keys()))

    trades, metrics = backtest_next_complete_month(
        signal_rows,
        price_col=config["price_col"],
        signal_col="signal",
        cost_bps=float(config["cost_bps"]),
        skip_months=int(config["skip_months"]),
    )
    if trades:
        write_csv_rows(args.results_dir / "backtest.csv", trades, list(trades[0].keys()))

    split_month = "2020-01"
    in_sample_trades, out_of_sample_trades = split_trade_rows(trades, split_month)

    report = {
        "strategy_id": config["strategy_id"],
        "name": config["name"],
        "status": "proxy_research_backtest",
        "data_input": config["input_panel"],
        "trade_proxy": config["price_col"],
        "signal": {
            "spread_col": config["spread_col"],
            "lookback_months": config["lookback_months"],
            "rule": "short Thai benchmark proxy when Thai-Vietnam 5% spread is high versus prior rolling history; long when low",
        },
        "timestamp_policy": "Signal at month t uses effective_ts from the proxy panel; returns use the next complete monthly proxy bar after a one-month skip.",
        "cost_bps": config["cost_bps"],
        "metrics": metrics,
        "walk_forward_split": {
            "split_month": split_month,
            "in_sample": summarize_trade_rows(in_sample_trades),
            "out_of_sample": summarize_trade_rows(out_of_sample_trades),
        },
        "limitations": [
            "This is not a CBOT Rough Rice futures backtest.",
            "Monthly benchmark prices are proxy averages, not executable prices.",
            "ZR contract-level settlements, volume, open interest, roll rules, and slippage remain required before tradable evaluation.",
        ],
    }
    write_json(args.results_dir / "metrics.json", report)
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

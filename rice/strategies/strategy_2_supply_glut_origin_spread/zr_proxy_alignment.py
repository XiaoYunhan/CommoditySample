"""Check walk-forward rice origin-spread signals against a ZR daily proxy."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.backtesting.daily import backtest_effective_date_proxy, read_daily_ohlcv
from core.backtesting.monthly import read_csv_rows, write_csv_rows, write_json
from rice.strategies.strategy_2_supply_glut_origin_spread.signal import load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).with_name("results"))
    parser.add_argument(
        "--signal-source",
        type=Path,
        default=Path(__file__).with_name("results").joinpath("walk_forward_returns.csv"),
        help="Signal rows to align. Defaults to anchored walk-forward OOS rows.",
    )
    parser.add_argument(
        "--zr-proxy",
        type=Path,
        default=Path("rice/data/raw/yahoo/ZR_F_continuous_proxy.csv"),
        help="Daily Yahoo-style ZR continuous proxy CSV.",
    )
    parser.add_argument("--min-close", type=float, default=100.0, help="Drop obvious proxy scale errors below this close.")
    parser.add_argument("--max-holding-days", type=int, default=50, help="Skip non-contiguous signal gaps above this many days.")
    args = parser.parse_args()

    root = args.root.resolve()
    config = load_config(args.config)
    signal_path = args.signal_source if args.signal_source.is_absolute() else root / args.signal_source
    proxy_path = args.zr_proxy if args.zr_proxy.is_absolute() else root / args.zr_proxy

    signal_rows = read_csv_rows(signal_path)
    daily_rows, proxy_quality = read_daily_ohlcv(proxy_path, min_close=args.min_close)
    aligned_rows, summary = backtest_effective_date_proxy(
        signal_rows,
        daily_rows,
        signal_col="signal",
        effective_ts_col="decision_effective_ts",
        cost_bps=float(config["cost_bps"]),
        max_holding_days=args.max_holding_days,
    )

    args.results_dir.mkdir(parents=True, exist_ok=True)
    if aligned_rows:
        write_csv_rows(args.results_dir / "zr_proxy_alignment.csv", aligned_rows, list(aligned_rows[0].keys()))

    report = {
        "strategy_id": config["strategy_id"],
        "status": "supportive_proxy_alignment_check",
        "signal_source": str(signal_path.relative_to(root) if signal_path.is_relative_to(root) else signal_path),
        "proxy_source": str(proxy_path.relative_to(root) if proxy_path.is_relative_to(root) else proxy_path),
        "timestamp_policy": (
            "Entry uses the first valid ZR proxy close strictly after decision_effective_ts; "
            "exit uses the first valid close strictly after the next signal effective date. "
            "Non-contiguous OOS signal gaps are skipped."
        ),
        "proxy_quality": proxy_quality,
        "metrics": summary,
        "interpretation_rule": (
            "Supportive only. This check asks whether the OOS origin-spread signal aligns with a "
            "daily Rough Rice continuous proxy; it is not a tradable CBOT ZR futures backtest."
        ),
        "limitations": [
            "Yahoo continuous proxy is not contract-level exchange data.",
            "No first-notice, last-trade, roll, open-interest, bid-ask, or actual execution model is available.",
            "The proxy has zero-volume days and a small number of invalid OHLC rows removed before alignment.",
        ],
    }
    write_json(args.results_dir / "zr_proxy_alignment_report.json", report)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

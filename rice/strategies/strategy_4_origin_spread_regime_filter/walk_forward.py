"""Anchored walk-forward validation for origin-spread plus regime filter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.backtesting.monthly import backtest_next_complete_month, filter_trade_rows, summarize_trade_rows, write_csv_rows, write_json
from rice.strategies.strategy_4_origin_spread_regime_filter.optimize import grid_configs
from rice.strategies.strategy_4_origin_spread_regime_filter.signal import build_signal_rows, load_config


def config_key(config: dict[str, Any]) -> str:
    keys = [
        "variant_name",
        "spread_lookback_months",
        "regime_lookback_years",
        "spread_zscore_scale",
        "spread_neutral_threshold",
        "regime_neutral_threshold",
        "conflict_multiplier",
        "neutral_multiplier",
        "max_abs_position",
    ]
    return "|".join(str(config[key]) for key in keys)


def config_metadata(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "variant_name": config["variant_name"],
        "spread_variant": config["spread_variant"],
        "regime_variant": config["regime_variant"],
        "filter_mode": config["filter_mode"],
        "spread_col": config["spread_col"],
        "regime_col": config["regime_col"],
        "spread_lookback_months": config["spread_lookback_months"],
        "regime_lookback_years": config["regime_lookback_years"],
        "spread_zscore_scale": config["spread_zscore_scale"],
        "spread_neutral_threshold": config["spread_neutral_threshold"],
        "regime_neutral_threshold": config["regime_neutral_threshold"],
        "conflict_multiplier": config["conflict_multiplier"],
        "neutral_multiplier": config["neutral_multiplier"],
        "max_abs_position": config["max_abs_position"],
    }


def train_score(summary: dict[str, Any]) -> float:
    sharpe = float(summary["sharpe"]) if summary.get("sharpe") is not None else -99.0
    drawdown = float(summary["max_drawdown"]) if summary.get("max_drawdown") is not None else -1.0
    return sharpe + 0.20 * max(drawdown, -1.0)


def evaluate_all_configs(root: Path, base_config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    evaluated: dict[str, dict[str, Any]] = {}
    for config in grid_configs(base_config):
        signal_rows = build_signal_rows(root, config)
        trades, _ = backtest_next_complete_month(
            signal_rows,
            price_col=config["price_col"],
            signal_col="signal",
            cost_bps=float(config["cost_bps"]),
            skip_months=int(config["skip_months"]),
        )
        if trades:
            evaluated[config_key(config)] = {"config": config, "trades": trades}
    return evaluated


def run_walk_forward(
    evaluated: dict[str, dict[str, Any]],
    *,
    first_test_year: int,
    last_test_year: int,
    min_train_observations: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    folds: list[dict[str, Any]] = []
    stitched: list[dict[str, Any]] = []
    selected_configs: list[dict[str, Any]] = []
    for test_year in range(first_test_year, last_test_year + 1):
        train_end = f"{test_year:04d}-01"
        test_start = f"{test_year:04d}-01"
        test_end = f"{test_year + 1:04d}-01"
        candidates = []
        for key, item in evaluated.items():
            train_rows = filter_trade_rows(item["trades"], end_month=train_end)
            test_rows = filter_trade_rows(item["trades"], start_month=test_start, end_month=test_end)
            if len(train_rows) < min_train_observations or not test_rows:
                continue
            train_summary = summarize_trade_rows(train_rows)
            if train_summary.get("sharpe") is None:
                continue
            candidates.append(
                {
                    "key": key,
                    "config": item["config"],
                    "test_rows": test_rows,
                    "train_summary": train_summary,
                    "score": train_score(train_summary),
                }
            )
        if not candidates:
            continue
        candidates.sort(key=lambda row: row["score"], reverse=True)
        selected = candidates[0]
        test_summary = summarize_trade_rows(selected["test_rows"])
        meta = config_metadata(selected["config"])
        folds.append(
            {
                "test_year": test_year,
                **meta,
                "train_observations": selected["train_summary"]["observations"],
                "train_sharpe": selected["train_summary"]["sharpe"],
                "train_max_drawdown": selected["train_summary"]["max_drawdown"],
                "train_score": selected["score"],
                "test_observations": test_summary["observations"],
                "test_sharpe": test_summary["sharpe"],
                "test_annualized_return": test_summary["annualized_return"],
                "test_max_drawdown": test_summary["max_drawdown"],
                "test_hit_rate": test_summary["hit_rate"],
            }
        )
        selected_configs.append({"test_year": test_year, **meta})
        for row in selected["test_rows"]:
            stitched.append({"test_year": test_year, **meta, **row})
    return folds, stitched, selected_configs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).with_name("results"))
    parser.add_argument("--first-test-year", type=int, default=2005)
    parser.add_argument("--last-test-year", type=int, default=2025)
    parser.add_argument("--min-train-observations", type=int, default=72)
    args = parser.parse_args()

    root = args.root.resolve()
    base = load_config(args.config)
    evaluated = evaluate_all_configs(root, base)
    folds, stitched, selected_configs = run_walk_forward(
        evaluated,
        first_test_year=args.first_test_year,
        last_test_year=args.last_test_year,
        min_train_observations=args.min_train_observations,
    )
    args.results_dir.mkdir(parents=True, exist_ok=True)
    write_csv_rows(args.results_dir / "walk_forward_folds.csv", folds, list(folds[0].keys()) if folds else [])
    write_csv_rows(args.results_dir / "walk_forward_returns.csv", stitched, list(stitched[0].keys()) if stitched else [])
    write_csv_rows(args.results_dir / "walk_forward_selected_configs.csv", selected_configs, list(selected_configs[0].keys()) if selected_configs else [])
    aggregate = summarize_trade_rows(stitched) if stitched else {}
    counts: dict[str, int] = {}
    for row in selected_configs:
        key = f"{row['spread_variant']}|{row['regime_variant']}|{row['filter_mode']}"
        counts[key] = counts.get(key, 0) + 1
    report = {
        "strategy_id": base["strategy_id"],
        "validation": "anchored annual walk-forward",
        "first_test_year": args.first_test_year,
        "last_test_year": args.last_test_year,
        "min_train_observations": args.min_train_observations,
        "folds": len(folds),
        "aggregate": aggregate,
        "selected_variant_counts": dict(sorted(counts.items())),
        "warning": "Combination strategy still uses monthly proxy prices and current-vintage delayed supply regime.",
    }
    write_json(args.results_dir / "walk_forward_report.json", report)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

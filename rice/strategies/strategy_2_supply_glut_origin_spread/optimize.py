"""Parameter and spread-combination optimization for the rice origin-spread strategy."""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.backtesting.monthly import backtest_next_complete_month, split_trade_rows, summarize_trade_rows, write_csv_rows, write_json
from rice.strategies.strategy_2_supply_glut_origin_spread.signal import build_signal_rows, load_config


SPREAD_VARIANTS = {
    "thai_vietnam": {
        "spread_col": "thai_vietnam_5pct_spread_usd_mt",
        "description": "Thai 5% minus Vietnam 5%",
    },
    "thai_india": {
        "spread_col": "thai_india_5pct_spread_usd_mt",
        "description": "Thai 5% minus India 5%",
    },
    "thai_pakistan": {
        "spread_col": "thai_pakistan_5pct_spread_usd_mt",
        "description": "Thai 5% minus Pakistan 5%",
    },
}


def grid_configs(base: dict[str, Any]) -> list[dict[str, Any]]:
    lookbacks = [24, 36, 48, 60]
    zscore_scales = [1.5, 2.0, 2.5, 3.0]
    neutral_thresholds = [0.0, 0.25, 0.5, 0.75]
    max_positions = [0.5, 1.0]
    configs: list[dict[str, Any]] = []
    for variant_name, params in SPREAD_VARIANTS.items():
        for lookback, scale, threshold, max_position in itertools.product(
            lookbacks, zscore_scales, neutral_thresholds, max_positions
        ):
            config = dict(base)
            config["variant_name"] = variant_name
            config["variant_description"] = params["description"]
            config["spread_col"] = params["spread_col"]
            config["lookback_months"] = lookback
            config["zscore_scale"] = scale
            config["neutral_threshold"] = threshold
            config["max_abs_position"] = max_position
            configs.append(config)
    return configs


def metric_value(summary: dict[str, Any], key: str) -> float | None:
    value = summary.get(key)
    return float(value) if value is not None else None


def evaluate_config(root: Path, config: dict[str, Any], split_month: str) -> dict[str, Any] | None:
    signal_rows = build_signal_rows(root, config)
    trades, full_summary = backtest_next_complete_month(
        signal_rows,
        price_col=config["price_col"],
        signal_col="signal",
        cost_bps=float(config["cost_bps"]),
        skip_months=int(config["skip_months"]),
    )
    if not trades:
        return None
    in_sample, out_of_sample = split_trade_rows(trades, split_month)
    if len(in_sample) < 60 or len(out_of_sample) < 24:
        return None
    is_summary = summarize_trade_rows(in_sample)
    oos_summary = summarize_trade_rows(out_of_sample)
    oos_sharpe = metric_value(oos_summary, "sharpe")
    is_sharpe = metric_value(is_summary, "sharpe")
    full_sharpe = metric_value(full_summary, "sharpe")
    stability_penalty = abs((is_sharpe or 0.0) - (oos_sharpe or 0.0))
    robust_score = (oos_sharpe or -99.0) - 0.25 * stability_penalty
    if oos_summary.get("max_drawdown") is not None:
        robust_score += max(float(oos_summary["max_drawdown"]), -1.0) * 0.25
    return {
        "variant_name": config["variant_name"],
        "variant_description": config["variant_description"],
        "spread_col": config["spread_col"],
        "lookback_months": config["lookback_months"],
        "zscore_scale": config["zscore_scale"],
        "neutral_threshold": config["neutral_threshold"],
        "max_abs_position": config["max_abs_position"],
        "observations": full_summary["observations"],
        "full_sharpe": full_sharpe,
        "full_annualized_return": full_summary["annualized_return"],
        "full_max_drawdown": full_summary["max_drawdown"],
        "is_observations": is_summary["observations"],
        "is_sharpe": is_sharpe,
        "is_annualized_return": is_summary["annualized_return"],
        "is_max_drawdown": is_summary["max_drawdown"],
        "oos_observations": oos_summary["observations"],
        "oos_sharpe": oos_sharpe,
        "oos_annualized_return": oos_summary["annualized_return"],
        "oos_max_drawdown": oos_summary["max_drawdown"],
        "oos_hit_rate": oos_summary["hit_rate"],
        "robust_score": robust_score,
    }


def percentile(values: list[float], pct: float) -> float | None:
    clean = sorted(value for value in values if value == value)
    if not clean:
        return None
    index = (len(clean) - 1) * pct
    lower = int(index)
    upper = min(lower + 1, len(clean) - 1)
    weight = index - lower
    return clean[lower] * (1 - weight) + clean[upper] * weight


def robustness_summary(rows: list[dict[str, Any]], top_rows: list[dict[str, Any]]) -> dict[str, Any]:
    oos_sharpes = [float(row["oos_sharpe"]) for row in rows if row.get("oos_sharpe") is not None]
    positive_oos = [value for value in oos_sharpes if value > 0]
    by_variant: dict[str, list[float]] = {}
    for row in rows:
        if row.get("oos_sharpe") is None:
            continue
        by_variant.setdefault(str(row["variant_name"]), []).append(float(row["oos_sharpe"]))
    return {
        "parameter_sets_tested": len(rows),
        "positive_oos_fraction": len(positive_oos) / len(oos_sharpes) if oos_sharpes else None,
        "oos_sharpe_median": percentile(oos_sharpes, 0.5),
        "oos_sharpe_p25": percentile(oos_sharpes, 0.25),
        "oos_sharpe_p75": percentile(oos_sharpes, 0.75),
        "top_10_median_oos_sharpe": percentile([float(row["oos_sharpe"]) for row in top_rows[:10]], 0.5),
        "variant_median_oos_sharpe": {
            variant: percentile(values, 0.5) for variant, values in sorted(by_variant.items())
        },
        "selected_config": top_rows[0] if top_rows else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).with_name("results"))
    parser.add_argument("--split-month", default="2020-01")
    parser.add_argument("--top-n", type=int, default=25)
    args = parser.parse_args()

    root = args.root.resolve()
    base_config = load_config(args.config)
    evaluated = [
        result
        for result in (evaluate_config(root, config, args.split_month) for config in grid_configs(base_config))
        if result is not None
    ]
    evaluated.sort(key=lambda row: (row["robust_score"], row.get("oos_sharpe") or -99), reverse=True)
    top_rows = evaluated[: args.top_n]

    args.results_dir.mkdir(parents=True, exist_ok=True)
    fieldnames = list(evaluated[0].keys()) if evaluated else []
    write_csv_rows(args.results_dir / "optimization_summary.csv", evaluated, fieldnames)
    write_csv_rows(args.results_dir / "optimization_top_configs.csv", top_rows, fieldnames)
    summary = {
        "strategy_id": base_config["strategy_id"],
        "split_month": args.split_month,
        "grid": {
            "variants": list(SPREAD_VARIANTS),
            "lookback_months": [24, 36, 48, 60],
            "zscore_scale": [1.5, 2.0, 2.5, 3.0],
            "neutral_threshold": [0.0, 0.25, 0.5, 0.75],
            "max_abs_position": [0.5, 1.0],
        },
        "robustness": robustness_summary(evaluated, top_rows),
        "selection_policy": "Rank by OOS Sharpe with penalty for IS/OOS Sharpe instability and OOS drawdown.",
        "warning": "Optimization is on proxy monthly benchmarks, not executable ZR futures.",
    }
    write_json(args.results_dir / "optimization_report.json", summary)
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Optimize rice origin-spread plus supply-regime filter variants."""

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
from rice.strategies.strategy_4_origin_spread_regime_filter.signal import (
    REGIME_VARIANTS,
    SPREAD_VARIANTS,
    build_signal_rows,
    load_config,
)

GRID_SPACE = {
    "spread_variants": ["thai_vietnam", "thai_india", "thai_pakistan"],
    "regime_variants": ["stock_to_use_change", "production_surplus", "stock_to_use_level"],
    "spread_lookback_months": [24, 36],
    "regime_lookback_years": [10, 15],
    "spread_zscore_scales": [1.5, 2.0],
    "regime_zscore_scales": [2.0],
    "spread_neutral_thresholds": [0.0, 0.25],
    "regime_neutral_thresholds": [0.0, 0.25],
    "conflict_multipliers": [0.0, 0.5],
    "neutral_multipliers": [0.75, 1.0],
    "max_abs_positions": [0.5, 1.0],
    "filter_modes": ["same_direction_scale", "risk_off_conflict", "bearish_glut_only", "confirm_only"],
}


def grid_configs(base: dict[str, Any]) -> list[dict[str, Any]]:
    configs: list[dict[str, Any]] = []
    for spread_name in GRID_SPACE["spread_variants"]:
        spread = SPREAD_VARIANTS[spread_name]
        for regime_name in GRID_SPACE["regime_variants"]:
            regime = REGIME_VARIANTS[regime_name]
            for (
                filter_mode,
                spread_lookback,
                regime_lookback,
                spread_scale,
                regime_scale,
                spread_threshold,
                regime_threshold,
                conflict_multiplier,
                neutral_multiplier,
                max_position,
            ) in itertools.product(
                GRID_SPACE["filter_modes"],
                GRID_SPACE["spread_lookback_months"],
                GRID_SPACE["regime_lookback_years"],
                GRID_SPACE["spread_zscore_scales"],
                GRID_SPACE["regime_zscore_scales"],
                GRID_SPACE["spread_neutral_thresholds"],
                GRID_SPACE["regime_neutral_thresholds"],
                GRID_SPACE["conflict_multipliers"],
                GRID_SPACE["neutral_multipliers"],
                GRID_SPACE["max_abs_positions"],
            ):
                config = dict(base)
                config["variant_name"] = f"{spread_name}|{regime_name}|{filter_mode}"
                config["spread_variant"] = spread_name
                config["regime_variant"] = regime_name
                config["spread_description"] = spread["description"]
                config["regime_description"] = regime["description"]
                config["spread_col"] = spread["spread_col"]
                config["regime_col"] = regime["regime_col"]
                config["regime_direction"] = regime["direction"]
                config["filter_mode"] = filter_mode
                config["spread_lookback_months"] = spread_lookback
                config["regime_lookback_years"] = regime_lookback
                config["spread_zscore_scale"] = spread_scale
                config["regime_zscore_scale"] = regime_scale
                config["spread_neutral_threshold"] = spread_threshold
                config["regime_neutral_threshold"] = regime_threshold
                config["conflict_multiplier"] = conflict_multiplier
                config["neutral_multiplier"] = neutral_multiplier
                config["confirm_multiplier"] = 1.0
                config["max_abs_position"] = max_position
                configs.append(config)
    return configs


def metric(summary: dict[str, Any], key: str) -> float | None:
    value = summary.get(key)
    return float(value) if value is not None else None


def evaluate_config(root: Path, config: dict[str, Any], split_month: str) -> dict[str, Any] | None:
    signal_rows = build_signal_rows(root, config)
    trades, full = backtest_next_complete_month(
        signal_rows,
        price_col=config["price_col"],
        signal_col="signal",
        cost_bps=float(config["cost_bps"]),
        skip_months=int(config["skip_months"]),
    )
    if not trades:
        return None
    in_sample, out_of_sample = split_trade_rows(trades, split_month)
    if len(in_sample) < 100 or len(out_of_sample) < 60:
        return None
    is_summary = summarize_trade_rows(in_sample)
    oos_summary = summarize_trade_rows(out_of_sample)
    is_sharpe = metric(is_summary, "sharpe")
    oos_sharpe = metric(oos_summary, "sharpe")
    stability_penalty = abs((is_sharpe or 0.0) - (oos_sharpe or 0.0))
    robust_score = (oos_sharpe or -99.0) - 0.25 * stability_penalty
    if oos_summary.get("max_drawdown") is not None:
        robust_score += max(float(oos_summary["max_drawdown"]), -1.0) * 0.25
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
        "regime_zscore_scale": config["regime_zscore_scale"],
        "spread_neutral_threshold": config["spread_neutral_threshold"],
        "regime_neutral_threshold": config["regime_neutral_threshold"],
        "conflict_multiplier": config["conflict_multiplier"],
        "neutral_multiplier": config["neutral_multiplier"],
        "max_abs_position": config["max_abs_position"],
        "observations": full["observations"],
        "full_sharpe": metric(full, "sharpe"),
        "full_annualized_return": full["annualized_return"],
        "full_max_drawdown": full["max_drawdown"],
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
    by_mode: dict[str, list[float]] = {}
    for row in rows:
        if row.get("oos_sharpe") is not None:
            by_mode.setdefault(str(row["filter_mode"]), []).append(float(row["oos_sharpe"]))
    return {
        "parameter_sets_tested": len(rows),
        "positive_oos_fraction": sum(1 for value in oos_sharpes if value > 0) / len(oos_sharpes) if oos_sharpes else None,
        "oos_sharpe_median": percentile(oos_sharpes, 0.5),
        "oos_sharpe_p25": percentile(oos_sharpes, 0.25),
        "oos_sharpe_p75": percentile(oos_sharpes, 0.75),
        "top_10_median_oos_sharpe": percentile([float(row["oos_sharpe"]) for row in top_rows[:10]], 0.5),
        "filter_mode_median_oos_sharpe": {mode: percentile(values, 0.5) for mode, values in sorted(by_mode.items())},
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
    base = load_config(args.config)
    evaluated = [
        result
        for result in (evaluate_config(root, config, args.split_month) for config in grid_configs(base))
        if result is not None
    ]
    evaluated.sort(key=lambda row: (row["robust_score"], row.get("oos_sharpe") or -99.0), reverse=True)
    top_rows = evaluated[: args.top_n]
    args.results_dir.mkdir(parents=True, exist_ok=True)
    fieldnames = list(evaluated[0].keys()) if evaluated else []
    write_csv_rows(args.results_dir / "optimization_summary.csv", evaluated, fieldnames)
    write_csv_rows(args.results_dir / "optimization_top_configs.csv", top_rows, fieldnames)
    report = {
        "strategy_id": base["strategy_id"],
        "split_month": args.split_month,
        "grid": GRID_SPACE,
        "robustness": robustness_summary(evaluated, top_rows),
        "selection_policy": "Rank by OOS Sharpe with penalties for IS/OOS instability and OOS drawdown.",
        "warning": "Supply regime is current-vintage and delayed; results remain proxy research.",
    }
    write_json(args.results_dir / "optimization_report.json", report)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

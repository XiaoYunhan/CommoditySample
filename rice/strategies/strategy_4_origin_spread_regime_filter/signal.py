"""Signal construction for rice origin-spread with supply-regime filter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.backtesting.monthly import clip, read_csv_rows, rolling_zscore, to_float, write_csv_rows
from rice.strategies.strategy_3_supply_regime_price_bias.signal import annual_feature_zscores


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


REGIME_VARIANTS = {
    "stock_to_use_change": {
        "regime_col": "world_stocks_to_use_yoy_change_pct_points",
        "description": "Year-over-year change in world stocks-to-use ratio",
        "direction": -1.0,
    },
    "production_surplus": {
        "regime_col": "world_production_minus_domestic_use_pct",
        "description": "World production less domestic use as percent of domestic use",
        "direction": -1.0,
    },
    "stock_to_use_level": {
        "regime_col": "world_stocks_to_use_ratio",
        "description": "World ending stocks-to-use ratio level",
        "direction": -1.0,
    },
}


FILTER_MODES = ["same_direction_scale", "risk_off_conflict", "bearish_glut_only", "confirm_only"]


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def regime_signal_from_zscore(config: dict[str, Any], zscore: float | None) -> float | None:
    if zscore is None:
        return None
    if abs(zscore) < float(config["regime_neutral_threshold"]):
        return 0.0
    direction = float(config.get("regime_direction", -1.0))
    return clip(direction * zscore / float(config["regime_zscore_scale"]), -1.0, 1.0)


def filter_multiplier(config: dict[str, Any], spread_signal: float, regime_signal: float | None) -> float:
    mode = config.get("filter_mode", "same_direction_scale")
    if regime_signal is None or regime_signal == 0.0 or spread_signal == 0.0:
        return float(config["neutral_multiplier"])
    same_direction = spread_signal * regime_signal > 0
    if mode == "same_direction_scale":
        return float(config["confirm_multiplier"]) if same_direction else float(config["conflict_multiplier"])
    if mode == "risk_off_conflict":
        return float(config["confirm_multiplier"]) if same_direction else 0.0
    if mode == "bearish_glut_only":
        if spread_signal < 0:
            return float(config["confirm_multiplier"]) if regime_signal < 0 else float(config["conflict_multiplier"])
        return float(config["neutral_multiplier"])
    if mode == "confirm_only":
        return float(config["confirm_multiplier"]) if same_direction else 0.0
    raise ValueError(f"Unknown filter_mode: {mode}")


def build_signal_rows(root: Path, config: dict[str, Any]) -> list[dict[str, Any]]:
    rows = read_csv_rows(root / config["input_panel"])
    rows.sort(key=lambda row: row["month"])
    spread_values = [to_float(row.get(config["spread_col"])) for row in rows]
    spread_zscores = rolling_zscore(spread_values, int(config["spread_lookback_months"]))
    regime_zscores = annual_feature_zscores(rows, config["regime_col"], int(config["regime_lookback_years"]))

    max_abs_position = float(config["max_abs_position"])
    signal_rows: list[dict[str, Any]] = []
    for row, spread_zscore in zip(rows, spread_zscores, strict=True):
        price = to_float(row.get(config["price_col"]))
        spread = to_float(row.get(config["spread_col"]))
        regime_value = to_float(row.get(config["regime_col"]))
        year = str(row.get("world_fundamental_year") or "")
        regime_zscore = regime_zscores.get(year)
        origin_signal = None
        regime_signal = regime_signal_from_zscore(config, regime_zscore)
        multiplier = None
        final_signal = None
        if price is not None and spread is not None and spread_zscore is not None:
            raw_origin = -spread_zscore / float(config["spread_zscore_scale"])
            origin_signal = 0.0 if abs(spread_zscore) < float(config["spread_neutral_threshold"]) else clip(raw_origin, -max_abs_position, max_abs_position)
            multiplier = filter_multiplier(config, origin_signal, regime_signal)
            final_signal = clip(origin_signal * multiplier, -max_abs_position, max_abs_position)
        signal_rows.append(
            {
                **row,
                "strategy_id": config["strategy_id"],
                "variant_name": config.get("variant_name", "custom"),
                "filter_mode": config.get("filter_mode"),
                "origin_spread": spread,
                "origin_spread_zscore": spread_zscore,
                "origin_signal": origin_signal,
                "regime_col": config["regime_col"],
                "regime_feature_value": regime_value,
                "regime_feature_zscore": regime_zscore,
                "regime_signal": regime_signal,
                "regime_multiplier": multiplier,
                "signal": final_signal,
            }
        )
    return signal_rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results").joinpath("signals.csv"))
    args = parser.parse_args()

    config = load_config(args.config)
    signal_rows = build_signal_rows(args.root.resolve(), config)
    write_csv_rows(args.output, signal_rows, list(signal_rows[0].keys()) if signal_rows else [])
    print(f"Wrote {len(signal_rows)} signal rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

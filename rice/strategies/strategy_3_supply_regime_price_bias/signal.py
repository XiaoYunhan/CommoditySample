"""Signal construction for the rice world supply-regime price-bias strategy."""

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


FEATURE_VARIANTS = {
    "stock_to_use_level": {
        "feature_col": "world_stocks_to_use_ratio",
        "description": "World ending stocks-to-use ratio level",
        "direction": -1.0,
    },
    "stock_to_use_change": {
        "feature_col": "world_stocks_to_use_yoy_change_pct_points",
        "description": "Year-over-year change in world stocks-to-use ratio",
        "direction": -1.0,
    },
    "production_surplus": {
        "feature_col": "world_production_minus_domestic_use_pct",
        "description": "World production less domestic use as percent of domestic use",
        "direction": -1.0,
    },
}


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def annual_feature_zscores(rows: list[dict[str, Any]], feature_col: str, lookback_years: int) -> dict[str, float | None]:
    by_year: dict[str, float | None] = {}
    for row in rows:
        year = row.get("world_fundamental_year")
        if not year or year in by_year:
            continue
        by_year[str(year)] = to_float(row.get(feature_col))
    years = sorted(by_year)
    values = [by_year[year] for year in years]
    zscores = rolling_zscore(values, lookback_years)
    return {year: zscore for year, zscore in zip(years, zscores, strict=True)}


def build_signal_rows(root: Path, config: dict[str, Any]) -> list[dict[str, Any]]:
    panel_path = root / config["input_panel"]
    rows = read_csv_rows(panel_path)
    rows.sort(key=lambda row: row["month"])

    feature_col = config["feature_col"]
    variant = config.get("variant_name", "custom")
    direction = float(config.get("direction", -1.0))
    zscores_by_year = annual_feature_zscores(rows, feature_col, int(config["lookback_years"]))
    max_abs_position = float(config["max_abs_position"])
    neutral_threshold = float(config["neutral_threshold"])
    zscore_scale = float(config["zscore_scale"])

    signal_rows: list[dict[str, Any]] = []
    for row in rows:
        year = str(row.get("world_fundamental_year") or "")
        zscore = zscores_by_year.get(year)
        price = to_float(row.get(config["price_col"]))
        feature_value = to_float(row.get(feature_col))
        signal = None
        if price is not None and feature_value is not None and zscore is not None:
            raw_signal = direction * zscore / zscore_scale
            signal = 0.0 if abs(zscore) < neutral_threshold else clip(raw_signal, -max_abs_position, max_abs_position)
        signal_rows.append(
            {
                **row,
                "strategy_id": config["strategy_id"],
                "variant_name": variant,
                "feature_col": feature_col,
                "regime_feature_value": feature_value,
                "regime_feature_zscore": zscore,
                "signal": signal,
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

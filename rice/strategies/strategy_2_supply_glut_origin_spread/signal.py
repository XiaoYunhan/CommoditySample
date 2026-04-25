"""Signal construction for the rice origin-spread proxy strategy."""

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


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_signal_rows(root: Path, config: dict[str, Any]) -> list[dict[str, Any]]:
    panel_path = root / config["input_panel"]
    rows = read_csv_rows(panel_path)
    rows.sort(key=lambda row: row["month"])

    spread_values = [to_float(row.get(config["spread_col"])) for row in rows]
    zscores = rolling_zscore(spread_values, int(config["lookback_months"]))
    max_abs_position = float(config["max_abs_position"])
    neutral_threshold = float(config["neutral_threshold"])
    zscore_scale = float(config["zscore_scale"])

    signal_rows: list[dict[str, Any]] = []
    for row, zscore in zip(rows, zscores, strict=True):
        price = to_float(row.get(config["price_col"]))
        spread = to_float(row.get(config["spread_col"]))
        signal = None
        if price is not None and spread is not None and zscore is not None:
            raw_signal = -zscore / zscore_scale
            signal = 0.0 if abs(zscore) < neutral_threshold else clip(raw_signal, -max_abs_position, max_abs_position)
        signal_rows.append(
            {
                **row,
                "strategy_id": config["strategy_id"],
                "trade_proxy_price": price,
                "origin_spread": spread,
                "origin_spread_zscore": zscore,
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
    fieldnames = list(signal_rows[0].keys()) if signal_rows else []
    write_csv_rows(args.output, signal_rows, fieldnames)
    print(f"Wrote {len(signal_rows)} signal rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

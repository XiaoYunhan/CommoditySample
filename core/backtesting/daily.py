"""Daily proxy backtest helpers for timestamp-safe alignment checks."""

from __future__ import annotations

import csv
from bisect import bisect_right
from datetime import date, datetime
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

from core.backtesting.monthly import compound_returns, performance_summary, to_float


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    candidate = value.strip().split("T", 1)[0]
    try:
        return date.fromisoformat(candidate)
    except ValueError:
        return None


def parse_effective_date(value: str | None) -> date | None:
    return parse_date(value)


def read_daily_ohlcv(path: Path, *, min_close: float | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Read daily OHLCV and return valid close rows plus quality diagnostics."""

    valid_rows: list[dict[str, Any]] = []
    total_rows = 0
    invalid_ohlc_rows = 0
    suspicious_price_rows = 0
    zero_volume_rows = 0
    constant_high_low_rows = 0

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            total_rows += 1
            item_date = parse_date(row.get("Date") or row.get("date"))
            open_ = to_float(row.get("Open"))
            high = to_float(row.get("High"))
            low = to_float(row.get("Low"))
            close = to_float(row.get("Close"))
            volume = to_float(row.get("Volume")) or 0.0
            if volume == 0:
                zero_volume_rows += 1
            if high is not None and low is not None and high == low:
                constant_high_low_rows += 1
            invalid_ohlc = item_date is None or open_ is None or high is None or low is None or close is None
            if not invalid_ohlc and (high < low or close <= 0):
                invalid_ohlc = True
            if not invalid_ohlc and min_close is not None and close is not None and close < min_close:
                suspicious_price_rows += 1
                invalid_ohlc = True
            if invalid_ohlc:
                invalid_ohlc_rows += 1
                continue
            valid_rows.append(
                {
                    "date": item_date,
                    "open": open_,
                    "high": high,
                    "low": low,
                    "close": close,
                    "volume": volume,
                    "zero_volume": volume == 0,
                }
            )

    valid_rows.sort(key=lambda row: row["date"])
    return valid_rows, {
        "source_path": str(path),
        "total_rows": total_rows,
        "valid_rows": len(valid_rows),
        "invalid_ohlc_rows": invalid_ohlc_rows,
        "suspicious_price_rows": suspicious_price_rows,
        "min_close_filter": min_close,
        "zero_volume_rows": zero_volume_rows,
        "constant_high_low_rows": constant_high_low_rows,
        "min_date": valid_rows[0]["date"].isoformat() if valid_rows else None,
        "max_date": valid_rows[-1]["date"].isoformat() if valid_rows else None,
    }


def first_row_after(rows: list[dict[str, Any]], dates: list[date], target: date) -> dict[str, Any] | None:
    index = bisect_right(dates, target)
    if index >= len(rows):
        return None
    return rows[index]


def pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    x_mean = mean(xs)
    y_mean = mean(ys)
    x_stdev = pstdev(xs)
    y_stdev = pstdev(ys)
    if x_stdev == 0 or y_stdev == 0:
        return None
    covariance = mean((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys, strict=True))
    return covariance / (x_stdev * y_stdev)


def backtest_effective_date_proxy(
    signal_rows: list[dict[str, Any]],
    daily_rows: list[dict[str, Any]],
    *,
    signal_col: str,
    effective_ts_col: str,
    cost_bps: float,
    max_holding_days: int | None = 50,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Backtest monthly signals against a daily proxy using only future closes.

    Entry uses the first proxy close strictly after the signal's effective date.
    Exit uses the first proxy close strictly after the next signal's effective
    date. This keeps the proxy check aligned with the decision clock without
    pretending that a continuous proxy is an executable contract series.
    """

    if not daily_rows:
        return [], performance_summary([], 1.0)

    sorted_signals = sorted(
        (row for row in signal_rows if parse_effective_date(row.get(effective_ts_col)) is not None),
        key=lambda row: str(row[effective_ts_col]),
    )
    daily_dates = [row["date"] for row in daily_rows]
    out: list[dict[str, Any]] = []
    returns: list[float] = []
    equity = 1.0
    prev_position = 0.0
    skipped_signal_gaps = 0

    for index, row in enumerate(sorted_signals[:-1]):
        signal = to_float(row.get(signal_col))
        effective_date = parse_effective_date(row.get(effective_ts_col))
        next_effective_date = parse_effective_date(sorted_signals[index + 1].get(effective_ts_col))
        if signal is None or effective_date is None or next_effective_date is None:
            continue
        if max_holding_days is not None and (next_effective_date - effective_date).days > max_holding_days:
            skipped_signal_gaps += 1
            prev_position = 0.0
            continue
        entry = first_row_after(daily_rows, daily_dates, effective_date)
        exit_ = first_row_after(daily_rows, daily_dates, next_effective_date)
        if entry is None or exit_ is None or exit_["date"] <= entry["date"]:
            continue
        benchmark_return = exit_["close"] / entry["close"] - 1.0
        turnover = abs(signal - prev_position)
        cost = turnover * cost_bps / 10000.0
        strategy_return = signal * benchmark_return - cost
        equity *= 1.0 + strategy_return
        returns.append(strategy_return)
        out.append(
            {
                "decision_month": row.get("decision_month") or row.get("month"),
                "decision_effective_ts": row.get(effective_ts_col),
                "entry_date": entry["date"].isoformat(),
                "exit_date": exit_["date"].isoformat(),
                "entry_close": entry["close"],
                "exit_close": exit_["close"],
                "entry_volume": entry["volume"],
                "exit_volume": exit_["volume"],
                "entry_zero_volume": entry["zero_volume"],
                "exit_zero_volume": exit_["zero_volume"],
                "signal": signal,
                "position": signal,
                "benchmark_return": benchmark_return,
                "turnover": turnover,
                "cost": cost,
                "strategy_return": strategy_return,
                "equity": equity,
            }
        )
        prev_position = signal

    summary = performance_summary(returns, equity)
    proxy_returns = [float(row["benchmark_return"]) for row in out]
    signals = [float(row["signal"]) for row in out]
    summary["proxy_benchmark"] = performance_summary(proxy_returns, compound_returns(proxy_returns))
    summary["signal_future_return_correlation"] = pearson(signals, proxy_returns)
    summary["nonzero_signal_observations"] = sum(1 for value in signals if value != 0)
    summary["entry_zero_volume_rows"] = sum(1 for row in out if row["entry_zero_volume"])
    summary["exit_zero_volume_rows"] = sum(1 for row in out if row["exit_zero_volume"])
    summary["skipped_signal_gaps"] = skipped_signal_gaps
    summary["max_holding_days"] = max_holding_days
    return out, summary

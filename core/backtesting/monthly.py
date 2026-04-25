"""Small monthly time-series helpers for proxy strategy research."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv_rows(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fieldnames})


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def to_float(value: Any) -> float | None:
    if value in (None, "", ".", "NA", "nan"):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(parsed) or math.isinf(parsed):
        return None
    return parsed


def clip(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def rolling_zscore(values: list[float | None], lookback: int) -> list[float | None]:
    """Return z-scores using the previous ``lookback`` observations only."""

    zscores: list[float | None] = []
    for index, value in enumerate(values):
        if value is None or index < lookback:
            zscores.append(None)
            continue
        window = [item for item in values[index - lookback : index] if item is not None]
        if len(window) < lookback:
            zscores.append(None)
            continue
        stdev = pstdev(window)
        if stdev == 0:
            zscores.append(None)
            continue
        zscores.append((value - mean(window)) / stdev)
    return zscores


def backtest_next_complete_month(
    rows: list[dict[str, Any]],
    *,
    price_col: str,
    signal_col: str,
    cost_bps: float,
    skip_months: int = 1,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Backtest a monthly signal using the next complete monthly proxy return.

    If a signal is based on month ``t`` data with conservative availability in
    the middle of month ``t+1``, the default ``skip_months=1`` uses the return
    from month ``t+1`` to month ``t+2``. This avoids giving the strategy the
    full month ``t+1`` average price at a time when part of that month had
    already elapsed.
    """

    out: list[dict[str, Any]] = []
    equity = 1.0
    prev_position = 0.0
    monthly_returns: list[float] = []

    for index, row in enumerate(rows):
        signal = to_float(row.get(signal_col))
        if signal is None:
            continue
        start_index = index + skip_months
        end_index = start_index + 1
        if end_index >= len(rows):
            continue
        start_price = to_float(rows[start_index].get(price_col))
        end_price = to_float(rows[end_index].get(price_col))
        if start_price is None or end_price is None or start_price <= 0:
            continue
        benchmark_return = end_price / start_price - 1.0
        turnover = abs(signal - prev_position)
        cost = turnover * cost_bps / 10000.0
        strategy_return = signal * benchmark_return - cost
        equity *= 1.0 + strategy_return
        monthly_returns.append(strategy_return)
        out.append(
            {
                "decision_month": row.get("month"),
                "decision_effective_ts": row.get("effective_ts"),
                "return_start_month": rows[start_index].get("month"),
                "return_end_month": rows[end_index].get("month"),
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

    return out, performance_summary(monthly_returns, equity)


def performance_summary(returns: list[float], ending_equity: float) -> dict[str, Any]:
    if not returns:
        return {
            "observations": 0,
            "ending_equity": ending_equity,
            "annualized_return": None,
            "annualized_volatility": None,
            "sharpe": None,
            "max_drawdown": None,
            "hit_rate": None,
        }

    avg = mean(returns)
    vol = pstdev(returns)
    annualized_return = ending_equity ** (12 / len(returns)) - 1 if ending_equity > 0 else None
    annualized_volatility = vol * math.sqrt(12)
    sharpe = (avg / vol) * math.sqrt(12) if vol else None
    hit_rate = sum(1 for item in returns if item > 0) / len(returns)

    equity = 1.0
    peak = 1.0
    max_drawdown = 0.0
    for item in returns:
        equity *= 1.0 + item
        peak = max(peak, equity)
        drawdown = equity / peak - 1.0
        max_drawdown = min(max_drawdown, drawdown)

    return {
        "observations": len(returns),
        "ending_equity": ending_equity,
        "annualized_return": annualized_return,
        "annualized_volatility": annualized_volatility,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
        "hit_rate": hit_rate,
    }


def compound_returns(returns: list[float]) -> float:
    equity = 1.0
    for item in returns:
        equity *= 1.0 + item
    return equity


def summarize_trade_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    returns = [float(row["strategy_return"]) for row in rows]
    return performance_summary(returns, compound_returns(returns))


def split_trade_rows(rows: list[dict[str, Any]], split_month: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    before = [row for row in rows if str(row["return_start_month"]) < split_month]
    after = [row for row in rows if str(row["return_start_month"]) >= split_month]
    return before, after


def filter_trade_rows(
    rows: list[dict[str, Any]],
    *,
    start_month: str | None = None,
    end_month: str | None = None,
) -> list[dict[str, Any]]:
    filtered = rows
    if start_month is not None:
        filtered = [row for row in filtered if str(row["return_start_month"]) >= start_month]
    if end_month is not None:
        filtered = [row for row in filtered if str(row["return_start_month"]) < end_month]
    return filtered

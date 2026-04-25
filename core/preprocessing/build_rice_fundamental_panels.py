"""Build rice annual supply/use fundamentals and monthly regime panels."""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def parse_float(value: Any) -> float | None:
    if value in (None, "", ".", "NA", "...", "…"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def slug(value: str) -> str:
    text = value.lower().replace("-", "_")
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text


def iso_utc(year: int, month: int, day: int) -> str:
    return datetime(year, month, day, tzinfo=UTC).isoformat()


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fieldnames})


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def build_world_supply_annual(root: Path) -> list[dict[str, Any]]:
    source_path = root / "rice/data/raw/usda_ers/rice_yearbook/world-rice-supply-and-utilization-196061-to-present.csv"
    by_year: dict[int, dict[str, Any]] = {}
    for raw in read_csv_rows(source_path):
        if raw.get("LOCATION_DESCRIPTION") != "WORLD TOTAL":
            continue
        year = int(float(raw["YEAR"]))
        stat = raw.get("STATISTIC_DESCRIPTION", "")
        value = parse_float(raw.get("VALUE"))
        if value is None:
            continue
        item = by_year.setdefault(
            year,
            {
                "fundamental_year": year,
                "marketing_year": f"{year}/{str(year + 1)[-2:]}",
                "event_ts": f"{year}-08-01",
                "period_end": f"{year + 1}-07-31",
                "effective_ts": iso_utc(year + 2, 1, 1),
                "source": "USDA ERS Rice Yearbook",
                "source_file": str(source_path),
                "source_version": "downloaded_current_vintage",
                "timestamp_note": "Current-vintage ERS annual data; conservatively effective on Jan 1 after the marketing year has fully ended.",
            },
        )
        item[slug(stat)] = value

    rows = [by_year[year] for year in sorted(by_year)]
    previous: dict[str, float] = {}
    for row in rows:
        production = row.get("production")
        use = row.get("total_domestic_use")
        ending = row.get("ending_stocks")
        stock_use = row.get("stocks_to_use_ratio")
        if production is not None and use:
            row["production_minus_domestic_use"] = production - use
            row["production_minus_domestic_use_pct"] = (production - use) / use * 100
        if ending is not None and use:
            row["ending_stocks_to_use_calc_pct"] = ending / use * 100
        if stock_use is not None and "stocks_to_use_ratio" in previous:
            row["stocks_to_use_yoy_change_pct_points"] = stock_use - previous["stocks_to_use_ratio"]
        if production is not None and previous.get("production"):
            row["production_yoy_pct"] = production / previous["production"] - 1
        if ending is not None and previous.get("ending_stocks"):
            row["ending_stocks_yoy_pct"] = ending / previous["ending_stocks"] - 1
        for key in ["stocks_to_use_ratio", "production", "ending_stocks"]:
            value = row.get(key)
            if value is not None:
                previous[key] = float(value)
    return rows


def latest_effective_annual(annual_rows: list[dict[str, Any]], effective_ts: str) -> dict[str, Any] | None:
    selected = None
    for row in annual_rows:
        if str(row["effective_ts"]) <= effective_ts:
            selected = row
        else:
            break
    return selected


def build_monthly_regime_panel(root: Path, annual_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    monthly_path = root / "rice/data/preprocessed/rice_proxy_panel_monthly.csv"
    monthly_rows = read_csv_rows(monthly_path)
    out: list[dict[str, Any]] = []
    annual_fields = [
        "fundamental_year",
        "marketing_year",
        "effective_ts",
        "stocks_to_use_ratio",
        "stocks_to_use_yoy_change_pct_points",
        "ending_stocks",
        "ending_stocks_yoy_pct",
        "production",
        "production_yoy_pct",
        "total_domestic_use",
        "production_minus_domestic_use",
        "production_minus_domestic_use_pct",
    ]
    for row in monthly_rows:
        item = dict(row)
        annual = latest_effective_annual(annual_rows, row["effective_ts"])
        if annual:
            item["fundamental_effective_ts"] = annual["effective_ts"]
            for field in annual_fields:
                item[f"world_{field}"] = annual.get(field)
        out.append(item)
    return out


def collect_fieldnames(rows: list[dict[str, Any]]) -> list[str]:
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    return fields


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()

    annual_rows = build_world_supply_annual(root)
    monthly_rows = build_monthly_regime_panel(root, annual_rows)

    annual_path = root / "rice/data/cleaned/fundamentals/world_supply_use_annual.csv"
    monthly_path = root / "rice/data/preprocessed/rice_supply_regime_panel_monthly.csv"
    summary_path = root / "rice/data/preprocessed/rice_supply_regime_panel_summary.json"
    write_csv(annual_path, annual_rows, collect_fieldnames(annual_rows))
    write_csv(monthly_path, monthly_rows, collect_fieldnames(monthly_rows))
    write_json(
        summary_path,
        {
            "annual_rows": len(annual_rows),
            "monthly_rows": len(monthly_rows),
            "annual_path": str(annual_path.relative_to(root)),
            "monthly_path": str(monthly_path.relative_to(root)),
            "min_fundamental_year": annual_rows[0]["fundamental_year"] if annual_rows else None,
            "max_fundamental_year": annual_rows[-1]["fundamental_year"] if annual_rows else None,
            "timestamp_policy": "Annual marketing-year data is current-vintage ERS history and is conservatively effective Jan 1 of year+2.",
            "warning": "This is a regime proxy, not report-as-released history.",
        },
    )
    print(f"Wrote {len(annual_rows)} annual rows and {len(monthly_rows)} monthly rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

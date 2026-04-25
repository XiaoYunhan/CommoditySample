"""Build cleaned rice price, FX, and origin-export panels."""

from __future__ import annotations

import argparse
import calendar
import csv
import json
import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


FRED_SERIES = {
    "PRICENPQUSDM": ("rice_thailand_global_usd_mt", "monthly"),
    "DEXTHUS": ("usd_thb", "daily"),
    "DEXINUS": ("usd_inr", "daily"),
    "DEXCHUS": ("usd_cny", "daily"),
    "DCOILBRENTEU": ("brent_usd_bbl", "daily"),
}

WORLD_BANK_COLUMNS = {
    "Rice, Thai 5% ": "rice_thai_5pct_usd_mt",
    "Rice, Thai 25% ": "rice_thai_25pct_usd_mt",
    "Rice, Thai A.1": "rice_thai_a1_usd_mt",
    "Rice, Viet Namese 5%": "rice_vietnam_5pct_usd_mt",
}

MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).replace(microsecond=0).isoformat()


def parse_float(value: Any) -> float | None:
    if value in (None, "", ".", "...", "…", "NA"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def month_end(value: date) -> date:
    return date(value.year, value.month, calendar.monthrange(value.year, value.month)[1])


def monthly_effective_ts(month_start: date) -> str:
    return iso_utc(datetime.combine(month_end(month_start) + timedelta(days=15), datetime.min.time(), tzinfo=UTC))


def daily_effective_ts(value: date) -> str:
    return iso_utc(datetime.combine(value + timedelta(days=1), datetime.min.time(), tzinfo=UTC))


def infer_unit(variable: str) -> str:
    if variable.endswith("_usd_mt"):
        return "USD/metric_ton"
    if variable.endswith("_usd_bbl"):
        return "USD/barrel"
    if variable.startswith("usd_"):
        return "local_currency_per_USD"
    return "unknown"


def slug(value: str) -> str:
    text = value.lower()
    text = text.replace("%", "pct")
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text


def read_fred_csv(path: Path, series_id: str, ingested_at: str) -> list[dict[str, Any]]:
    variable, frequency = FRED_SERIES[series_id]
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            value = parse_float(raw.get(series_id))
            if value is None:
                continue
            obs_date = date.fromisoformat(raw["observation_date"])
            if frequency == "monthly":
                period_end = month_end(obs_date).isoformat()
                effective_ts = monthly_effective_ts(obs_date)
            else:
                period_end = obs_date.isoformat()
                effective_ts = daily_effective_ts(obs_date)
            rows.append(
                {
                    "event_ts": obs_date.isoformat(),
                    "period_end": period_end,
                    "effective_ts": effective_ts,
                    "frequency": frequency,
                    "source": "FRED",
                    "source_series": series_id,
                    "variable": variable,
                    "value": value,
                    "unit": infer_unit(variable),
                    "source_file": str(path),
                    "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
                    "ingested_at": ingested_at,
                    "source_version": "downloaded_current_vintage",
                }
            )
    return rows


def parse_world_bank_month(value: str) -> date:
    year_text, month_text = value.split("M", 1)
    return date(int(year_text), int(month_text), 1)


def read_world_bank_sheet(path: Path, sheet_name: str, header_row: int, data_start_row: int, frequency: str, ingested_at: str) -> list[dict[str, Any]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    worksheet = workbook[sheet_name]
    headers = list(next(worksheet.iter_rows(min_row=header_row, max_row=header_row, values_only=True)))
    units = list(next(worksheet.iter_rows(min_row=header_row + 1, max_row=header_row + 1, values_only=True)))
    selected = {index: WORLD_BANK_COLUMNS[header] for index, header in enumerate(headers) if header in WORLD_BANK_COLUMNS}
    rows: list[dict[str, Any]] = []
    for raw in worksheet.iter_rows(min_row=data_start_row, values_only=True):
        if raw[0] in (None, ""):
            continue
        if frequency == "monthly":
            obs_date = parse_world_bank_month(str(raw[0]))
            period_end = month_end(obs_date).isoformat()
            effective_ts = monthly_effective_ts(obs_date)
        else:
            obs_date = date(int(raw[0]), 1, 1)
            period_end = date(int(raw[0]), 12, 31).isoformat()
            effective_ts = iso_utc(datetime(int(raw[0]) + 1, 4, 1, tzinfo=UTC))
        for index, variable in selected.items():
            value = parse_float(raw[index] if index < len(raw) else None)
            if value is None:
                continue
            rows.append(
                {
                    "event_ts": obs_date.isoformat(),
                    "period_end": period_end,
                    "effective_ts": effective_ts,
                    "frequency": frequency,
                    "source": "World Bank Commodity Markets",
                    "source_series": headers[index],
                    "variable": variable,
                    "value": value,
                    "unit": units[index] if index < len(units) and units[index] else infer_unit(variable),
                    "source_file": str(path),
                    "source_url": "https://www.worldbank.org/en/research/commodity-markets",
                    "ingested_at": ingested_at,
                    "source_version": "downloaded_current_vintage",
                }
            )
    return rows


def read_ers_origin_export_prices(path: Path, ingested_at: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            month = MONTHS.get(raw.get("REFERENCE_PERIOD_DESCRIPTION", ""))
            if not month:
                continue
            value = parse_float(raw.get("VALUE"))
            if value is None:
                continue
            year = int(raw["YEAR"])
            obs_date = date(year, month, 1)
            location = slug(raw.get("LOCATION_DESCRIPTION", "unknown"))
            grade = slug(raw.get("CLASS_DESCRIPTION", "unknown"))
            variable = f"ers_export_price_{location}_{grade}_usd_mt"
            rows.append(
                {
                    "event_ts": obs_date.isoformat(),
                    "period_end": month_end(obs_date).isoformat(),
                    "effective_ts": monthly_effective_ts(obs_date),
                    "frequency": "monthly",
                    "source": "USDA ERS Rice Yearbook",
                    "source_series": raw.get("TABLE_NAME"),
                    "variable": variable,
                    "value": value,
                    "unit": raw.get("UNIT_DESCRIPTION") or "DOLLARS PER METRIC TON",
                    "source_file": str(path),
                    "source_url": "https://www.ers.usda.gov/data-products/rice-yearbook",
                    "ingested_at": ingested_at,
                    "source_version": "downloaded_current_vintage",
                    "location": raw.get("LOCATION_DESCRIPTION"),
                    "class": raw.get("CLASS_DESCRIPTION"),
                    "table_number": raw.get("TABLE_NUMBER"),
                }
            )
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fieldnames})


def collect_fieldnames(rows: list[dict[str, Any]], leading: list[str]) -> list[str]:
    fields = list(leading)
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    return fields


def build_monthly_proxy_panel(fred_rows: list[dict[str, Any]], wb_rows: list[dict[str, Any]], ers_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    panel: dict[str, dict[str, Any]] = {}
    for row in [*fred_rows, *wb_rows, *ers_rows]:
        if row["frequency"] != "monthly":
            continue
        key = row["event_ts"][:7]
        item = panel.setdefault(
            key,
            {
                "month": key,
                "event_ts": row["event_ts"],
                "period_end": row["period_end"],
                "effective_ts": row["effective_ts"],
            },
        )
        prefix = "fred" if row["source"] == "FRED" else "world_bank" if row["source"].startswith("World Bank") else "ers"
        variable = row["variable"]
        if variable in {
            "rice_thailand_global_usd_mt",
            "rice_thai_5pct_usd_mt",
            "rice_thai_25pct_usd_mt",
            "rice_thai_a1_usd_mt",
            "rice_vietnam_5pct_usd_mt",
            "ers_export_price_thailand_100_percent_grade_b_usd_mt",
            "ers_export_price_thailand_5_percent_broken_usd_mt",
            "ers_export_price_vietnam_5_percent_broken_usd_mt",
            "ers_export_price_india_5_percent_broken_usd_mt",
            "ers_export_price_pakistan_5_percent_broken_usd_mt",
        }:
            column = variable if prefix == "ers" and variable.startswith("ers_") else f"{prefix}_{variable}"
            item[column] = row["value"]
    for row in panel.values():
        thai = row.get("world_bank_rice_thai_5pct_usd_mt") or row.get("fred_rice_thailand_global_usd_mt")
        viet = row.get("world_bank_rice_vietnam_5pct_usd_mt") or row.get("ers_export_price_vietnam_5_percent_broken_usd_mt")
        india = row.get("ers_export_price_india_5_percent_broken_usd_mt")
        pakistan = row.get("ers_export_price_pakistan_5_percent_broken_usd_mt")
        if thai is not None and viet is not None:
            row["thai_vietnam_5pct_spread_usd_mt"] = thai - viet
        if thai is not None and india is not None:
            row["thai_india_5pct_spread_usd_mt"] = thai - india
        if thai is not None and pakistan is not None:
            row["thai_pakistan_5pct_spread_usd_mt"] = thai - pakistan
    return [panel[key] for key in sorted(panel)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()

    root = args.root.resolve()
    ingested_at = iso_utc(datetime.now(UTC))
    fred_rows: list[dict[str, Any]] = []
    for series_id in FRED_SERIES:
        fred_rows.extend(read_fred_csv(root / f"rice/data/raw/fred/{series_id}.csv", series_id, ingested_at))
    wb_monthly = read_world_bank_sheet(
        root / "rice/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx",
        "Monthly Prices",
        header_row=5,
        data_start_row=7,
        frequency="monthly",
        ingested_at=ingested_at,
    )
    wb_annual = read_world_bank_sheet(
        root / "rice/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx",
        "Annual Prices (Nominal)",
        header_row=7,
        data_start_row=9,
        frequency="annual",
        ingested_at=ingested_at,
    )
    ers_origin = read_ers_origin_export_prices(
        root / "rice/data/raw/usda_ers/rice_yearbook/export-prices-for-thailand-vietnam-india-and-pakistan.csv",
        ingested_at,
    )

    cleaned_fields = [
        "event_ts",
        "period_end",
        "effective_ts",
        "frequency",
        "source",
        "source_series",
        "variable",
        "value",
        "unit",
        "source_file",
        "source_url",
        "ingested_at",
        "source_version",
        "location",
        "class",
        "table_number",
    ]
    write_csv(root / "rice/data/cleaned/market/fred_prices_fx_energy.csv", fred_rows, cleaned_fields)
    write_csv(root / "rice/data/cleaned/market/world_bank_monthly_rice_prices.csv", wb_monthly, cleaned_fields)
    write_csv(root / "rice/data/cleaned/market/world_bank_annual_rice_prices.csv", wb_annual, cleaned_fields)
    write_csv(root / "rice/data/cleaned/market/ers_origin_export_prices.csv", ers_origin, cleaned_fields)

    panel = build_monthly_proxy_panel(fred_rows, wb_monthly, ers_origin)
    write_csv(
        root / "rice/data/preprocessed/rice_proxy_panel_monthly.csv",
        panel,
        collect_fieldnames(panel, ["month", "event_ts", "period_end", "effective_ts"]),
    )

    summary = {
        "built_at": ingested_at,
        "fred_rows": len(fred_rows),
        "world_bank_monthly_rows": len(wb_monthly),
        "world_bank_annual_rows": len(wb_annual),
        "ers_origin_export_price_rows": len(ers_origin),
        "monthly_proxy_panel_rows": len(panel),
        "outputs": [
            "rice/data/cleaned/market/fred_prices_fx_energy.csv",
            "rice/data/cleaned/market/world_bank_monthly_rice_prices.csv",
            "rice/data/cleaned/market/world_bank_annual_rice_prices.csv",
            "rice/data/cleaned/market/ers_origin_export_prices.csv",
            "rice/data/preprocessed/rice_proxy_panel_monthly.csv",
        ],
        "timestamp_policy": "monthly benchmarks effective on month_end + 15 days; daily benchmarks effective on next calendar day",
    }
    output = root / "rice/data/preprocessed/rice_market_panel_summary.json"
    output.write_text(json.dumps(summary, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

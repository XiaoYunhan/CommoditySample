"""Build cleaned palm oil price, FX, and substitute panels.

This parser handles sources that are already machine-readable:

- FRED CSV files for IMF commodity prices, USD/MYR, Brent, and WTI
- World Bank Pink Sheet monthly/annual XLSX files

The output is deliberately conservative about availability time. Monthly
benchmark prices are assigned an ``effective_ts`` on the 15th day after the
observation month ends. Daily prices are assigned the next calendar day. These
are research-safe defaults, not exchange execution timestamps.
"""

from __future__ import annotations

import argparse
import calendar
import csv
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


FRED_SERIES = {
    "PPOILUSDM": ("palm_oil_usd_mt", "monthly"),
    "PSOILUSDM": ("soybean_oil_usd_mt", "monthly"),
    "PSOYBUSDM": ("soybean_usd_mt", "monthly"),
    "DEXMAUS": ("usd_myr", "daily"),
    "DCOILBRENTEU": ("brent_usd_bbl", "daily"),
    "DCOILWTICO": ("wti_usd_bbl", "daily"),
}

WORLD_BANK_MONTHLY_COLUMNS = {
    "Palm oil": "palm_oil_usd_mt",
    "Palm kernel oil": "palm_kernel_oil_usd_mt",
    "Soybean oil": "soybean_oil_usd_mt",
    "Soybeans": "soybean_usd_mt",
    "Soybean meal": "soybean_meal_usd_mt",
    "Rapeseed oil": "rapeseed_oil_usd_mt",
    "Coconut oil": "coconut_oil_usd_mt",
    "Crude oil, Brent": "brent_usd_bbl",
    "Crude oil, WTI": "wti_usd_bbl",
    "Crude oil, average": "crude_oil_average_usd_bbl",
}


@dataclass(frozen=True)
class SourceMeta:
    source: str
    source_url: str
    source_file: str
    ingested_at: str


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).replace(microsecond=0).isoformat()


def parse_float(value: Any) -> float | None:
    if value in (None, "", ".", "...", "…"):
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
                effective_ts = monthly_effective_ts(obs_date)
                period_end = month_end(obs_date).isoformat()
            else:
                effective_ts = daily_effective_ts(obs_date)
                period_end = obs_date.isoformat()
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


def infer_unit(variable: str) -> str:
    if variable.endswith("_usd_mt"):
        return "USD/metric_ton"
    if variable.endswith("_usd_bbl"):
        return "USD/barrel"
    if variable == "usd_myr":
        return "MYR_per_USD"
    return "unknown"


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fieldnames})


def parse_world_bank_month(value: str) -> date:
    year_text, month_text = value.split("M", 1)
    return date(int(year_text), int(month_text), 1)


def read_world_bank_sheet(
    path: Path,
    sheet_name: str,
    header_row: int,
    data_start_row: int,
    frequency: str,
    meta: SourceMeta,
) -> list[dict[str, Any]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    worksheet = workbook[sheet_name]
    headers = list(next(worksheet.iter_rows(min_row=header_row, max_row=header_row, values_only=True)))
    units = list(next(worksheet.iter_rows(min_row=header_row + 1, max_row=header_row + 1, values_only=True)))
    selected = {
        index: WORLD_BANK_MONTHLY_COLUMNS[header]
        for index, header in enumerate(headers)
        if header in WORLD_BANK_MONTHLY_COLUMNS
    }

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
                    "source": meta.source,
                    "source_series": headers[index],
                    "variable": variable,
                    "value": value,
                    "unit": units[index] if index < len(units) and units[index] else infer_unit(variable),
                    "source_file": meta.source_file,
                    "source_url": meta.source_url,
                    "ingested_at": meta.ingested_at,
                    "source_version": "downloaded_current_vintage",
                }
            )
    return rows


def build_monthly_proxy_panel(fred_rows: list[dict[str, Any]], wb_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    panel: dict[str, dict[str, Any]] = {}
    for row in fred_rows:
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
        item[f"fred_{row['variable']}"] = row["value"]
    for row in wb_rows:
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
        item[f"world_bank_{row['variable']}"] = row["value"]

    rows = [panel[key] for key in sorted(panel)]
    for row in rows:
        palm = row.get("fred_palm_oil_usd_mt") or row.get("world_bank_palm_oil_usd_mt")
        soy = row.get("fred_soybean_oil_usd_mt") or row.get("world_bank_soybean_oil_usd_mt")
        brent = row.get("world_bank_brent_usd_bbl")
        if palm is not None and soy is not None:
            row["palm_soyoil_spread_usd_mt"] = palm - soy
            row["palm_soyoil_ratio"] = palm / soy if soy else None
        if palm is not None and brent is not None:
            row["palm_brent_ratio"] = palm / brent if brent else None
    return rows


def collect_fieldnames(rows: list[dict[str, Any]], leading: list[str]) -> list[str]:
    fields = list(leading)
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
    ingested_at = iso_utc(datetime.now(UTC))

    fred_rows: list[dict[str, Any]] = []
    for series_id in FRED_SERIES:
        fred_rows.extend(read_fred_csv(root / f"palm_oil/data/raw/fred/{series_id}.csv", series_id, ingested_at))

    wb_monthly = read_world_bank_sheet(
        root / "palm_oil/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx",
        "Monthly Prices",
        header_row=5,
        data_start_row=7,
        frequency="monthly",
        meta=SourceMeta(
            source="World Bank Commodity Markets",
            source_url="https://www.worldbank.org/en/research/commodity-markets",
            source_file="palm_oil/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx",
            ingested_at=ingested_at,
        ),
    )
    wb_annual = read_world_bank_sheet(
        root / "palm_oil/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx",
        "Annual Prices (Nominal)",
        header_row=7,
        data_start_row=9,
        frequency="annual",
        meta=SourceMeta(
            source="World Bank Commodity Markets",
            source_url="https://www.worldbank.org/en/research/commodity-markets",
            source_file="palm_oil/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx",
            ingested_at=ingested_at,
        ),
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
    ]
    write_csv(root / "palm_oil/data/cleaned/market/fred_prices_fx_energy.csv", fred_rows, cleaned_fields)
    write_csv(root / "palm_oil/data/cleaned/market/world_bank_monthly_prices.csv", wb_monthly, cleaned_fields)
    write_csv(root / "palm_oil/data/cleaned/market/world_bank_annual_prices.csv", wb_annual, cleaned_fields)

    panel = build_monthly_proxy_panel(fred_rows, wb_monthly)
    write_csv(
        root / "palm_oil/data/preprocessed/palm_oil_proxy_panel_monthly.csv",
        panel,
        collect_fieldnames(panel, ["month", "event_ts", "period_end", "effective_ts"]),
    )

    summary = {
        "built_at": ingested_at,
        "fred_rows": len(fred_rows),
        "world_bank_monthly_rows": len(wb_monthly),
        "world_bank_annual_rows": len(wb_annual),
        "monthly_proxy_panel_rows": len(panel),
        "outputs": [
            "palm_oil/data/cleaned/market/fred_prices_fx_energy.csv",
            "palm_oil/data/cleaned/market/world_bank_monthly_prices.csv",
            "palm_oil/data/cleaned/market/world_bank_annual_prices.csv",
            "palm_oil/data/preprocessed/palm_oil_proxy_panel_monthly.csv",
        ],
        "timestamp_policy": "monthly benchmarks effective on month_end + 15 days; daily benchmarks effective on next calendar day",
    }
    output = root / "palm_oil/data/preprocessed/palm_oil_market_panel_summary.json"
    output.write_text(__import__("json").dumps(summary, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(__import__("json").dumps(summary, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

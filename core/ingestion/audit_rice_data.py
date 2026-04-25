"""Audit rice data coverage for long-horizon fundamental backtests."""

from __future__ import annotations

import argparse
import csv
import json
import zipfile
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Iterable


def read_json(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError(f"{path} must contain a JSON list")
    return data


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize_date(value: str | None) -> str | None:
    if not value:
        return None
    stripped = value.strip().split("T", 1)[0]
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(stripped, fmt).date().isoformat()
        except ValueError:
            continue
    return stripped


def parse_iso_date(value: str | None) -> date | None:
    normalized = normalize_date(value)
    if not normalized:
        return None
    try:
        return date.fromisoformat(normalized)
    except ValueError:
        return None


def add_date(summary: dict[str, Any], field: str, value: str | None) -> None:
    normalized = normalize_date(value)
    if not normalized:
        return
    current_min = summary.get(f"{field}_min")
    current_max = summary.get(f"{field}_max")
    if current_min is None or normalized < current_min:
        summary[f"{field}_min"] = normalized
    if current_max is None or normalized > current_max:
        summary[f"{field}_max"] = normalized


def coverage_from_download_log(rows: list[dict[str, Any]]) -> dict[str, Any]:
    dates = [parse_iso_date(row.get("release_ts")) for row in rows if row.get("status") != "failed"]
    dates = [item for item in dates if item is not None]
    return {
        "rows": len(rows),
        "failures": sum(1 for row in rows if row.get("status") == "failed"),
        "downloaded_or_existing": sum(1 for row in rows if row.get("status") != "failed"),
        "size_bytes": sum(row.get("size_bytes") or 0 for row in rows),
        "release_min": min(dates).isoformat() if dates else None,
        "release_max": max(dates).isoformat() if dates else None,
    }


def manifest_coverage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    dates = [parse_iso_date(row.get("release_ts")) for row in rows]
    dates = [item for item in dates if item is not None]
    sources: Counter[str] = Counter(row.get("source") or "unknown" for row in rows)
    return {
        "rows": len(rows),
        "sources": dict(sorted(sources.items())),
        "release_min": min(dates).isoformat() if dates else None,
        "release_max": max(dates).isoformat() if dates else None,
    }


def iter_wasde_rows(path: Path) -> Iterable[dict[str, str]]:
    if path.suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            yield from csv.DictReader(handle)
    elif path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.lower().endswith(".csv"):
                    with archive.open(name) as raw_handle:
                        text = (line.decode("utf-8-sig") for line in raw_handle)
                        yield from csv.DictReader(text)


def audit_wasde(root: Path) -> dict[str, Any]:
    source_dir = root / "rice/data/raw/usda_wasde/historical_as_released"
    files = sorted(path for path in source_dir.glob("*") if path.suffix in {".csv", ".zip"})
    summary: dict[str, Any] = {
        "source_dir": str(source_dir),
        "file_count": len(files),
        "csv_count": sum(1 for path in files if path.suffix == ".csv"),
        "zip_count": sum(1 for path in files if path.suffix == ".zip"),
        "total_rows": 0,
        "rice_rows": 0,
        "unique_release_dates": 0,
        "unique_rice_release_dates": 0,
    }
    release_dates: set[str] = set()
    rice_release_dates: set[str] = set()
    commodities: Counter[str] = Counter()

    for path in files:
        for row in iter_wasde_rows(path):
            summary["total_rows"] += 1
            commodity = row.get("Commodity", "")
            commodities[commodity] += 1
            release_date = row.get("ReleaseDate")
            if release_date:
                release_dates.add(normalize_date(release_date) or release_date)
                add_date(summary, "release_date", release_date)
            if commodity == "Rice":
                summary["rice_rows"] += 1
                if release_date:
                    rice_release_dates.add(normalize_date(release_date) or release_date)
                    add_date(summary, "rice_release_date", release_date)

    summary["unique_release_dates"] = len(release_dates)
    summary["unique_rice_release_dates"] = len(rice_release_dates)
    summary["top_commodities"] = dict(commodities.most_common(10))
    return summary


def audit_cftc(root: Path) -> dict[str, Any]:
    source_dir = root / "rice/data/raw/cftc/disaggregated_futures_only"
    files = sorted(source_dir.glob("*_fut_disagg_txt.zip"))
    summary: dict[str, Any] = {
        "source_dir": str(source_dir),
        "zip_count": len(files),
        "total_rows": 0,
        "rough_rice_rows": 0,
        "unique_rough_rice_report_dates": 0,
    }
    rice_dates: set[str] = set()
    for path in files:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.lower().endswith(".txt"):
                    continue
                with archive.open(name) as raw_handle:
                    text = (line.decode("utf-8-sig") for line in raw_handle)
                    for row in csv.DictReader(text):
                        summary["total_rows"] += 1
                        market = row.get("Market_and_Exchange_Names", "").strip()
                        if market == "ROUGH RICE - CHICAGO BOARD OF TRADE":
                            summary["rough_rice_rows"] += 1
                            report_date = row.get("Report_Date_as_YYYY-MM-DD") or row.get(
                                "Report_Date_as_MM_DD_YYYY"
                            )
                            if report_date:
                                rice_dates.add(normalize_date(report_date) or report_date)
                                add_date(summary, "rough_rice_report_date", report_date)
    summary["unique_rough_rice_report_dates"] = len(rice_dates)
    return summary


def fred_csv_coverage(path: Path, series_id: str) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    dates = []
    observations = 0
    with path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            value = row.get(series_id)
            if value in (None, "", "."):
                continue
            item_date = parse_iso_date(row.get("observation_date"))
            if item_date:
                dates.append(item_date)
                observations += 1
    return {
        "exists": True,
        "observations": observations,
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
    }


def date_csv_coverage(path: Path, date_field: str) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    rows = 0
    dates = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows += 1
            item_date = parse_iso_date(row.get(date_field))
            if item_date is None and row.get(date_field):
                try:
                    item_date = datetime.strptime(row[date_field], "%Y-%m").date()
                except ValueError:
                    item_date = None
            if item_date:
                dates.append(item_date)
    return {
        "exists": True,
        "rows": rows,
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
    }


def year_month_csv_coverage(path: Path, year_field: str, month_field: str) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    rows = 0
    dates = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows += 1
            try:
                item_date = date(int(row[year_field]), int(row[month_field]), 1)
            except (KeyError, TypeError, ValueError):
                continue
            dates.append(item_date)
    return {
        "exists": True,
        "rows": rows,
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
    }


def yahoo_ohlcv_quality(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    rows = 0
    dates = []
    zero_volume_rows = 0
    constant_high_low_rows = 0
    invalid_ohlc_rows = 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows += 1
            item_date = parse_iso_date(row.get("Date"))
            if item_date:
                dates.append(item_date)
            try:
                high = float(row.get("High") or "nan")
                low = float(row.get("Low") or "nan")
                close = float(row.get("Close") or "nan")
                volume = float(row.get("Volume") or "0")
            except ValueError:
                invalid_ohlc_rows += 1
                continue
            if volume == 0:
                zero_volume_rows += 1
            if high == low:
                constant_high_low_rows += 1
            if high < low or close <= 0:
                invalid_ohlc_rows += 1
    return {
        "exists": True,
        "rows": rows,
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
        "zero_volume_rows": zero_volume_rows,
        "constant_high_low_rows": constant_high_low_rows,
        "invalid_ohlc_rows": invalid_ohlc_rows,
        "quality_note": "Yahoo continuous futures proxy only; not contract-level exchange data.",
    }


def csv_file_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    row_count = 0
    min_year = None
    max_year = None
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            row_count += 1
            year_text = row.get("YEAR")
            try:
                year = int(float(year_text)) if year_text else None
            except ValueError:
                year = None
            if year is not None:
                min_year = year if min_year is None else min(min_year, year)
                max_year = year if max_year is None else max(max_year, year)
    return {"exists": True, "rows": row_count, "min_year": min_year, "max_year": max_year}


def has_years(coverage: dict[str, Any], years: int) -> bool:
    min_date = parse_iso_date(coverage.get("min_date") or coverage.get("release_min"))
    max_date = parse_iso_date(coverage.get("max_date") or coverage.get("release_max"))
    if min_date is None or max_date is None:
        return False
    return (max_date - min_date).days >= years * 365


def audit(root: Path) -> dict[str, Any]:
    current_manifest = read_json(root / "rice/reports/report_manifest.json")
    historical_manifest = read_json(root / "rice/reports/historical_manifest.json")
    current_log = read_jsonl(root / "rice/reports/report_manifest.downloaded.jsonl")
    historical_log = read_jsonl(root / "rice/reports/historical_manifest.downloaded.jsonl")

    fred = {
        series: fred_csv_coverage(root / f"rice/data/raw/fred/{series}.csv", series)
        for series in ["PRICENPQUSDM", "DEXTHUS", "DEXINUS", "DEXCHUS", "DCOILBRENTEU"]
    }
    wasde = audit_wasde(root)
    cftc = audit_cftc(root)
    yearbook = {
        "export_prices": csv_file_summary(root / "rice/data/raw/usda_ers/rice_yearbook/export-prices-for-thailand-vietnam-india-and-pakistan.csv"),
        "world_supply_use": csv_file_summary(root / "rice/data/raw/usda_ers/rice_yearbook/world-rice-supply-and-utilization-196061-to-present.csv"),
        "world_trade": csv_file_summary(root / "rice/data/raw/usda_ers/rice_yearbook/world-rice-trade-milled-basis-exports-and-imports-of-selected-countries-or-regions.csv"),
        "us_prices": csv_file_summary(root / "rice/data/raw/usda_ers/rice_yearbook/us-rough-and-milled-rice-prices-monthly-and-marketing-year.csv"),
    }
    esmis_downloaded = [
        row
        for row in historical_log
        if row.get("status") != "failed" and row.get("source") == "USDA FAS ESMIS"
    ]
    migrated_raw = {
        "yahoo_zr_continuous_proxy": yahoo_ohlcv_quality(root / "rice/data/raw/yahoo/ZR_F_continuous_proxy.csv"),
        "noaa_nino34_recent_seed": year_month_csv_coverage(
            root / "rice/data/raw/noaa/nino34_recent_external_seed.csv", "Year", "Month"
        ),
        "fao_all_rice_price_index_recent": date_csv_coverage(
            root / "rice/data/raw/fao/fao_all_rice_price_index_recent.csv", "Date"
        ),
        "policy_events_seed": date_csv_coverage(
            root / "rice/data/raw/policy_events/rice_policy_events_seed.csv", "event_date"
        ),
    }

    sufficiency = {
        "international_price_history_10y": has_years(fred["PRICENPQUSDM"], 10),
        "origin_export_price_history_20y": bool(yearbook["export_prices"].get("exists"))
        and (yearbook["export_prices"].get("min_year") or 9999) <= 2006
        and (yearbook["export_prices"].get("max_year") or 0) >= 2025,
        "world_supply_history_20y": bool(yearbook["world_supply_use"].get("exists"))
        and (yearbook["world_supply_use"].get("min_year") or 9999) <= 2006
        and (yearbook["world_supply_use"].get("max_year") or 0) >= 2025,
        "wasde_rice_as_released_10y": (wasde.get("rice_release_date_min") or "9999") <= "2016-04-25"
        and (wasde.get("rice_release_date_max") or "0000") >= "2026-04-01",
        "grain_wmt_point_in_time_10y": len(esmis_downloaded) >= 100,
        "cftc_rough_rice_positioning_10y": (cftc.get("rough_rice_report_date_min") or "9999") <= "2016-04-25"
        and (cftc.get("rough_rice_report_date_max") or "0000") >= "2026-04-01",
        "market_proxy_panel_built": (root / "rice/data/preprocessed/rice_proxy_panel_monthly.csv").exists(),
        "rough_rice_yahoo_continuous_proxy_20y": has_years(migrated_raw["yahoo_zr_continuous_proxy"], 20),
        "recent_fao_rice_index_seed_exists": migrated_raw["fao_all_rice_price_index_recent"].get("exists", False),
        "recent_noaa_nino34_seed_exists": migrated_raw["noaa_nino34_recent_seed"].get("exists", False),
        "policy_event_seed_exists": migrated_raw["policy_events_seed"].get("exists", False),
        "rough_rice_contract_level_market_data_10y": False,
        "rough_rice_volume_open_interest_10y": False,
        "cash_forward_basis_history": False,
        "import_policy_event_table": False,
        "point_in_time_weather_forecasts": False,
    }
    sufficiency["spot_proxy_research_ready"] = all(
        sufficiency[key]
        for key in [
            "international_price_history_10y",
            "origin_export_price_history_20y",
            "world_supply_history_20y",
            "wasde_rice_as_released_10y",
            "grain_wmt_point_in_time_10y",
        ]
    )
    sufficiency["overall_backtest_ready"] = all(
        sufficiency[key]
        for key in [
            "spot_proxy_research_ready",
            "rough_rice_contract_level_market_data_10y",
            "rough_rice_volume_open_interest_10y",
        ]
    )

    return {
        "audited_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "download_logs": {
            "current": coverage_from_download_log(current_log),
            "historical": coverage_from_download_log(historical_log),
        },
        "manifests": {
            "current": manifest_coverage(current_manifest),
            "historical": manifest_coverage(historical_manifest),
        },
        "downloaded_history": {
            "fred": fred,
            "wasde": wasde,
            "cftc": cftc,
            "rice_yearbook": yearbook,
            "grain_wmt_esmis": manifest_coverage(esmis_downloaded),
            "world_bank": {
                "monthly_exists": (root / "rice/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx").exists(),
                "annual_exists": (root / "rice/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx").exists(),
            },
            "migrated_supplementary_raw": migrated_raw,
            "cleaned_market_outputs": {
                "rice_market_panel": (root / "rice/data/preprocessed/rice_proxy_panel_monthly.csv").exists(),
            },
        },
        "sufficiency": sufficiency,
        "review": {
            "verdict": "not_backtest_ready",
            "why": [
                "Long-history official rice proxy, ERS Yearbook, WASDE, Grain WMT, and CFTC archives are local.",
                "A Yahoo ZR continuous proxy and short recent FAO/NOAA/policy seed files are local, but they are not sufficient for robust tradable futures testing.",
                "CBOT Rough Rice contract-level settlements, volume, open interest, first notice/last trade, and roll metadata are still missing.",
                "Import/export policy event timestamps and point-in-time weather forecasts are not yet structured.",
                "Rice futures liquidity is thinner than corn and FCPO, so executable backtests need stricter volume/OI and slippage filters.",
            ],
            "safe_next_step": "Parse machine-readable price/origin/yearbook tables first, then obtain ZR contract-level market data before tradable futures backtests.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    result = audit(args.root.resolve())
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

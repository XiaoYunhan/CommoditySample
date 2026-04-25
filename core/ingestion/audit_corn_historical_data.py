"""Audit corn historical data coverage for long-horizon backtests."""

from __future__ import annotations

import argparse
import csv
import json
import zipfile
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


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


def normalize_date(value: str | None) -> str | None:
    if not value:
        return None
    stripped = value.strip()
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


def fred_csv_coverage(path: Path, series_id: str) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    dates = []
    observations = 0
    with path.open("r", encoding="utf-8", newline="") as handle:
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


def has_years(coverage: dict[str, Any], years: int) -> bool:
    min_date = parse_iso_date(coverage.get("min_date") or coverage.get("release_min"))
    max_date = parse_iso_date(coverage.get("max_date") or coverage.get("release_max"))
    if min_date is None or max_date is None:
        return False
    return (max_date - min_date).days >= years * 365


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
    source_dir = root / "corn/data/raw/usda_wasde/historical_as_released"
    files = sorted(path for path in source_dir.glob("*") if path.suffix in {".csv", ".zip"})
    summary: dict[str, Any] = {
        "source_dir": str(source_dir),
        "file_count": len(files),
        "csv_count": sum(1 for path in files if path.suffix == ".csv"),
        "zip_count": sum(1 for path in files if path.suffix == ".zip"),
        "total_rows": 0,
        "corn_rows": 0,
        "unique_release_dates": 0,
        "unique_corn_release_dates": 0,
    }
    release_dates: set[str] = set()
    corn_release_dates: set[str] = set()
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
            if commodity == "Corn":
                summary["corn_rows"] += 1
                if release_date:
                    corn_release_dates.add(normalize_date(release_date) or release_date)
                    add_date(summary, "corn_release_date", release_date)

    summary["unique_release_dates"] = len(release_dates)
    summary["unique_corn_release_dates"] = len(corn_release_dates)
    summary["top_commodities"] = dict(commodities.most_common(10))
    return summary


def audit_cftc(root: Path) -> dict[str, Any]:
    source_dir = root / "corn/data/raw/cftc/disaggregated_futures_only"
    files = sorted(source_dir.glob("*_fut_disagg_txt.zip"))
    summary: dict[str, Any] = {
        "source_dir": str(source_dir),
        "zip_count": len(files),
        "total_rows": 0,
        "corn_rows": 0,
        "unique_corn_report_dates": 0,
    }
    corn_dates: set[str] = set()

    for path in files:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.lower().endswith(".txt"):
                    continue
                with archive.open(name) as raw_handle:
                    text = (line.decode("utf-8-sig") for line in raw_handle)
                    for row in csv.DictReader(text):
                        summary["total_rows"] += 1
                        market = row.get("Market_and_Exchange_Names", "")
                        if market.strip() == "CORN - CHICAGO BOARD OF TRADE":
                            summary["corn_rows"] += 1
                            report_date = row.get("Report_Date_as_YYYY-MM-DD") or row.get(
                                "Report_Date_as_MM_DD_YYYY"
                            )
                            if report_date:
                                corn_dates.add(normalize_date(report_date) or report_date)
                                add_date(summary, "corn_report_date", report_date)

    summary["unique_corn_report_dates"] = len(corn_dates)
    return summary


def build_review(wasde: dict[str, Any], cftc: dict[str, Any], fred: dict[str, Any]) -> dict[str, Any]:
    return {
        "balance_sheet_history_10y": wasde.get("corn_release_date_min") <= "2016-04-24"
        and wasde.get("corn_release_date_max") >= "2026-04-01",
        "positioning_history_10y": cftc.get("corn_report_date_min") <= "2016-04-24"
        and cftc.get("corn_report_date_max") >= "2026-04-01",
        "fred_global_corn_price_history_20y": has_years(fred, 20),
        "tradable_price_history": False,
        "contract_level_volume_oi_history": False,
        "cash_basis_history": False,
        "historical_crop_progress_structured": False,
        "point_in_time_weather_forecasts": False,
        "market_consensus_history": False,
        "overall_backtest_ready": False,
        "reason": (
            "Public WASDE and CFTC history now cover a long backtest window, but executable "
            "corn strategy testing still requires contract-level ZC prices, volume/OI, costs, "
            "basis or spread construction, and point-in-time event/forecast datasets."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root")
    parser.add_argument("--output", type=Path, help="Optional JSON output path")
    args = parser.parse_args()

    root = args.root.resolve()
    current_log = read_jsonl(root / "corn/reports/report_manifest.downloaded.jsonl")
    historical_log = read_jsonl(root / "corn/reports/historical_manifest.downloaded.jsonl")

    wasde = audit_wasde(root)
    cftc = audit_cftc(root)
    fred = fred_csv_coverage(root / "corn/data/raw/fred/PMAIZMTUSDM.csv", "PMAIZMTUSDM")
    result = {
        "download_logs": {
            "current_rows": len(current_log),
            "current_failures": sum(row.get("status") == "failed" for row in current_log),
            "historical_rows": len(historical_log),
            "historical_failures": sum(row.get("status") == "failed" for row in historical_log),
        },
        "wasde_as_released": wasde,
        "cftc_disaggregated_futures_only": cftc,
        "fred_global_corn_price": fred,
        "sufficiency_review": build_review(wasde, cftc, fred),
    }

    payload = json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

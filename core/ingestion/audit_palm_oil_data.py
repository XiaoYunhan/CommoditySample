"""Audit palm oil data coverage for long-horizon fundamental backtests."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any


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
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def parse_iso_date(value: str | None) -> date | None:
    if not value:
        return None
    candidate = value.split("T", 1)[0]
    try:
        return date.fromisoformat(candidate)
    except ValueError:
        return None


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
    sources: dict[str, int] = {}
    for row in rows:
        source = row.get("source") or "unknown"
        sources[source] = sources.get(source, 0) + 1
    return {
        "rows": len(rows),
        "sources": dict(sorted(sources.items())),
        "release_min": min(dates).isoformat() if dates else None,
        "release_max": max(dates).isoformat() if dates else None,
    }


def fred_csv_coverage(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    dates = []
    values = 0
    with path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        value_field = next((field for field in fieldnames if field != "observation_date" and field != "DATE"), None)
        date_field = "observation_date" if "observation_date" in fieldnames else "DATE"
        for row in reader:
            value = row.get(value_field or "")
            if value in (None, "", "."):
                continue
            item_date = parse_iso_date(row.get(date_field))
            if item_date:
                dates.append(item_date)
                values += 1
    return {
        "exists": True,
        "observations": values,
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
    }


def has_years(coverage: dict[str, Any], years: int) -> bool:
    min_date = parse_iso_date(coverage.get("min_date") or coverage.get("release_min"))
    max_date = parse_iso_date(coverage.get("max_date") or coverage.get("release_max"))
    if min_date is None or max_date is None:
        return False
    return (max_date - min_date).days >= years * 365


def audit(root: Path) -> dict[str, Any]:
    current_manifest = read_json(root / "palm_oil/reports/report_manifest.json")
    historical_manifest = read_json(root / "palm_oil/reports/historical_manifest.json")
    current_log = read_jsonl(root / "palm_oil/reports/report_manifest.downloaded.jsonl")
    historical_log = read_jsonl(root / "palm_oil/reports/historical_manifest.downloaded.jsonl")

    fred_series = {
        series: fred_csv_coverage(root / f"palm_oil/data/raw/fred/{series}.csv")
        for series in ["PPOILUSDM", "PSOILUSDM", "PSOYBUSDM", "DEXMAUS", "DCOILBRENTEU", "DCOILWTICO"]
    }
    esmis_manifest_rows = [
        row for row in historical_manifest if row.get("source") == "USDA FAS ESMIS"
    ]
    downloaded_historical_ids = {row.get("id") for row in historical_log if row.get("status") != "failed"}
    esmis_downloaded = [
        row for row in esmis_manifest_rows if row.get("id") in downloaded_historical_ids
    ]

    current_log_coverage = coverage_from_download_log(current_log)
    historical_log_coverage = coverage_from_download_log(historical_log)
    historical_manifest_coverage = manifest_coverage(historical_manifest)
    esmis_manifest_coverage = manifest_coverage(esmis_manifest_rows)
    esmis_downloaded_coverage = manifest_coverage(esmis_downloaded)

    sufficiency = {
        "official_current_mpob_snapshot": (root / "palm_oil/data/raw/mpob/monthly_release/latest_infoticker.html").exists(),
        "official_current_usda_oilseeds_report": (root / "palm_oil/reports/usda_fas/oilseeds_wmt/2026-04_oilseeds.pdf").exists(),
        "historical_price_history_20y": has_years(fred_series["PPOILUSDM"], 20),
        "substitute_price_history_20y": has_years(fred_series["PSOILUSDM"], 20),
        "fx_history_20y": has_years(fred_series["DEXMAUS"], 20),
        "market_proxy_panel_built": (root / "palm_oil/data/preprocessed/palm_oil_proxy_panel_monthly.csv").exists(),
        "usda_oilseeds_point_in_time_archive_20y_available_in_manifest": has_years(esmis_manifest_coverage, 19),
        "usda_oilseeds_point_in_time_archive_downloaded": has_years(esmis_downloaded_coverage, 19),
        "mpob_structured_monthly_history_10y": False,
        "fcpo_contract_level_market_data_10y": False,
        "fcpo_volume_open_interest_10y": False,
        "bmd_consensus_history": False,
        "point_in_time_weather_forecasts": False,
    }
    sufficiency["overall_backtest_ready"] = all(
        sufficiency[key]
        for key in [
            "historical_price_history_20y",
            "substitute_price_history_20y",
            "fx_history_20y",
            "mpob_structured_monthly_history_10y",
            "fcpo_contract_level_market_data_10y",
            "fcpo_volume_open_interest_10y",
        ]
    )
    sufficiency["spot_proxy_research_ready"] = all(
        sufficiency[key]
        for key in [
            "historical_price_history_20y",
            "substitute_price_history_20y",
            "fx_history_20y",
            "market_proxy_panel_built",
            "usda_oilseeds_point_in_time_archive_downloaded",
        ]
    )

    if sufficiency["spot_proxy_research_ready"]:
        review_why = [
            "Long-history price, FX, USDA PSD/ERS, and USDA ESMIS Oilseeds archive files are downloaded.",
            "FCPO contract-level settlements, volume, open interest, first notice/last trade, and roll rules are still missing.",
            "MPOB current snapshot is available, but structured monthly MPOB history is not yet locally available.",
            "Weather and consensus data must be separated by availability timestamp before strategy backtests.",
        ]
        safe_next_step = (
            "Parse FRED/World Bank/PSD/ERS/ESMIS into cleaned tables, then obtain "
            "FCPO contract-level market data before any tradable futures backtest."
        )
    else:
        review_why = [
            "Long-history manifest exists, but historical files were not fully downloaded in this audit run.",
            "FCPO contract-level settlements, volume, open interest, first notice/last trade, and roll rules are still missing.",
            "MPOB current snapshot is available, but structured monthly MPOB history is not yet locally available.",
            "Weather and consensus data must be separated by availability timestamp before strategy backtests.",
        ]
        safe_next_step = (
            "Download historical_manifest.json when network permission is available, then parse "
            "price/FX and USDA ESMIS/PSD before any FCPO strategy backtest."
        )

    return {
        "audited_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "download_logs": {
            "current": current_log_coverage,
            "historical": historical_log_coverage,
        },
        "manifests": {
            "current": manifest_coverage(current_manifest),
            "historical": historical_manifest_coverage,
            "usda_esmis_oilseeds_history": esmis_manifest_coverage,
        },
        "downloaded_history": {
            "usda_esmis_oilseeds_history": esmis_downloaded_coverage,
            "fred": fred_series,
            "world_bank": {
                "monthly_exists": (root / "palm_oil/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx").exists(),
                "annual_exists": (root / "palm_oil/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx").exists(),
            },
            "cleaned_market_outputs": {
                "fred_prices_fx_energy": (root / "palm_oil/data/cleaned/market/fred_prices_fx_energy.csv").exists(),
                "world_bank_monthly_prices": (root / "palm_oil/data/cleaned/market/world_bank_monthly_prices.csv").exists(),
                "world_bank_annual_prices": (root / "palm_oil/data/cleaned/market/world_bank_annual_prices.csv").exists(),
                "monthly_proxy_panel": (root / "palm_oil/data/preprocessed/palm_oil_proxy_panel_monthly.csv").exists(),
            },
        },
        "sufficiency": sufficiency,
        "review": {
            "verdict": "not_backtest_ready",
            "why": review_why,
            "safe_next_step": safe_next_step,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    result = audit(args.root.resolve())
    if args.output:
        output_path = args.output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

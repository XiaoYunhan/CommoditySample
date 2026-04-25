"""Build the corn historical public-data manifest.

This manifest is for long-horizon backtest inputs that are either
point-in-time by design or useful as a stable historical control series.
The generated JSON is consumed by ``report_downloader.py``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


USDA_DOCS_BASE = "https://www.usda.gov/sites/default/files/documents"
CFTC_HISTORY_BASE = "https://www.cftc.gov/files/dea/history"


WASDE_ZIP_RANGES = (
    ("2010_04_to_2015_12", "2010-04-to-2015-12", "2010-04", "2015-12"),
    ("2016_01_to_2020_12", "2016-01-to-2020-12", "2016-01", "2020-12"),
)

WASDE_MONTHS = {
    2021: range(1, 13),
    2022: range(1, 13),
    2023: range(1, 13),
    2024: range(1, 13),
    # There was no October 2025 WASDE release in the current USDA archive.
    2025: (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12),
    2026: (1, 2, 3, 4),
}

CFTC_YEARS = range(2010, 2027)


def wasde_zip_items() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for slug, url_range, start_month, end_month in WASDE_ZIP_RANGES:
        filename = f"oce-wasde-report-data-{url_range}.zip"
        rows.append(
            {
                "id": f"historical_wasde_{slug}_zip",
                "url": f"{USDA_DOCS_BASE}/{filename}",
                "path": f"corn/data/raw/usda_wasde/historical_as_released/{filename}",
                "source": "USDA Historical WASDE Report Data",
                "release_ts": "2021-05-13T15:00:00-04:00",
                "category": "historical_balance_sheet",
                "strategy_use": "C1 long-horizon WASDE as-released balance-sheet backtest",
                "notes": (
                    f"Archive covers {start_month} through {end_month}; parser must use "
                    "row/report-level WASDE release dates before this data is used in backtests."
                ),
            }
        )
    return rows


def wasde_csv_items() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for year, months in WASDE_MONTHS.items():
        for month in months:
            yyyymm = f"{year}-{month:02d}"
            filename = f"oce-wasde-report-data-{yyyymm}.csv"
            rows.append(
                {
                    "id": f"historical_wasde_{year}_{month:02d}_csv",
                    "url": f"{USDA_DOCS_BASE}/{filename}",
                    "path": f"corn/data/raw/usda_wasde/historical_as_released/{filename}",
                    "source": "USDA Historical WASDE Report Data",
                    "release_ts": f"{yyyymm}-01T00:00:00-05:00",
                    "category": "historical_balance_sheet",
                    "strategy_use": "C1 long-horizon WASDE as-released balance-sheet backtest",
                    "notes": (
                        "Archive file timestamp is month-level only in this manifest; parser must "
                        "derive exact WASDE 12:00 ET release timestamps from report metadata/calendar."
                    ),
                }
            )
    return rows


def cftc_items() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for year in CFTC_YEARS:
        filename = f"fut_disagg_txt_{year}.zip"
        rows.append(
            {
                "id": f"cftc_disagg_futures_{year}_zip",
                "url": f"{CFTC_HISTORY_BASE}/{filename}",
                "path": f"corn/data/raw/cftc/disaggregated_futures_only/{year}_fut_disagg_txt.zip",
                "source": "CFTC Commitments of Traders",
                "release_ts": f"{year}-01-01T00:00:00-05:00",
                "category": "positioning",
                "strategy_use": "C1/C2/C3 managed-money crowding filter and regime overlay",
                "notes": (
                    "Annual archive; parser must use weekly COT report timestamps and isolate "
                    "CBOT corn before joining to price or fundamental features."
                ),
            }
        )
    return rows


def build_manifest() -> list[dict[str, Any]]:
    return wasde_zip_items() + wasde_csv_items() + cftc_items()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("corn/reports/historical_manifest.json"),
        help="Path to write the generated manifest",
    )
    args = parser.parse_args()

    rows = build_manifest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

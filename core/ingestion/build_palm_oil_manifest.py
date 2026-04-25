"""Build palm oil report/data download manifests.

The palm oil data stack needs two different archives:

- current/reference reports that explain the latest fundamental setup
- long-history files that can support 10-20 year backtest research

This script resolves official links where the publisher rotates file URLs, then
writes JSON manifests consumable by ``report_downloader.py``.
"""

from __future__ import annotations

import argparse
import html.parser
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin


USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"

WORLD_BANK_COMMODITY_MARKETS = "https://www.worldbank.org/en/research/commodity-markets"
WORLD_BANK_PINK_SHEET_DOC = (
    "https://thedocs.worldbank.org/en/doc/"
    "74e8be41ceb20fa0da750cda2f6b9e4e-0050012026"
)
ERS_OIL_CROPS_YEARBOOK = "https://www.ers.usda.gov/data-products/oil-crops-yearbook"
ERS_OIL_CROPS_OUTLOOK = "https://ers.usda.gov/publications/pub-details?pubid=114037"
FAS_OILSEEDS_CURRENT = "https://apps.fas.usda.gov/psdonline/circulars/oilseeds.pdf"
FAS_PSD_ALLDATA = "https://apps.fas.usda.gov/psdonline/downloads/psd_alldata_csv.zip"
USDA_INDONESIA_OILSEEDS = "https://usda-indonesia.org/oilseeds-and-products-annual-3/"
USDA_MALAYSIA_OILSEEDS = "https://www.fas.usda.gov/data/malaysia-oilseeds-and-products-annual-8"
USDA_MALAYSIA_OILSEEDS_2025_PDF = (
    "https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName"
    "?fileName=Oilseeds+and+Products+Annual_Kuala+Lumpur_Malaysia_MY2025-0004.pdf"
)
MPOB_INFOTICKER = "https://bepi.mpob.gov.my/ticker/infoticker.php"
MPOB_HOME = "https://bepi.mpob.gov.my/"
MPOB_ARCHIVE_RELEASE = "https://bepi.mpob.gov.my/index.php/import/729-archive-release-list"
MPOB_ARCHIVE_PRODUCTION = "https://bepi.mpob.gov.my/index.php/import/728-archive-prod-list"
ESMIS_OILSEEDS = "https://esmis.nal.usda.gov/publication/oilseeds-world-markets-and-trade"


class LinkExtractor(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        attr_map = dict(attrs)
        href = attr_map.get("href")
        if href:
            self._href = href
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            label = " ".join("".join(self._text).split())
            self.links.append((label, self._href))
            self._href = None
            self._text = []


def fetch_text(url: str, timeout_seconds: float) -> str:
    command = [
        "curl",
        "--fail",
        "--location",
        "--silent",
        "--show-error",
        "--http1.1",
        "--compressed",
        "--max-time",
        str(timeout_seconds),
        "-A",
        USER_AGENT,
        "-H",
        "Connection: close",
        url,
    ]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(message or f"curl exited {result.returncode}")
    return result.stdout.decode("utf-8", errors="replace")


def extract_links(url: str, timeout_seconds: float) -> list[tuple[str, str]]:
    parser = LinkExtractor()
    parser.feed(fetch_text(url, timeout_seconds))
    return [(label, urljoin(url, href)) for label, href in parser.links]


def choose_link(
    links: list[tuple[str, str]],
    *,
    label_contains: str | None = None,
    href_contains: str | None = None,
    href_suffix: str | None = None,
) -> str | None:
    label_needle = label_contains.lower() if label_contains else None
    href_needle = href_contains.lower() if href_contains else None
    suffix = href_suffix.lower() if href_suffix else None
    for label, href in links:
        label_ok = label_needle is None or label_needle in label.lower()
        href_ok = href_needle is None or href_needle in href.lower()
        suffix_ok = suffix is None or href.lower().split("?")[0].endswith(suffix)
        if label_ok and href_ok and suffix_ok:
            return href
    return None


def row(
    *,
    id_: str,
    url: str,
    path: str,
    source: str,
    release_ts: str,
    category: str,
    strategy_use: str,
    notes: str,
) -> dict[str, str]:
    return {
        "id": id_,
        "url": url,
        "path": path,
        "source": source,
        "release_ts": release_ts,
        "category": category,
        "strategy_use": strategy_use,
        "notes": notes,
    }


def fred_row(series_id: str, description: str) -> dict[str, str]:
    return row(
        id_=f"fred_{series_id.lower()}",
        url=f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
        path=f"palm_oil/data/raw/fred/{series_id}.csv",
        source="FRED",
        release_ts="2026-04-15T09:58:00-05:00",
        category="market_data",
        strategy_use="long_history_price_fx_macro",
        notes=description,
    )


def build_current_manifest(timeout_seconds: float) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        row(
            id_="mpob_latest_industry_performance_ticker",
            url=MPOB_INFOTICKER,
            path="palm_oil/data/raw/mpob/monthly_release/latest_infoticker.html",
            source="MPOB BEPI",
            release_ts="2026-04-10T12:30:00+08:00",
            category="official_malaysia_monthly_event",
            strategy_use="mpob_inventory_surprise",
            notes="Official MPOB latest Malaysian palm oil industry performance ticker. Treat as current snapshot, not history.",
        ),
        row(
            id_="mpob_home_release_calendar_snapshot",
            url=MPOB_HOME,
            path="palm_oil/reports/mpob/home_release_calendar_snapshot.html",
            source="MPOB BEPI",
            release_ts="2026-04-10T12:30:00+08:00",
            category="release_calendar",
            strategy_use="event_timestamp_anchor",
            notes="Public BEPI page describes monthly release time around the 10th at 12:30 Malaysia time.",
        ),
        row(
            id_="usda_fas_oilseeds_wmt_current",
            url=FAS_OILSEEDS_CURRENT,
            path="palm_oil/reports/usda_fas/oilseeds_wmt/2026-04_oilseeds.pdf",
            source="USDA FAS",
            release_ts="2026-04-09T12:15:00-04:00",
            category="official_global_balance_sheet",
            strategy_use="palm_soyoil_spread_and_global_balance",
            notes="Current USDA Oilseeds: World Markets and Trade circular; includes palm oil supply/distribution tables.",
        ),
    ]

    for source_url, source_name, out_dir, label in [
        (
            ERS_OIL_CROPS_OUTLOOK,
            "USDA ERS",
            "palm_oil/reports/usda_ers/oil_crops_outlook",
            "Oil Crops Outlook: April 2026",
        ),
        (
            USDA_INDONESIA_OILSEEDS,
            "USDA FAS GAIN Indonesia",
            "palm_oil/reports/usda_fas/gain",
            "Indonesia Oilseeds and Products Annual 2026",
        ),
        (
            USDA_MALAYSIA_OILSEEDS,
            "USDA FAS GAIN Malaysia",
            "palm_oil/reports/usda_fas/gain",
            "Malaysia Oilseeds and Products Annual",
        ),
    ]:
        try:
            links = extract_links(source_url, timeout_seconds)
        except Exception as exc:  # noqa: BLE001
            rows.append(
                row(
                    id_=f"link_resolution_failed_{source_name.lower().replace(' ', '_')}",
                    url=source_url,
                    path=f"{out_dir}/LINK_RESOLUTION_FAILED.html",
                    source=source_name,
                    release_ts=datetime.now(timezone.utc).isoformat(),
                    category="link_resolution",
                    strategy_use="manual_followup",
                    notes=f"Could not resolve rotating file links: {exc}",
                )
            )
            continue

        pdf_url = choose_link(links, label_contains="Download PDF", href_suffix=".pdf")
        if source_name.startswith("USDA FAS GAIN"):
            pdf_url = choose_link(links, label_contains="Download", href_contains="DownloadReport")
        if not pdf_url and source_name == "USDA FAS GAIN Malaysia":
            pdf_url = USDA_MALAYSIA_OILSEEDS_2025_PDF
        if pdf_url:
            file_stem = label.lower().replace(" ", "_").replace(":", "").replace("/", "_")
            rows.append(
                row(
                    id_=f"{source_name.lower().replace(' ', '_')}_{file_stem}",
                    url=pdf_url,
                    path=f"{out_dir}/2026_{file_stem}.pdf" if "Indonesia" in label else f"{out_dir}/2025_{file_stem}.pdf",
                    source=source_name,
                    release_ts="2026-04-15T00:00:00+00:00" if "Indonesia" in label else "2025-04-02T00:00:00-04:00",
                    category="official_analysis_report",
                    strategy_use="biodiesel_policy_and_vegetable_oil_context",
                    notes=label,
                )
            )

        xlsx_url = choose_link(links, label_contains="Download XLSX", href_suffix=".xlsx")
        if xlsx_url:
            rows.append(
                row(
                    id_="usda_ers_oil_crops_outlook_tables_2026_04",
                    url=xlsx_url,
                    path=f"{out_dir}/2026-04_oil_crops_outlook_tables.xlsx",
                    source=source_name,
                    release_ts="2026-04-13T00:00:00-04:00",
                    category="official_analysis_tables",
                    strategy_use="soy_oil_substitute_context",
                    notes="Structured tables linked from the April 2026 ERS Oil Crops Outlook page.",
                )
            )

    rows.extend(
        [
            row(
                id_="mpob_archive_release_list",
                url=MPOB_ARCHIVE_RELEASE,
                path="palm_oil/reports/mpob/archive_release_list.html",
                source="MPOB BEPI",
                release_ts="2026-04-10T12:30:00+08:00",
                category="source_discovery",
                strategy_use="mpob_history_discovery",
                notes="MPOB public archive landing page for monthly release pages.",
            ),
            row(
                id_="mpob_archive_production_list",
                url=MPOB_ARCHIVE_PRODUCTION,
                path="palm_oil/reports/mpob/archive_production_list.html",
                source="MPOB BEPI",
                release_ts="2026-04-10T12:30:00+08:00",
                category="source_discovery",
                strategy_use="mpob_history_discovery",
                notes="MPOB public archive landing page for production pages.",
            ),
        ]
    )
    return rows


def build_esmis_oilseeds_history(start_year: int, timeout_seconds: float) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    date_pattern = re.compile(r"([A-Z][a-z]{2})\s+(\d{1,2})\s+(\d{4})")
    month_lookup = {
        "Jan": "01",
        "Feb": "02",
        "Mar": "03",
        "Apr": "04",
        "May": "05",
        "Jun": "06",
        "Jul": "07",
        "Aug": "08",
        "Sep": "09",
        "Oct": "10",
        "Nov": "11",
        "Dec": "12",
    }
    seen_urls: set[str] = set()
    stop = False
    page = 0
    while not stop and page < 40:
        url = ESMIS_OILSEEDS if page == 0 else f"{ESMIS_OILSEEDS}?page={page}"
        links = extract_links(url, timeout_seconds)
        dated_pdf_links = [
            (label, href)
            for label, href in links
            if href.lower().split("?")[0].endswith(".pdf") and date_pattern.search(label)
        ]
        if not dated_pdf_links:
            break
        for label, href in dated_pdf_links:
            match = date_pattern.search(label)
            if not match:
                continue
            month_name, day, year_text = match.groups()
            year = int(year_text)
            if year < start_year:
                stop = True
                continue
            if href in seen_urls:
                continue
            seen_urls.add(href)
            month = month_lookup[month_name]
            release_date = f"{year:04d}-{month}-{int(day):02d}"
            rows.append(
                row(
                    id_=f"usda_fas_oilseeds_wmt_{release_date}",
                    url=href,
                    path=f"palm_oil/reports/usda_fas/oilseeds_wmt/historical/{release_date}_oilseeds_wmt.pdf",
                    source="USDA FAS ESMIS",
                    release_ts=f"{release_date}T12:15:00-04:00",
                    category="historical_official_global_balance_sheet",
                    strategy_use="point_in_time_oilseeds_palm_balance_archive",
                    notes="As-released Oilseeds: World Markets and Trade PDF from USDA ESMIS archive.",
                )
            )
        page += 1
    rows.sort(key=lambda item: item["release_ts"])
    return rows


def build_historical_manifest(start_year: int, timeout_seconds: float) -> list[dict[str, Any]]:
    rows = [
        fred_row("PPOILUSDM", "IMF/FRED monthly global palm oil benchmark price; long history for spot proxy research."),
        fred_row("PSOILUSDM", "IMF/FRED monthly soybean oil benchmark price for palm-soyoil spreads."),
        fred_row("PSOYBUSDM", "IMF/FRED monthly soybean price for vegetable-oil complex context."),
        fred_row("DEXMAUS", "Federal Reserve/FRED daily Malaysian ringgit per U.S. dollar for FCPO FX conversion."),
        fred_row("DCOILBRENTEU", "FRED daily Brent crude oil price for biodiesel/energy channel."),
        fred_row("DCOILWTICO", "FRED daily WTI crude oil price for energy channel robustness checks."),
        row(
            id_="world_bank_pink_sheet_monthly_history",
            url=f"{WORLD_BANK_PINK_SHEET_DOC}/related/CMO-Historical-Data-Monthly.xlsx",
            path="palm_oil/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx",
            source="World Bank Commodity Markets",
            release_ts="2026-04-02T00:00:00+00:00",
            category="market_data",
            strategy_use="monthly_price_macro_cross_checks",
            notes="World Bank monthly commodity prices. Includes palm oil, soybean oil, energy, and fertilizer context.",
        ),
        row(
            id_="world_bank_pink_sheet_annual_history",
            url=f"{WORLD_BANK_PINK_SHEET_DOC}/related/CMO-Historical-Data-Annual.xlsx",
            path="palm_oil/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx",
            source="World Bank Commodity Markets",
            release_ts="2026-04-02T00:00:00+00:00",
            category="market_data",
            strategy_use="annual_context_and_sanity_checks",
            notes="World Bank annual commodity prices; useful for long history sanity checks, not high-frequency trading.",
        ),
        row(
            id_="usda_fas_psd_all_data_csv",
            url=FAS_PSD_ALLDATA,
            path="palm_oil/data/raw/usda_fas/psd/psd_alldata_csv.zip",
            source="USDA FAS PSD Online",
            release_ts="2026-04-09T12:00:00-04:00",
            category="official_global_balance_sheet",
            strategy_use="revised_history_supply_demand_panel",
            notes="Full PSD CSV archive. Revised history only; do not use for as-released event surprises.",
        ),
    ]

    try:
        links = extract_links(ERS_OIL_CROPS_YEARBOOK, timeout_seconds)
        for label, suffix, file_name, category, notes in [
            (
                "Download (XLSX",
                ".xlsx",
                "OilCropsAllTables.xlsx",
                "official_historical_supply_demand",
                "USDA ERS Oil Crops Yearbook all tables in XLSX form.",
            ),
            (
                "Download (CSV",
                ".zip",
                "OilCropsAllTables.csv.zip",
                "official_historical_supply_demand",
                "USDA ERS Oil Crops Yearbook CSV archive. May be zipped by the publisher.",
            ),
            (
                "Download (ZIP",
                ".zip",
                "previous_oil_crops_yearbooks.zip",
                "official_historical_supply_demand_archive",
                "Previously released Oil Crops Yearbooks for revision/release-history review.",
            ),
        ]:
            link = choose_link(links, label_contains=label, href_suffix=suffix)
            if link:
                rows.append(
                    row(
                        id_=f"usda_ers_oil_crops_yearbook_{file_name.lower().replace('.', '_')}",
                        url=link,
                        path=f"palm_oil/data/raw/usda_ers/oil_crops_yearbook/{file_name}",
                        source="USDA ERS",
                        release_ts="2026-03-23T00:00:00-04:00",
                        category=category,
                        strategy_use="historical_oils_supply_demand_context",
                        notes=notes,
                    )
                )
    except Exception:
        # Keep the manifest useful even if ERS rotates or blocks the page.
        rows.append(
            row(
                id_="usda_ers_oil_crops_yearbook_page",
                url=ERS_OIL_CROPS_YEARBOOK,
                path="palm_oil/reports/usda_ers/oil_crops_yearbook_page.html",
                source="USDA ERS",
                release_ts="2026-03-23T00:00:00-04:00",
                category="source_discovery",
                strategy_use="manual_followup",
                notes="Fallback page download for resolving Oil Crops Yearbook links manually.",
            )
        )

    rows.extend(build_esmis_oilseeds_history(start_year, timeout_seconds))
    return rows


def write_manifest(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--start-year", type=int, default=2006)
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()

    root = args.root.resolve()
    current_manifest = build_current_manifest(args.timeout)
    historical_manifest = build_historical_manifest(args.start_year, args.timeout)

    write_manifest(root / "palm_oil/reports/report_manifest.json", current_manifest)
    write_manifest(root / "palm_oil/reports/historical_manifest.json", historical_manifest)

    print(f"Wrote {len(current_manifest)} rows to palm_oil/reports/report_manifest.json")
    print(f"Wrote {len(historical_manifest)} rows to palm_oil/reports/historical_manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

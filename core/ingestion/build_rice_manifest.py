"""Build rice current and long-history download manifests."""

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

ERS_RICE_OUTLOOK = "https://www.ers.usda.gov/publications/pub-details?pubid=114057"
ERS_RICE_YEARBOOK = "https://www.ers.usda.gov/data-products/rice-yearbook"
FAS_GRAIN_CURRENT = "https://apps.fas.usda.gov/psdonline/circulars/grain.pdf"
FAS_PRODUCTION_CURRENT = "https://apps.fas.usda.gov/psdonline/circulars/production.pdf"
FAS_PSD_ALLDATA = "https://apps.fas.usda.gov/psdonline/downloads/psd_alldata_csv.zip"
FAO_RICE_PRICE_UPDATE = "https://www.fao.org/markets-and-trade/commodities/rice/fao-rice-price-update/en"
FAO_RICE_PRICE_METADATA = "https://www.fao.org/markets-and-trade/commodities/rice/fao-rice-price-update/metadata/en"
WORLD_BANK_DOC = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026"
ESMIS_GRAIN_WMT = "https://esmis.nal.usda.gov/concern/publications/zs25x844t"


class LinkExtractor(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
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


def choose_links(
    links: list[tuple[str, str]],
    *,
    label_contains: str | None = None,
    href_contains: str | None = None,
    href_suffix: str | None = None,
) -> list[tuple[str, str]]:
    label_needle = label_contains.lower() if label_contains else None
    href_needle = href_contains.lower() if href_contains else None
    suffix = href_suffix.lower() if href_suffix else None
    selected = []
    for label, href in links:
        label_ok = label_needle is None or label_needle in label.lower()
        href_ok = href_needle is None or href_needle in href.lower()
        suffix_ok = suffix is None or href.lower().split("?", 1)[0].endswith(suffix)
        if label_ok and href_ok and suffix_ok:
            selected.append((label, href))
    return selected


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
        path=f"rice/data/raw/fred/{series_id}.csv",
        source="FRED",
        release_ts="2026-04-15T09:58:00-05:00",
        category="market_data",
        strategy_use="long_history_price_fx_macro",
        notes=description,
    )


def wasde_historical_rows(start_year: int) -> list[dict[str, str]]:
    rows = [
        row(
            id_="usda_wasde_historical_2010_04_to_2015_12",
            url="https://www.usda.gov/sites/default/files/documents/oce-wasde-report-data-2010-04-to-2015-12.zip",
            path="rice/data/raw/usda_wasde/historical_as_released/oce-wasde-report-data-2010-04-to-2015-12.zip",
            source="USDA WASDE Historical Data",
            release_ts="2021-05-13T15:00:00-04:00",
            category="historical_as_released_balance_sheet",
            strategy_use="wasde_rice_revision_event_study",
            notes="As-released WASDE CSV archive. Covers April 2010 through December 2015.",
        ),
        row(
            id_="usda_wasde_historical_2016_01_to_2020_12",
            url="https://www.usda.gov/sites/default/files/documents/oce-wasde-report-data-2016-01-to-2020-12.zip",
            path="rice/data/raw/usda_wasde/historical_as_released/oce-wasde-report-data-2016-01-to-2020-12.zip",
            source="USDA WASDE Historical Data",
            release_ts="2021-05-13T15:00:00-04:00",
            category="historical_as_released_balance_sheet",
            strategy_use="wasde_rice_revision_event_study",
            notes="As-released WASDE CSV archive. Covers January 2016 through December 2020.",
        ),
    ]
    for year in range(max(2021, start_year), 2027):
        for month in range(1, 13):
            if year == 2026 and month > 4:
                continue
            if year == 2025 and month == 10:
                continue
            release_ts = f"{year:04d}-{month:02d}-15T15:00:00-04:00"
            rows.append(
                row(
                    id_=f"usda_wasde_historical_{year:04d}_{month:02d}",
                    url=(
                        "https://www.usda.gov/sites/default/files/documents/"
                        f"oce-wasde-report-data-{year:04d}-{month:02d}.csv"
                    ),
                    path=(
                        "rice/data/raw/usda_wasde/historical_as_released/"
                        f"oce-wasde-report-data-{year:04d}-{month:02d}.csv"
                    ),
                    source="USDA WASDE Historical Data",
                    release_ts=release_ts,
                    category="historical_as_released_balance_sheet",
                    strategy_use="wasde_rice_revision_event_study",
                    notes="Monthly as-released WASDE CSV. Release timestamp is conservative placeholder: day after WASDE afternoon availability.",
                )
            )
    return rows


def cftc_rows(start_year: int) -> list[dict[str, str]]:
    rows = []
    for year in range(max(2010, start_year), 2027):
        release_ts = f"{year}-12-31T15:30:00-05:00" if year < 2026 else "2026-04-24T15:30:00-04:00"
        rows.append(
            row(
                id_=f"cftc_disagg_futures_only_{year}",
                url=f"https://www.cftc.gov/files/dea/history/fut_disagg_txt_{year}.zip",
                path=f"rice/data/raw/cftc/disaggregated_futures_only/{year}_fut_disagg_txt.zip",
                source="CFTC",
                release_ts=release_ts,
                category="positioning",
                strategy_use="rough_rice_positioning_filter",
                notes="Annual disaggregated futures-only COT text zip; filter for rough rice / CBOT after parsing.",
            )
        )
    return rows


def build_current_manifest(timeout_seconds: float) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        row(
            id_="usda_wasde_2026_04_pdf",
            url="https://www.usda.gov/oce/commodity/wasde/wasde0426.pdf",
            path="rice/reports/usda_wasde/2026-04-09_wasde0426.pdf",
            source="USDA WASDE",
            release_ts="2026-04-09T12:00:00-04:00",
            category="official_monthly_balance_sheet",
            strategy_use="wasde_rice_revision_event_study",
            notes="April 2026 official WASDE PDF.",
        ),
        row(
            id_="usda_wasde_2026_04_text",
            url="https://www.usda.gov/oce/commodity/wasde/wasde0426.txt",
            path="rice/reports/usda_wasde/2026-04-09_wasde0426.txt",
            source="USDA WASDE",
            release_ts="2026-04-09T12:00:00-04:00",
            category="official_monthly_balance_sheet",
            strategy_use="wasde_rice_revision_event_study",
            notes="April 2026 official WASDE text file.",
        ),
        row(
            id_="usda_fas_grain_wmt_current",
            url=FAS_GRAIN_CURRENT,
            path="rice/reports/usda_fas/grain_wmt/2026-04_grain_world_markets_trade.pdf",
            source="USDA FAS",
            release_ts="2026-04-09T12:15:00-04:00",
            category="official_global_trade_balance",
            strategy_use="rice_trade_origin_competition",
            notes="Current Grain: World Markets and Trade circular; rice section includes global trade and exporter/importer context.",
        ),
        row(
            id_="usda_fas_world_agricultural_production_current",
            url=FAS_PRODUCTION_CURRENT,
            path="rice/reports/usda_fas/world_agricultural_production/2026-04_world_agricultural_production.pdf",
            source="USDA FAS",
            release_ts="2026-04-09T12:15:00-04:00",
            category="official_global_production",
            strategy_use="rice_production_weather_context",
            notes="Current World Agricultural Production circular.",
        ),
        row(
            id_="fao_rice_price_update_page",
            url=FAO_RICE_PRICE_UPDATE,
            path="rice/reports/fao/rice_price_update/2026-04_rice_price_update_page.html",
            source="FAO",
            release_ts="2026-04-03T00:00:00+00:00",
            category="official_price_report",
            strategy_use="origin_export_price_and_fao_all_rice_index",
            notes="FAO Rice Price Update page; monthly release calendar and embedded price update source.",
        ),
        row(
            id_="fao_rice_price_update_metadata",
            url=FAO_RICE_PRICE_METADATA,
            path="rice/reports/fao/rice_price_update/rice_price_update_metadata.html",
            source="FAO",
            release_ts="2025-08-06T00:00:00+00:00",
            category="methodology",
            strategy_use="origin_export_price_and_fao_all_rice_index",
            notes="Metadata for FARPI and export quotation methodology.",
        ),
    ]

    try:
        links = extract_links(ERS_RICE_OUTLOOK, timeout_seconds)
        pdf_links = choose_links(links, label_contains="Download PDF")
        xlsx_links = choose_links(links, label_contains="Download XLSX")
        if pdf_links:
            rows.append(
                row(
                    id_="usda_ers_rice_outlook_2026_04_pdf",
                    url=pdf_links[0][1],
                    path="rice/reports/usda_ers/rice_outlook/2026-04_rice_outlook.pdf",
                    source="USDA ERS",
                    release_ts="2026-04-13T00:00:00-04:00",
                    category="official_analysis_report",
                    strategy_use="us_and_global_rice_balance_context",
                    notes="April 2026 Rice Outlook PDF.",
                )
            )
        if xlsx_links:
            rows.append(
                row(
                    id_="usda_ers_rice_outlook_2026_04_tables",
                    url=xlsx_links[0][1],
                    path="rice/reports/usda_ers/rice_outlook/2026-04_rice_outlook_tables.xlsx",
                    source="USDA ERS",
                    release_ts="2026-04-13T00:00:00-04:00",
                    category="official_analysis_tables",
                    strategy_use="us_and_global_rice_balance_context",
                    notes="April 2026 Rice Outlook monthly tables.",
                )
            )
    except Exception as exc:  # noqa: BLE001
        rows.append(
            row(
                id_="usda_ers_rice_outlook_page_fallback",
                url=ERS_RICE_OUTLOOK,
                path="rice/reports/usda_ers/rice_outlook/2026-04_rice_outlook_page.html",
                source="USDA ERS",
                release_ts="2026-04-13T00:00:00-04:00",
                category="source_discovery",
                strategy_use="manual_followup",
                notes=f"Could not resolve Rice Outlook file links: {exc}",
            )
        )
    return rows


def rice_yearbook_rows(timeout_seconds: float) -> list[dict[str, Any]]:
    links = extract_links(ERS_RICE_YEARBOOK, timeout_seconds)
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for label, href in links:
        clean = href.split("?", 1)[0].lower()
        if not (clean.endswith(".xlsx") or clean.endswith(".csv") or clean.endswith(".zip")):
            continue
        if href in seen:
            continue
        seen.add(href)
        filename = clean.rsplit("/", 1)[-1] or f"rice_yearbook_{len(selected)+1}.dat"
        if "source" in filename or "readme" in filename:
            category = "metadata"
            strategy_use = "yearbook_source_audit"
        elif filename.endswith(".zip"):
            category = "historical_yearbook_archive"
            strategy_use = "yearbook_revision_history"
        else:
            category = "official_historical_supply_demand_prices"
            strategy_use = "rice_supply_trade_and_origin_export_prices"
        selected.append(
            row(
                id_=f"usda_ers_rice_yearbook_{filename.replace('.', '_').replace('-', '_')}",
                url=href,
                path=f"rice/data/raw/usda_ers/rice_yearbook/{filename}",
                source="USDA ERS Rice Yearbook",
                release_ts="2026-03-26T00:00:00-04:00",
                category=category,
                strategy_use=strategy_use,
                notes=f"Rice Yearbook download link label: {label}",
            )
        )
    return selected


def esmis_grain_wmt_rows(start_year: int, timeout_seconds: float) -> list[dict[str, Any]]:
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
    rows: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    page = 0
    stop = False
    while not stop and page < 40:
        page_url = ESMIS_GRAIN_WMT if page == 0 else f"{ESMIS_GRAIN_WMT}?page={page}"
        links = extract_links(page_url, timeout_seconds)
        pdf_links = [
            (label, href)
            for label, href in links
            if href.lower().split("?", 1)[0].endswith(".pdf") and date_pattern.search(label)
        ]
        if not pdf_links:
            break
        for label, href in pdf_links:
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
            release_date = f"{year:04d}-{month_lookup[month_name]}-{int(day):02d}"
            rows.append(
                row(
                    id_=f"usda_fas_grain_wmt_{release_date}",
                    url=href,
                    path=f"rice/reports/usda_fas/grain_wmt/historical/{release_date}_grain_wmt.pdf",
                    source="USDA FAS ESMIS",
                    release_ts=f"{release_date}T12:15:00-04:00",
                    category="historical_official_global_trade_balance",
                    strategy_use="point_in_time_rice_trade_balance_archive",
                    notes="As-released Grain: World Markets and Trade PDF from USDA ESMIS archive.",
                )
            )
        page += 1
    rows.sort(key=lambda item: item["release_ts"])
    return rows


def build_historical_manifest(start_year: int, timeout_seconds: float) -> list[dict[str, Any]]:
    rows = [
        fred_row("PRICENPQUSDM", "IMF/FRED monthly Thai rice benchmark price; long-history global rice proxy."),
        fred_row("DEXTHUS", "FRED daily Thai baht per U.S. dollar for export-origin FX context."),
        fred_row("DEXINUS", "FRED daily Indian rupees per U.S. dollar for export-policy/origin context."),
        fred_row("DEXCHUS", "FRED daily Chinese yuan per U.S. dollar for importer/origin context."),
        fred_row("DCOILBRENTEU", "FRED daily Brent crude oil price for freight/energy channel robustness checks."),
        row(
            id_="world_bank_pink_sheet_monthly_history",
            url=f"{WORLD_BANK_DOC}/related/CMO-Historical-Data-Monthly.xlsx",
            path="rice/data/raw/world_bank/CMO-Historical-Data-Monthly.xlsx",
            source="World Bank Commodity Markets",
            release_ts="2026-04-02T00:00:00+00:00",
            category="market_data",
            strategy_use="monthly_rice_price_and_macro_cross_checks",
            notes="World Bank monthly commodity prices. Includes rice benchmarks and macro commodity context.",
        ),
        row(
            id_="world_bank_pink_sheet_annual_history",
            url=f"{WORLD_BANK_DOC}/related/CMO-Historical-Data-Annual.xlsx",
            path="rice/data/raw/world_bank/CMO-Historical-Data-Annual.xlsx",
            source="World Bank Commodity Markets",
            release_ts="2026-04-02T00:00:00+00:00",
            category="market_data",
            strategy_use="annual_context_and_sanity_checks",
            notes="World Bank annual commodity prices. Useful for sanity checks.",
        ),
        row(
            id_="usda_fas_psd_all_data_csv",
            url=FAS_PSD_ALLDATA,
            path="rice/data/raw/usda_fas/psd/psd_alldata_csv.zip",
            source="USDA FAS PSD Online",
            release_ts="2026-04-09T12:00:00-04:00",
            category="official_global_balance_sheet",
            strategy_use="revised_history_supply_demand_panel",
            notes="Full PSD CSV archive. Revised history only; do not use for as-released event surprises.",
        ),
    ]
    rows.extend(wasde_historical_rows(start_year))
    rows.extend(cftc_rows(start_year))
    rows.extend(rice_yearbook_rows(timeout_seconds))
    rows.extend(esmis_grain_wmt_rows(start_year, timeout_seconds))
    return rows


def write_manifest(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--start-year", type=int, default=2006)
    parser.add_argument("--timeout", type=float, default=20.0)
    args = parser.parse_args()

    root = args.root.resolve()
    current = build_current_manifest(args.timeout)
    historical = build_historical_manifest(args.start_year, args.timeout)

    write_manifest(root / "rice/reports/report_manifest.json", current)
    write_manifest(root / "rice/reports/historical_manifest.json", historical)

    print(f"Wrote {len(current)} rows to rice/reports/report_manifest.json")
    print(f"Wrote {len(historical)} rows to rice/reports/historical_manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

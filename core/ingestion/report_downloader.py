"""Download report/data files from a JSON manifest with provenance metadata.

The manifest format is a list of objects:

[
  {
    "id": "unique_id",
    "url": "https://...",
    "path": "corn/reports/example.pdf",
    "source": "USDA WASDE",
    "release_ts": "2026-04-09T12:00:00-04:00",
    "category": "balance_sheet",
    "notes": "optional"
  }
]

Outputs:
- requested files at their declared paths
- a JSONL metadata log beside the manifest by default
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
)
ACCEPT_HEADER = "text/csv,*/*"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Manifest must be a JSON list")
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"Manifest item {index} is not an object")
        for field in ("id", "url", "path", "source", "release_ts"):
            if field not in item:
                raise ValueError(f"Manifest item {index} missing required field {field!r}")
    return data


def download_with_urllib(item: dict[str, Any], target: Path, timeout_seconds: float) -> None:
    request = Request(
        item["url"],
        headers={
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept": ACCEPT_HEADER,
            "Connection": "close",
        },
    )
    with urlopen(request, timeout=timeout_seconds) as response:
        payload = response.read()
    target.write_bytes(payload)


def download_with_curl(item: dict[str, Any], target: Path, timeout_seconds: float) -> None:
    temp_path = target.with_name(f"{target.name}.tmp")
    if temp_path.exists():
        temp_path.unlink()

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
        DEFAULT_USER_AGENT,
        "-H",
        f"Accept: {ACCEPT_HEADER}",
        "-H",
        "Connection: close",
        "-o",
        str(temp_path),
        item["url"],
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        if temp_path.exists():
            temp_path.unlink()
        message = result.stderr.strip() or result.stdout.strip() or f"curl exited {result.returncode}"
        raise RuntimeError(message)
    temp_path.replace(target)


def download_one(
    item: dict[str, Any],
    root: Path,
    overwrite: bool,
    timeout_seconds: float,
    backend: str = "auto",
) -> dict[str, Any]:
    target = root / item["path"]
    target.parent.mkdir(parents=True, exist_ok=True)

    status = "downloaded"
    error = None
    used_backend = None

    if target.exists() and not overwrite:
        status = "skipped_existing"
    else:
        if backend == "curl":
            try:
                download_with_curl(item, target, timeout_seconds)
                used_backend = "curl"
            except (OSError, RuntimeError) as curl_exc:
                status = "failed"
                error = f"curl: {curl_exc}"
        elif backend == "urllib":
            try:
                download_with_urllib(item, target, timeout_seconds)
                used_backend = "urllib"
            except (HTTPError, URLError, TimeoutError, OSError) as urllib_exc:
                status = "failed"
                error = f"urllib: {urllib_exc}"
        else:
            try:
                download_with_urllib(item, target, timeout_seconds)
                used_backend = "urllib"
            except (HTTPError, URLError, TimeoutError, OSError) as urllib_exc:
                try:
                    download_with_curl(item, target, timeout_seconds)
                    used_backend = "curl"
                except (OSError, RuntimeError) as curl_exc:
                    status = "failed"
                    error = f"urllib: {urllib_exc}; curl: {curl_exc}"

    stat_size = target.stat().st_size if target.exists() else None
    checksum = sha256_file(target) if target.exists() else None

    return {
        "id": item["id"],
        "status": status,
        "error": error,
        "path": str(target.relative_to(root)),
        "url": item["url"],
        "source": item["source"],
        "release_ts": item["release_ts"],
        "category": item.get("category"),
        "strategy_use": item.get("strategy_use"),
        "notes": item.get("notes"),
        "download_backend": used_backend,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "size_bytes": stat_size,
        "sha256": checksum,
    }


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON manifest to download")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root")
    parser.add_argument("--metadata-log", type=Path, help="JSONL metadata log path")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing files")
    parser.add_argument("--timeout", type=float, default=30.0, help="Per-file network timeout in seconds")
    parser.add_argument(
        "--backend",
        choices=("auto", "urllib", "curl"),
        default="auto",
        help="Download backend. Use curl for official sites that hang urllib.",
    )
    parser.add_argument("--progress", action="store_true", help="Print one line after each file")
    parser.add_argument(
        "--replace-metadata-log",
        action="store_true",
        help="Replace the metadata log instead of appending to it",
    )
    args = parser.parse_args(argv)

    manifest_path = args.manifest
    root = args.root.resolve()
    metadata_log = args.metadata_log or manifest_path.with_suffix(".downloaded.jsonl")
    if args.replace_metadata_log and metadata_log.exists():
        metadata_log.unlink()

    items = load_manifest(manifest_path)
    rows = []
    for index, item in enumerate(items, start=1):
        row = download_one(
            item,
            root=root,
            overwrite=args.overwrite,
            timeout_seconds=args.timeout,
            backend=args.backend,
        )
        rows.append(row)
        if args.progress:
            marker = "ERROR" if row["status"] == "failed" else "OK"
            print(f"{marker} {index}/{len(items)} {row['status']} {row['path']}", flush=True)

    write_jsonl(metadata_log, rows)

    failed = [row for row in rows if row["status"] == "failed"]
    for row in rows:
        marker = "ERROR" if row["status"] == "failed" else "OK"
        print(f"{marker} {row['status']} {row['path']}")
        if row["error"]:
            print(f"  {row['error']}", file=sys.stderr)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

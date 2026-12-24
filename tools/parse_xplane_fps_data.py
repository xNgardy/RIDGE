#!/usr/bin/env python3
"""Summarize X-Plane Data.txt frame-rate output."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path


FPS_HEADER_PATTERNS = (
    re.compile(r"f-?act", re.IGNORECASE),
    re.compile(r"frame.*rate", re.IGNORECASE),
    re.compile(r"\bfps\b", re.IGNORECASE),
)

FRAME_TIME_HEADER_PATTERNS = (
    re.compile(r"frame.*time", re.IGNORECASE),
)


def split_data_line(line: str) -> list[str]:
    return [part.strip() for part in line.strip().split("|") if part.strip()]


def parse_rows(path: Path) -> tuple[list[str], list[list[float]]]:
    lines = [line for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]
    if not lines:
        raise SystemExit(f"No rows found in {path}")

    headers = split_data_line(lines[0])
    rows: list[list[float]] = []
    for line in lines[1:]:
        parts = split_data_line(line)
        if len(parts) != len(headers):
            continue
        try:
            rows.append([float(part) for part in parts])
        except ValueError:
            continue

    if not rows:
        raise SystemExit(f"No numeric rows found in {path}")
    return headers, rows


def find_fps_column(headers: list[str]) -> int:
    for idx, header in enumerate(headers):
        normalized = header.replace("_", " ").strip()
        if any(pattern.search(normalized) for pattern in FPS_HEADER_PATTERNS):
            return idx
    raise SystemExit(
        "Could not find an FPS column. In X-Plane, enable Settings > Data Output > Frame rate > Disk File."
    )


def find_frame_time_column(headers: list[str]) -> int:
    for idx, header in enumerate(headers):
        normalized = header.replace("_", " ").strip()
        if any(pattern.search(normalized) for pattern in FRAME_TIME_HEADER_PATTERNS):
            return idx
    raise SystemExit(
        "Could not find a frame-time column (e.g., frame,_time) required for --skip-initial-seconds."
    )


def percentile(values: list[float], pct: float) -> float:
    """Return the sorted value at zero-based index floor(pct * n)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(len(ordered) * pct)))
    return ordered[index]


def count_skipped_by_seconds(rows: list[list[float]], time_col: int, skip_seconds: float) -> int:
    elapsed = 0.0
    skipped = 0
    for row in rows:
        dt = row[time_col]
        if not math.isfinite(dt) or dt < 0:
            continue
        if elapsed + dt > skip_seconds:
            break
        elapsed += dt
        skipped += 1
    return skipped


def summarize(
    path: Path,
    skip_initial_records: int = 0,
    skip_initial_seconds: float | None = None,
) -> dict[str, float | int | str]:
    headers, rows = parse_rows(path)
    fps_col = find_fps_column(headers)

    if skip_initial_seconds is not None:
        if skip_initial_seconds < 0:
            raise SystemExit("--skip-initial-seconds must be non-negative.")
        time_col = find_frame_time_column(headers)
        skipped = count_skipped_by_seconds(rows, time_col, skip_initial_seconds)
    else:
        if skip_initial_records < 0:
            raise SystemExit("--skip-initial-records must be non-negative.")
        skipped = min(skip_initial_records, len(rows))

    retained_rows = rows[skipped:]
    fps_values = [row[fps_col] for row in retained_rows if math.isfinite(row[fps_col]) and row[fps_col] > 0]
    if not fps_values:
        raise SystemExit("FPS column was found, but no positive finite values remained after warm-up exclusion.")

    result: dict[str, float | int | str] = {
        "source": path.as_posix(),
        "fps_column": headers[fps_col],
    }
    if skip_initial_seconds is not None:
        result["skip_initial_seconds"] = skip_initial_seconds
    result["skipped_samples"] = skipped
    result["sample_count"] = len(fps_values)
    result["average_fps"] = sum(fps_values) / len(fps_values)
    result["first_percentile_fps"] = percentile(fps_values, 0.01)
    result["minimum_fps"] = min(fps_values)
    result["maximum_fps"] = max(fps_values)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize X-Plane Data.txt frame-rate output (mean and zero-based floor(0.01n) first-percentile FPS)."
    )
    parser.add_argument("data_txt", type=Path, help="Path to X-Plane Data Output text file.")
    parser.add_argument("--out", type=Path, help="Optional CSV output path.")
    skip_group = parser.add_mutually_exclusive_group()
    skip_group.add_argument(
        "--skip-initial-records",
        type=int,
        default=0,
        help="Number of initial numeric records to exclude as warm-up (e.g., 511 for the Windows benchmark).",
    )
    skip_group.add_argument(
        "--skip-initial-seconds",
        type=float,
        default=None,
        help="Exclude initial records whose accumulated frame,_time does not exceed this duration in seconds.",
    )
    args = parser.parse_args()

    summary = summarize(
        args.data_txt,
        skip_initial_records=args.skip_initial_records,
        skip_initial_seconds=args.skip_initial_seconds,
    )
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["metric", "value"])
            for key, value in summary.items():
                writer.writerow([key, value])


if __name__ == "__main__":
    main()

"""Check what a ten-minute cutoff flags in two different sets of timestamps."""

import csv
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

DATA = Path(__file__).resolve().parents[1] / "data"
RAW = DATA / "raw"
CUTOFF_MINUTES = 10
COLUMNS = ["request_datetime", "pickup_datetime", "dropoff_datetime"]


def count_trips(request, pickup, dropoff, minutes):
    """Count trips with ordered timestamps and a request-to-pickup gap over the cutoff.

    Args:
        request: NumPy datetime array of TLC request times.
        pickup: Corresponding pickup times.
        dropoff: Corresponding drop-off times.
        minutes: Strict cutoff in minutes.

    Returns:
        A pair of counts for eligible trips and flagged eligible trips.
    """
    # Comparisons with a missing datetime (NaT) are false.
    valid = (request <= pickup) & (pickup < dropoff)
    late = pickup - request > np.timedelta64(minutes, "m")
    return np.count_nonzero(valid), np.count_nonzero(valid & late)


def check_tlc(path, minutes):
    """Read three columns in batches to keep memory use independent of file size.

    Args:
        path: Path to the monthly HVFHV Parquet file.
        minutes: Request-to-pickup cutoff in minutes.

    Returns:
        Counts of input rows, eligible trips and flagged trips.
    """
    trips = pq.ParquetFile(path)
    eligible = flagged = 0
    for batch in trips.iter_batches(columns=COLUMNS, batch_size=100_000):
        times = [batch[name].to_numpy(zero_copy_only=False) for name in COLUMNS]
        valid_count, late_count = count_trips(*times, minutes)
        eligible += valid_count
        flagged += late_count
    return trips.metadata.num_rows, eligible, flagged


def check_bremen(path, minutes):
    """Count rides whose service window opens after the cutoff.

    Args:
        path: Track 1, Scenario 1 requests JSON file.
        minutes: Cutoff measured from the event time.

    Returns:
        Counts of input events, ride requests and requests ineligible at the cutoff.
    """
    events = json.loads(path.read_text(encoding="utf-8"))
    requests = flagged = 0
    for item in events:
        event = item["event"]
        if (event["category"], event["name"]) != ("request", "ride"):
            continue
        requests += 1
        created = item["time"]
        earliest = event.get("earliest-service-time", created)
        flagged += earliest - created > minutes * 60
    return len(events), requests, flagged


def main():
    """Write one row per source, keeping the two denominators separate."""
    checks = {
        "NYC request to pickup": check_tlc(
            RAW / "fhvhv_tripdata_2024-01.parquet", CUTOFF_MINUTES
        ),
        "Bremen creation to eligibility": check_bremen(
            RAW / "requests.json", CUTOFF_MINUTES
        ),
    }
    output = DATA / "processed" / "cutoff_counts.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["interval", "cutoff_min", "rows", "included", "excluded", "over", "over_pct"]
        )
        for label, (rows, included, over) in checks.items():
            if not included:
                raise ValueError(f"No usable observations for {label}")
            percent = f"{100 * over / included:.2f}"
            writer.writerow(
                [label, CUTOFF_MINUTES, rows, included, rows - included, over, percent]
            )
            print(f"{label}: {over:,} of {included:,} ({percent}%)")


if __name__ == "__main__":
    main()

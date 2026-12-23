"""Count gaps strictly above each whole-minute cutoff from 0 to 60."""

import csv

import numpy as np
import pyarrow.parquet as pq

from check_delays import COLUMNS, DATA, RAW, check_bremen


def count_above(gaps, cutoffs):
    """Count values above each cutoff, excluding ties.

    Args:
        gaps: One-dimensional array of nonnegative time intervals.
        cutoffs: Array of thresholds in compatible units.

    Returns:
        Number of intervals strictly above each threshold.
    """
    return gaps.size - np.searchsorted(np.sort(gaps), cutoffs, side="right")


def main():
    """Scan NYC once and apply the same cutoff grid to Bremen eligibility gaps."""
    minutes = np.arange(61)
    counts = np.zeros_like(minutes)
    total = 0
    trips = pq.ParquetFile(RAW / "fhvhv_tripdata_2024-01.parquet")
    for batch in trips.iter_batches(columns=COLUMNS, batch_size=100_000):
        request, pickup, dropoff = [
            batch[name].to_numpy(zero_copy_only=False) for name in COLUMNS
        ]
        valid = (request <= pickup) & (pickup < dropoff)
        gaps = (pickup - request)[valid]
        counts += count_above(gaps, minutes.astype("timedelta64[m]"))
        total += gaps.size

    output = DATA / "processed" / "thresholds.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["cutoff_min", "nyc_pickup_over", "nyc_total", "nyc_pct",
                         "bremen_eligibility_over", "bremen_total", "bremen_pct"])
        for minute, late in enumerate(counts):
            _, rides, pending = check_bremen(RAW / "requests.json", minute)
            writer.writerow([minute, late, total, f"{100 * late / total:.4f}",
                             pending, rides, f"{100 * pending / rides:.4f}"])


if __name__ == "__main__":
    main()

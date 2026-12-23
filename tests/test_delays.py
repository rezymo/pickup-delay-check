"""Boundary cases for the two timestamp checks."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from src.check_delays import check_bremen, count_trips


class DelayTests(unittest.TestCase):
    """Check strict cutoffs and exclusions."""

    def test_trip_order_and_boundary(self):
        """Only the second trip is both eligible and over ten minutes."""
        start = np.full(6, np.datetime64("2024-01-01T12:00:00"))
        pickup = start + np.array([600, 601, -1, 720, 800, 740])
        dropoff = pickup + np.array([20, 20, 20, 0, -1, 20])
        start[-1] = np.datetime64("NaT")
        self.assertEqual(count_trips(start, pickup, dropoff, 10), (2, 1))

    def test_service_window(self):
        """A missing earliest time allows immediate service."""
        rides = []
        for gap in (None, 600, 601):
            event = {"category": "request", "name": "ride"}
            if gap is not None:
                event["earliest-service-time"] = 100 + gap
            rides.append({"time": 100, "event": event})
        with TemporaryDirectory() as folder:
            path = Path(folder) / "requests.json"
            path.write_text(json.dumps(rides), encoding="utf-8")
            self.assertEqual(check_bremen(path, 10), (3, 3, 1))

"""Numerical checks for the empty-move experiment."""

import unittest
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from compare import probabilities
from offers import nearest
from sweep import count_above


class ResponseTests(unittest.TestCase):
    """Check the setup independently of the source data."""

    def test_equal_uptake(self):
        """The distance boundary may split tied offers."""
        probs, limit, _ = probabilities(
            np.array([1, 2, 2, 4]), np.array([1, 3, 6, 9]), 0.5
        )
        self.assertEqual(limit, 2)
        np.testing.assert_allclose(probs[0], [1, 0.5, 0.5, 0])
        np.testing.assert_allclose(probs.mean(axis=1), 0.5)
        self.assertTrue((np.diff(probs[1]) <= 0).all())

    def test_expected_arrivals(self):
        """With one short and one long move, the constant rule wastes half its accepts."""
        probs, _, _ = probabilities(np.array([1, 5]), np.array([2, 8]), 0.5)
        np.testing.assert_allclose((probs * [1, 0]).mean(axis=1), [0.5, 0.4, 0.25])

    def test_nearest(self):
        """Ignore a stationary candidate and an unavailable route."""
        df = pd.DataFrame(
            {
                "slot": [1] * 4,
                "origin": [0, 1, 2, 3],
                "target": [0] * 4,
                "km": [0, 1, 2, np.nan],
                "minutes": [0, 5, 3, 2],
            }
        )
        self.assertEqual(nearest(df).origin.tolist(), [1])

    def test_threshold_ties(self):
        """The sweep must count strict exceedances."""
        np.testing.assert_equal(
            count_above(np.array([1, 1, 2]), np.array([0, 1, 2])), [3, 1, 0]
        )

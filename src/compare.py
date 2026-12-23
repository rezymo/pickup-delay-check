"""Compare response rules on the same proposed moves at matched uptake."""

import numpy as np
import pandas as pd

from offers import OUTPUT

CITIES = ("NYC", "Bremen")
RULES = ("Distance cutoff", "Time-dependent", "Constant")
RUNS = 1000


def probabilities(km, minutes, rate):
    """Match the expected fraction of accepted offers across three rules.

    Args:
        km: Positive proposed distances in kilometres.
        minutes: Corresponding positive empty travel times.
        rate: Desired acceptance fraction strictly between zero and one.

    Returns:
        Probability matrix in RULES order, distance limit and time scale.
    """
    if not 0 < rate < 1 or min(km) <= 0 or min(minutes) <= 0:
        raise ValueError("Expected positive routes and an interior acceptance rate")
    limit = np.quantile(km, rate, method="inverted_cdf")
    # Randomise only at the boundary so tied distances do not upset the match.
    tie = (rate * len(km) - sum(km < limit)) / sum(km == limit)
    hard = np.where(km == limit, np.clip(tie, 0, 1), (km < limit).astype(float))
    low, high = 0.0, max(minutes) / (1 - rate)
    for _ in range(60):
        scale = (low + high) / 2
        soft = np.maximum(0, 1 - minutes / scale)
        if soft.mean() < rate:
            low = scale
        else:
            high = scale
    return np.array([hard, soft, np.full(len(km), rate)]), limit, scale


def main():
    """Export distance sweeps, exact expectations and paired Monte Carlo checks."""
    sweep, results = [], []
    for city in CITIES:
        offers = pd.read_csv(OUTPUT / f"{city.lower()}_offers.csv")
        km, times = offers.km.to_numpy(), offers.minutes.to_numpy()
        for radius in np.arange(0, np.ceil(km.max()) + 0.25, 0.25):
            sweep.append(
                [
                    city,
                    radius,
                    len(km),
                    (km <= radius).sum(),
                    100 * (km <= radius).mean(),
                ]
            )
        draws = np.random.default_rng(42).random((RUNS, len(km)))
        for rate in (0.2, 0.4, 0.6, 0.8):
            probs, limit, scale = probabilities(km, times, rate)
            assert np.allclose(probs.mean(axis=1), rate)
            accepted = draws[:, None, :] < probs
            for horizon in (5, 10, 15, 20, 30):
                timely = times <= horizon
                simulated = (accepted & timely).mean(axis=2) * 100
                for i, rule in enumerate(RULES):
                    exact = 100 * (probs[i] * timely).mean()
                    low, high = np.percentile(simulated[:, i], [2.5, 97.5])
                    paired = simulated[:, i] - simulated[:, 0]
                    results.append(
                        [
                            city,
                            rate * 100,
                            horizon,
                            rule,
                            limit if i == 0 else None,
                            scale if i == 1 else None,
                            exact,
                            (probs[i] * km).mean(),
                            simulated[:, i].mean(),
                            low,
                            high,
                            paired.mean(),
                            paired.std(ddof=1) / np.sqrt(RUNS),
                        ]
                    )
    pd.DataFrame(
        sweep, columns=["city", "radius_km", "offers", "accepted", "accepted_pct"]
    ).to_csv(OUTPUT / "distance_sweep.csv", index=False)
    table = pd.DataFrame(
        results,
        columns=[
            "city",
            "acceptance_pct",
            "budget_min",
            "rule",
            "radius_km",
            "scale_min",
            "timely_pct",
            "empty_km_per_offer",
            "mc_mean_pct",
            "run_p025",
            "run_p975",
            "paired_vs_distance_pp",
            "mc_se_difference_pp",
        ],
    )
    table.to_csv(OUTPUT / "matched.csv", index=False, float_format="%.6f")
    print(
        table.query("acceptance_pct == 80 and budget_min == 15")
        .round(3)
        .to_string(index=False)
    )
    print(
        "Largest absolute MC error (pp):",
        abs(table.timely_pct - table.mc_mean_pct).max(),
    )


if __name__ == "__main__":
    main()

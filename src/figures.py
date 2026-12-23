"""Draw the README figures from the published tables."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from compare import CITIES, RULES
from offers import OUTPUT

FIGURES = OUTPUT.parents[1] / "reports" / "figures"
COLORS = ["#126361", "#bb4b15", "#535b90"]


def panels(title):
    """Set up one labelled panel per city.

    Args:
        title: Question addressed by the two panels.

    Returns:
        Figure and two axes.
    """
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    fig.subplots_adjust(top=0.77, bottom=0.2, wspace=0.3, left=0.085, right=0.97)
    fig.suptitle(title, fontsize=16, weight="bold", color="#19324c")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.22)
        ax.set_axisbelow(True)
    return fig, axes


def main():
    """Save three figures with explicit units and denominators."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    gaps = pd.read_csv(OUTPUT / "thresholds.csv")
    radii = pd.read_csv(OUTPUT / "distance_sweep.csv")
    matched = pd.read_csv(OUTPUT / "matched.csv")
    fig, axes = panels("What does a delay threshold flag?")
    for i, (ax, label, key) in enumerate(
        zip(
            axes,
            [
                "NYC  /  Request to recorded pickup",
                "Bremen  /  Creation to first eligible service",
            ],
            ["nyc_pct", "bremen_pct"],
        )
    ):
        ax.plot(gaps.cutoff_min, gaps[key], lw=2.6, color=COLORS[i])
        ax.set(
            title=label,
            xlabel="Cutoff (minutes)",
            ylabel="Share above cutoff (%)",
            ylim=(0, 105 if i == 0 else 20),
            xlim=(0, 60),
        )
        y = gaps.loc[10, key]
        ax.scatter(10, y, color=COLORS[i])
        ax.annotate(
            f"10 min: {y:.2f}%", (10, y), xytext=(12, 18), textcoords="offset points"
        )
    fig.savefig(FIGURES / "delays.png", dpi=160)
    fig, axes = panels("How many proposed moves fall inside each radius?")
    for i, (ax, city) in enumerate(zip(axes, CITIES)):
        rows = radii[radii.city == city]
        ax.step(
            rows.radius_km, rows.accepted_pct, where="post", lw=2.5, color=COLORS[i]
        )
        ax.set(
            title=f"{city}  /  {rows.offers.iloc[0]:,} hypothetical moves",
            xlabel="Maximum empty distance (km)",
            ylabel="Accepted offers (%)",
            ylim=(0, 105),
            xlim=(0, rows.radius_km.max()),
        )
        y = rows.loc[rows.radius_km == 5, "accepted_pct"].iloc[0]
        ax.scatter(5, y, color=COLORS[i])
        ax.annotate(
            f"5 km: {y:.1f}%", (5, y), xytext=(8, -17), textcoords="offset points"
        )
    fig.savefig(FIGURES / "radius.png", dpi=160)
    fig, axes = panels("At 80% expected acceptance, how many moves finish in time?")
    for ax, city in zip(axes, CITIES):
        for i, rule in enumerate(RULES):
            rows = matched[
                (matched.city == city)
                & (matched.acceptance_pct == 80)
                & (matched.rule == rule)
            ]
            ax.plot(
                rows.budget_min,
                rows.timely_pct,
                label=rule,
                marker="os^"[i],
                color=COLORS[i],
                lw=2.2,
                linestyle=["-", "--", ":"][i],
            )
        ax.set(
            title=city,
            xlabel="Time allowed for the move (minutes)",
            ylabel="On time / all offers (%)",
            ylim=(0, 86),
            xticks=[5, 10, 15, 20, 30],
        )
    axes[0].legend(frameon=False, loc="lower right")
    fig.savefig(FIGURES / "timely.png", dpi=160)
    plt.close("all")


if __name__ == "__main__":
    main()

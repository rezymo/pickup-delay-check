"""Construct independent empty-move examples using only past demand."""

import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from check_delays import DATA, RAW

OUTPUT = DATA / "processed"


def nearest(routes):
    """Select the shortest positive move per snapshot.

    Args:
        routes: Candidate rows with slot, origin, target, km and minutes.

    Returns:
        One row per usable slot, breaking distance ties by time and origin.
    """
    valid = routes.dropna().query("origin != target and km > 0 and minutes > 0")
    return valid.sort_values(["slot", "km", "minutes", "origin"]).drop_duplicates(
        "slot"
    )


def nyc_offers():
    """Use Jan 1–7 OD medians and Jan 8–31 quarter-hour snapshots.

    Returns:
        Candidate moves and a count of prior pickups in each target zone.
    """
    trips = pq.ParquetFile(RAW / "fhvhv_tripdata_2024-01.parquet")
    cols = [
        "pickup_datetime",
        "dropoff_datetime",
        "PULocationID",
        "DOLocationID",
        "trip_miles",
        "trip_time",
    ]
    training, demand, locations = [], [], []
    split = pd.Timestamp("2024-01-08")
    end = pd.Timestamp("2024-02-01")
    for batch in trips.iter_batches(columns=cols, batch_size=250_000):
        frame = batch.to_pandas()
        frame.columns = ["pickup", "dropoff", "origin", "target", "mi", "seconds"]
        frame = frame.query(
            "1 <= origin <= 263 and 1 <= target <= 263 and pickup < dropoff"
        )
        train = frame[(frame.pickup >= "2024-01-01") & (frame.dropoff < split)]
        training.append(
            train.query("mi > 0 and seconds > 0")[["origin", "target", "mi", "seconds"]]
        )
        # A slot is the decision time immediately after a 15-minute bin closes.
        for field, zone in [("pickup", "origin"), ("dropoff", "target")]:
            part = frame.loc[
                frame[field].between(split, end, inclusive="left"), [field, zone]
            ].copy()
            part["slot"] = part[field].dt.floor("15min") + pd.Timedelta(minutes=15)
            if field == "pickup":
                demand.append(part.groupby(["slot", zone]).size())
            else:
                locations.append(
                    part.sort_values([field, zone]).groupby("slot").tail(8)
                )

    od = (
        pd.concat(training)
        .groupby(["origin", "target"])
        .agg(km=("mi", "median"), minutes=("seconds", "median"), n=("mi", "size"))
        .query("n >= 5")
        .reset_index()
    )
    od["km"] *= 1.609344
    od["minutes"] /= 60
    counts = (
        pd.concat(demand).groupby(level=[0, 1]).sum().rename("pickups").reset_index()
    )
    hot = counts.sort_values(
        ["slot", "pickups", "origin"], ascending=[True, False, True]
    )
    hot = hot.drop_duplicates("slot").rename(columns={"origin": "target"})
    recent = (
        pd.concat(locations).sort_values(["dropoff", "target"]).groupby("slot").tail(8)
    )
    starts = recent.rename(columns={"target": "origin"})[["slot", "origin"]]
    return starts.merge(hot, on="slot").merge(od, how="left", on=["origin", "target"])


def bremen_offers():
    """Route the eight starting taxis to the previous bin's busiest grid cell.

    Returns:
        Candidate moves with distance and time along the same shortest path.
    """
    nodes = pd.read_csv(RAW / "nodes.csv", usecols=[0, 1, 2])
    nodes.columns = ["id", "lat", "lon"]
    nodes = nodes.set_index("id")
    xy = nodes.to_numpy()
    cells = np.minimum(3, (4 * (xy - xy.min(0)) / np.ptp(xy, axis=0)).astype(int))
    nodes["cell"] = 4 * cells[:, 0] + cells[:, 1]
    requests = json.loads((RAW / "requests.json").read_text())
    events = pd.DataFrame(
        [(r["time"] // 900, r["event"]["start-intersection-id"]) for r in requests],
        columns=["bin", "node"],
    )
    events["cell"] = events.node.map(nodes.cell)
    fleet = json.loads((RAW / "initial-fleet.json").read_text())
    starts = [r["event"]["intersection-id"] for r in fleet]

    edges = pd.read_csv(RAW / "edges.csv", usecols=range(5))
    edges.columns = ["id", "u", "v", "metres", "speed"]
    edges = edges.sort_values(
        ["metres", "speed"], ascending=[True, False]
    ).drop_duplicates(["u", "v"])
    u, v = [nodes.index.get_indexer(edges[name]) for name in ("u", "v")]
    graph = csr_matrix(
        (edges.metres.to_numpy(), (u, v)), shape=(len(nodes), len(nodes))
    )
    times = dict(zip(zip(u, v), edges.metres * 0.06 / edges.speed))
    distances, parents = dijkstra(
        graph, indices=nodes.index.get_indexer(starts), return_predecessors=True
    )
    # Static access check only: reset the eight starts for every passenger.
    approach = distances[:, nodes.index.get_indexer(events.node)].min(axis=0) / 1000
    radii = np.arange(0, np.ceil(max(approach[np.isfinite(approach)])) + 0.25, 0.25)
    coverage = pd.DataFrame(
        {
            "radius_km": radii,
            "requests": len(approach),
            "reachable": np.isfinite(approach).sum(),
            "within_radius": [sum(approach <= radius) for radius in radii],
        }
    )
    coverage.to_csv(OUTPUT / "bremen_pickup_access.csv", index=False)
    rows = []
    for interval, group in events.groupby("bin"):
        hot = group.cell.mode().iloc[0]
        origins = group.loc[group.cell == hot, "node"]
        # Use an observed intersection nearest the cell's mean request location.
        points = nodes.loc[origins, ["lat", "lon"]]
        delta = (points - points.mean()) * [1, np.cos(np.radians(points.lat.mean()))]
        target = (delta**2).sum(axis=1).idxmin()
        dest = nodes.index.get_loc(target)
        for i, origin in enumerate(starts):
            km = distances[i, dest] / 1000
            current, minutes = dest, 0.0
            while np.isfinite(km) and current != nodes.index.get_loc(origin):
                previous = parents[i, current]
                minutes += times[previous, current]
                current = previous
            rows.append(
                (int(interval + 1) * 900, origin, target, km, minutes, len(origins))
            )
    return pd.DataFrame(
        rows, columns=["slot", "origin", "target", "km", "minutes", "requests"]
    )


def main():
    """Save the fixed list of recommendations used by every response rule."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, build in [("NYC", nyc_offers), ("Bremen", bremen_offers)]:
        routes = build()
        offers = nearest(routes)
        print(name, routes.slot.nunique(), len(offers), offers.minutes.describe())
        offers.to_csv(OUTPUT / f"{name.lower()}_offers.csv", index=False)


if __name__ == "__main__":
    main()

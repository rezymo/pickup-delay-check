# Data and assumptions

[Back to results](README.md) · [Notebook](Driver_simulation.ipynb)

## How a move is built

Every 15 minutes, look at demand in the previous window. Select the busiest area and take the shortest positive route to it among up to eight candidate starts. Each window starts fresh. A decline counts as no arrival. We do not track vehicles into the next window.

| | Bremen | New York City |
|---|---|---|
| Sample | 94 nonempty windows in Track 1, Scenario 1 | 2,304 windows from 8–31 January 2024 |
| Starts | Eight initial taxi positions | Last eight drop-off records in each window |
| Destination | Request intersection nearest the mean request location in the busiest cell of a 4 × 4 grid | Zone with most pickups |
| Travel | Shortest directed road distance, speed limits along the same path | Separate medians of paid trip distance and time for each zone pair, 1–7 January, at least five valid trips |

NYC driver availability is unknown. The last eight records need not be eight distinct drivers. Bremen counts requests when created, including advance bookings. This example does not forecast demand or run a full fleet simulation.

The separate delay check uses 19,475,678 NYC records with request ≤ pickup < drop-off. For Bremen, it uses the earliest allowed start minus creation time. Missing earliest starts mean immediate eligibility. Neither interval identifies refusals.

## How to read results.csv

The target acceptance share (uptake) ranges from 20% to 100%. The radius rule splits ties at the boundary to meet the target. The logit rule halves the odds of acceptance every extra 5 km and adjusts the midpoint. This slope is an assumption. The constant rule uses the target for every offer.

For each offer, multiply the acceptance probability by 1 if the route fits the deadline, otherwise by 0. Average and multiply by 100 to get the expected column. The simulated column averages 1,000 repetitions using shared random draws within each sample and seed 42. The largest discrepancy was 0.27 percentage points. This checks the arithmetic. Testing the behaviour requires real offers and replies.

## Optional raw rebuild

Run from the project root on Linux with curl, unzip and sha256sum. About 480 MB of raw inputs are required. Run the notebook again afterwards.

~~~bash
bash download.sh
python src/sweep.py
python src/offers.py
~~~

## Sources

- [NYC TLC dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf)
- [Bremen inputs](https://gitlab.informatik.uni-bremen.de/evoal/vehicle-routing-problem/gecco26-competition/-/tree/e8eb066534ffea44c530ff7c28daa84c39aa9a01/scenarios/track-1/scenario-1) and [request events](https://evoal.de/docs/competition26/events-request)
- [Ashkrof et al.](https://doi.org/10.1080/19427867.2023.2192581) on distance and willingness to relocate
- [Train, chapter 3](https://eml.berkeley.edu/books/choice2nd/Ch03_p34-75.pdf) on logit choice probabilities
- [Brar et al.](https://arxiv.org/abs/2412.16632) on uncertain driver adherence

## What the distance assumption means

For a move of length **d** km, the logit probability is **1 / (1 + 2^((d − m) / h))**. Here **m** sets the 50% point and **h** is the distance that halves the odds. For each target below 100%, the notebook solves for **m** separately in each sample. It can fall outside the observed distances. At 100% everyone accepts by construction. The radius rule assigns any remaining probability equally across offers tied at the cut-off.

The [slope check](reports/sensitivity.csv) changes **h** and solves for **m** again each time. This keeps average acceptance at 80%. All times are treated as fixed. The simulation varies only the replies. Repeating the draws cannot tell us how much the results might vary on another day or with different starting points.

A rejection of a passenger request by a routing algorithm would answer a different question from a driver's reply to an instruction to move an empty car. No algorithmic rejection was treated as a driver reply here.

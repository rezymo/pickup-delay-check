# Can pickup delays tell us when drivers refuse a move?

I started with a ten-minute rule. Then I found request 24 in the Bremen benchmark. It appears at second 7,451, but service cannot start until second 9,628. Even a taxi waiting at the origin would have to wait **36 minutes and 17 seconds**. Counting that time as evidence of refusal would be a mistake.

That led to a second question. If two models agree on **how often** drivers follow a repositioning recommendation, does it matter **which moves** they accept?

![Expected share of all proposed moves reaching the target by each time budget](reports/figures/timely.png)

**In Bremen, the time budget changes the answer.** At 80% expected acceptance, the distance rule and the time-dependent model differ by 7.1 percentage points at five minutes and just 0.2 points at fifteen. These are model expectations for 94 hypothetical moves. We have no observed responses against which to score the models.

| Within each set of offers | Distance cutoff | Time-dependent probability | Constant probability |
|---|---:|---:|---:|
| Bremen · arrive within 5 min | 74.5% | 67.4% | 59.6% |
| Bremen · arrive within 15 min | 80.0% | 79.8% | 77.4% |
| NYC · arrive within 15 min | 55.3% | 47.7% | 44.2% |

Each percentage divides expected timely arrivals by **all offers**, including refusals. A shorter move is mechanically easier to finish on time. A high score here cannot establish which model describes people better. The cities use different supply assumptions and travel estimates, so the rows are for comparisons **within** each setting.

## 1. Can a time cutoff label refusals?

![Two different time intervals above cutoffs from zero to sixty minutes](reports/figures/delays.png)

- **NYC** — Of 19,475,678 trips with ordered timestamps, 681,939 took over ten minutes from request to pickup. Marking them unserved would contradict the recorded pickups and drop-offs. Earlier offers to other drivers remain invisible.
- **Bremen** — 333 of 2,248 requests could not start service within ten minutes of creation. The input gives an earliest permitted start, not an observed pickup. The simulator's rejection command comes from the optimiser.

**Decision:** Drop this rule as a way to label driver refusals. Keep it as a description of long gaps. The [61 cutoffs](data/processed/thresholds.csv) use strict greater-than comparisons. The axes have different scales.

## 2. What can a distance threshold tell us?

The original nearest-driver idea concerns **getting to a passenger**. With all eight Bremen taxis reset to their initial positions, 439 of 2,248 origins are within 2 km of a taxi by directed road distance. At 5 km the count rises to 1,093. Nine origins are unreachable from those starts. This is [static access](data/processed/bremen_pickup_access.csv). A taxi may be busy when a request arrives. TLC gives no comparable starting fleet, and paid trip miles measure a different journey.

For **empty repositioning**, the destination is a recent demand hotspot. I constructed one hypothetical recommendation per usable quarter-hour and swept the maximum accepted distance in steps of 0.25 km.

![Share of proposed empty moves inside each distance threshold](reports/figures/radius.png)

A 5 km cutoff admits 75/94 Bremen moves and 1,008/2,304 NYC proxy moves. These [counts](data/processed/distance_sweep.csv) depend on how the recommendations were built. **Decision:** Keep the radius as a transparent scenario. It cannot estimate a real acceptance rate.

## 3. What if willingness declines gradually?

For an empty move taking t minutes, draw a Bernoulli response with probability **p = max(0, 1 − t/T)**. If the offer is declined, the vehicle stays. A constant probability gives a baseline with no preference for short moves.

[Ashkrof et al.](https://doi.org/10.1080/19427867.2023.2192581) report lower willingness to relocate with increasing distance. [Brar et al.](https://arxiv.org/abs/2412.16632) study uncertain adherence in vehicle rebalancing. The linear time rule here is a deliberately simple assumption. Neither paper supplies its parameter T.

For each setting, I match expected acceptance at 20%, 40%, 60% and 80%. A distance quantile sets the radius, with randomisation only for offers exactly on the boundary. Bisection sets T. At 80% the Bremen values are 5.008 km and 20.17 minutes. The same offers and uniform draws are used across rules.

**Check:** For a budget h, average p × 1[t ≤ h] over offers. Across 120 model/setting combinations the largest difference between this exact value and 1,000 simulated runs was 0.27 percentage points. [Results](data/processed/matched.csv) include empty kilometres per offer and the paired Monte Carlo standard error. The run percentiles describe randomness conditional on these offers, not uncertainty about real drivers.

**Decision:** The simulation reproduces its stated probabilities. Testing behavioural accuracy would require individual empty-move offers, estimated travel time at the decision, and observed responses, ideally evaluated on later days. Matching acceptance isolates selection here. In a zoning comparison I would hold the response function fixed and let acceptance vary.

## How the recommendations were built

Every snapshot starts afresh. The last 15 minutes identify the busiest area. Among up to eight candidate starts, choose the shortest available positive route to the target. There is no passenger assignment, history of driver choices, or feedback to the next snapshot. No official simulator score or improvement in customer service is claimed.

| | [Bremen offers](data/processed/bremen_offers.csv) | [NYC offers](data/processed/nyc_offers.csv) |
|---|---|---|
| Demand | Track 1, Scenario 1. Request creation times, including advance bookings. 94 nonempty bins. | Jan 8–31, 2024. Recorded pickups in 2,304 bins. |
| Target | Busiest cell in a 4 × 4 latitude/longitude grid over node bounds. Use the request origin nearest the mean location in that cell. | Busiest TLC pickup zone. |
| Possible starts | Same eight starting taxis each time. | Last eight drop-off records in the bin. Availability and unique drivers are unknown. |
| Travel | Shortest directed path by length. Sum time on that path at posted speeds. | Separate median miles and seconds for the directed zone pair from Jan 1–7. At least five positive trips required. Paid travel is a proxy for empty travel. |
| Clock | Slot ends in seconds from scenario start. | Slot ends in local time. |

The NYC delay analysis uses the January file and keeps request ≤ pickup < drop-off, excluding 188,252 rows. The separate route exercise uses positive-duration trips with both zone IDs in 1–263. Unknown locations and missing OD routes cannot supply an estimated move. A missing Bremen earliest-service-time means immediate eligibility.

## Run locally

Python 3.12, Bash, curl, unzip and sha256sum. The full run downloads about 480 MB if the inputs are missing. Git stores only the derived tables and figures.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash run.sh
~~~

To reproduce the response experiment from the included offers without downloading raw data:

~~~bash
python src/compare.py
python src/figures.py
~~~

[NYC records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [TLC field definitions](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf) · [Bremen input version](https://gitlab.informatik.uni-bremen.de/evoal/vehicle-routing-problem/gecco26-competition/-/tree/e8eb066534ffea44c530ff7c28daa84c39aa9a01/scenarios/track-1/scenario-1) · [Request events](https://evoal.de/docs/competition26/events-request)

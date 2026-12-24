# Which repositioning offers do drivers accept?

Suppose 80 out of every 100 drivers agree to move to a busy area. How many cars will get there within five minutes?

In a small test using the Bremen competition scenario, I got **about 74 arrivals** when drivers accepted the shortest moves first and **about 63** when they sometimes agreed to longer moves. Giving them 15 minutes reduced the difference to **about one arrival**.

[Read the executed notebook](Driver_simulation.ipynb) · [Data and assumptions](METHODS.md) · [All 150 results](reports/results.csv)

## Why I changed the question

My first idea was to use long passenger waits to identify driver refusals. Two checks made me reconsider.

* **New York City.** In January 2024, 681,939 of 19,475,678 trips with valid timestamps took more than ten minutes from request to pickup. The records show that each passenger was picked up. They leave open what happened before that pickup.
* **Bremen.** In [GECCO 2026](https://evoal.de/pages/competition26), Track 1, Scenario 1, 333 of 2,248 requests could only start more than ten minutes after booking. For request 24, the earliest possible start was 36 minutes and 17 seconds after booking. Even a taxi waiting outside would have triggered my rule.

A driver can decline a suggestion to move an empty car and still pick up a nearby passenger straight away. The timestamps miss that decision. I set the delay flags aside and asked how much the assumed decision rule matters.

## A small experiment with the same offers

Every 15 minutes I used the preceding window to find the busiest area and chose the closest usable start from up to eight candidates, excluding moves that start at the target. This gave **94 proposed moves in Bremen** and **2,304 in NYC**. Each move is a separate example. I used the same list for all three rules within each sample.

| Rule | How the driver decides |
|---|---|
| Radius | Accept the shortest moves first, up to a distance limit. |
| Logit | Give shorter moves a higher chance while allowing either reply. |
| Constant | Use the same chance for every move. |

![At a five kilometre boundary the radius rule jumps from yes to no while the logit curve falls gradually.](reports/rules.png)

The figure illustrates a 5 km limit. Applied directly, that limit accepts 75 of 94 Bremen moves and 1,008 of 2,304 NYC moves. To compare the rules fairly, I adjusted each one to give the **same average acceptance** within each sample. The comparison below uses 80%. This is a scenario I chose, not an observed rate.

## What happened to the accepted moves?

![Expected outcomes per 100 offers at 80 percent average acceptance. In Bremen the green sections become much closer when the deadline increases to 15 minutes.](reports/arrivals.png)

Green counts cars that arrive on time. Amber counts drivers who agree but arrive late. Grey counts declines. The three colours add up to 100 offers.

| Sample and deadline | Radius | Logit | Constant | Radius minus Logit |
|---|---:|---:|---:|---:|
| Bremen · 5 min | 74.47 | 62.59 | 59.57 | 11.88 |
| Bremen · 15 min | 80.00 | 78.62 | 77.45 | 1.38 |
| NYC · 15 min | 55.25 | 48.36 | 44.20 | 6.89 |

Values are expected on-time arrivals per 100 **offers**, including those declined in the denominator. Compare rules within each row. Bremen times use road speed limits. NYC times use earlier paid trips as estimates for empty journeys.

**Why the gap shrinks.** Only 70 of 94 Bremen routes fit five minutes. The radius rule accepts all 70 at this setting. Logit sometimes gives up a short move in exchange for a longer one. With 15 minutes, 91 of 94 routes fit, so that exchange rarely costs an on-time arrival. The radius rule benefits from the link between distance and journey time. Its higher count does not establish that it predicts people better.

## How much depends on the assumptions?

I varied the average acceptance rate from 20% to 100%. In Bremen at five minutes, the gap was 3.00 per 100 at 20% and 11.88 at 80%. At 100% every rule gave the same answer.

I also varied how quickly willingness fell with distance, keeping average acceptance at 80%. [Across three slopes](reports/sensitivity.csv), the gradual rule yielded **61.02–65.42** arrivals within five minutes and **77.99–79.47** within 15 minutes. The short deadline was more sensitive in all three cases.

For each of the 150 main settings, I compared 1,000 simulated repetitions with the direct probability calculation. The largest discrepancy was 0.27 percentage points. This checks the implementation. Neither sample contains replies to the proposed moves.

## What this changes for my research

I would keep the radius rule as a benchmark and test zone designs under several plausible responses. The question I want to answer next is whether the preferred zone design changes when drivers become less willing to travel far. That requires tracking vehicles and passenger demand over time. This pilot stops after each offer.

To test the driver model itself, I would need actual repositioning offers and replies, including refusals. I would estimate the relationship on an earlier period and check predicted acceptance against later replies by distance.

## Run locally

The notebook includes its outputs. The three small input tables are in [data/processed](data/processed). No raw download is needed. From the project root, use an existing Python environment with Jupyter or the VS Code Jupyter extension.

```bash
python -m pip install --no-cache-dir -r requirements.txt
```

Open [Driver_simulation.ipynb](Driver_simulation.ipynb), select that Python environment and choose **Run All**. The notebook writes charts and tables to [reports](reports). The [methods page](METHODS.md) explains how to rebuild the inputs from the original files.

## Reading behind the model

* [Ashkrof et al., On the Relocation Behavior of Ride-sourcing Drivers](https://doi.org/10.1080/19427867.2023.2192581) found that distance can discourage drivers from following relocation advice. The numerical slope here is an assumption.
* [Kenneth Train, Discrete Choice Methods with Simulation, chapter 3](https://eml.berkeley.edu/books/choice2nd/Ch03_p34-75.pdf) explains the logit model used for the gradual rule.
* [Brar et al., Vehicle Rebalancing Under Adherence Uncertainty](https://arxiv.org/abs/2412.16632) discuss how driver responses enter fleet decisions. This pilot does not model changes in driver trust over time.

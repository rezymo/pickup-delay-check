# Can a long pickup delay identify a rejected ride?

I started with a simple rule: flag a request if more than ten minutes pass before pickup. Before using that rule in a fleet model, I wanted to know what the timestamps actually tell us.

Ten minutes is an example. There is no fitted threshold here.

## Two checks on the same assumption

| Source | Interval over 10 minutes | Count | Share |
| --- | --- | ---: | ---: |
| NYC TLC, January 2024 | Recorded request to pickup | 681,939 / 19,475,678 | 3.50% |
| Bremen, Track 1, Scenario 1 | Request creation to earliest permitted service | 333 / 2,248 | 14.81% |

**NYC.** All 681,939 flagged rows have a recorded pickup and a later drop-off. A rule that marks them as unserved would discard trips that took place. The records leave open whether an earlier driver turned down an offer.

**Bremen.** Take request-24. It appears at second 7,451 and first becomes eligible at second 9,628. At the ten-minute mark it still has 26 minutes and 17 seconds to go before service can start. This follows from the input alone, even with a taxi already at the origin.

The two percentages have different meanings. Comparing them as city rejection rates would be misleading. Bremen supplies a time window, not an observed pickup. Its documented rejection command comes from the optimiser. Neither input records an idle driver's response to a proposed empty move.

For a repositioning study, I would keep the passenger outcome and the driver's response to an empty move as separate variables. Estimating the second would require a record of the move offered and the driver's response.

## Reproduce the counts

From the project root on Linux, with Python 3.11 or newer, curl and unzip:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash download.sh
python -m unittest discover -s tests -v
python src/check_delays.py
```

The download is about 480 MB. The script checks both files against the original SHA-256 hashes. If a source changes, check the version before rerunning. To use local copies, put the two files named in checksums.txt in data/raw/ and run the same commands. Raw inputs are ignored by Git.

The [output table](data/processed/cutoff_counts.csv) includes all row counts and exclusions. No intermediate files are needed. Change CUTOFF_MINUTES in src/check_delays.py to try another cutoff. Exactly ten minutes does not count as over ten.

## Data notes

- [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) and [HVFHV dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf). The January file contains 19,663,930 rows. The check keeps request_datetime <= pickup_datetime < dropoff_datetime, excluding 188,252 rows. Each row is counted once. The request timestamp is used as recorded. No offer history is inferred.
- [GECCO X-RideOpt repository](https://gitlab.informatik.uni-bremen.de/evoal/vehicle-routing-problem/gecco26-competition/-/tree/e8eb066534ffea44c530ff7c28daa84c39aa9a01/scenarios/track-1/scenario-1) and [request events](https://evoal.de/docs/competition26/events-request). For each ride in requests.json, subtract the event time from earliest-service-time. If the field is absent the ride is eligible immediately. No simulator or dispatch algorithm is run.

## Threshold sensitivity

Run `python src/sweep.py` from the project root. [Full results](data/processed/thresholds.csv) cover 0 through 60 minutes in one-minute steps. Each percentage uses the corresponding source total. Neither series estimates driver refusal.

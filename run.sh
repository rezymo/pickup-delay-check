#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
bash download.sh
python -m unittest discover -s tests -v
python src/check_delays.py
python src/sweep.py
python src/offers.py
python src/compare.py
python src/figures.py

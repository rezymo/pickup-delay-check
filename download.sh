#!/usr/bin/env bash
# Fetch only the inputs used in this check. Run with bash download.sh.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/raw
cd data/raw
tlc=fhvhv_tripdata_2024-01.parquet
repo=https://gitlab.informatik.uni-bremen.de/evoal/vehicle-routing-problem/gecco26-competition
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if [[ ! -f "$tlc" ]]; then
    curl -fL --retry 2 "https://d37ci6vzurychx.cloudfront.net/trip-data/$tlc" -o "$tmp/$tlc"
    mv "$tmp/$tlc" .
fi
if [[ ! -f requests.json ]]; then
    curl -fL --retry 2 "$repo/-/archive/main/gecco26-competition-main.zip" -o "$tmp/repo.zip"
    unzip -p "$tmp/repo.zip" '*/scenarios/track-1/scenario-1/scenario/requests.json' > "$tmp/requests.json"
    mv "$tmp/requests.json" .
fi
sha256sum -c ../../checksums.txt

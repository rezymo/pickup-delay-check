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
for name in requests.json initial-fleet.json nodes.csv edges.csv; do
    if [[ ! -f "$name" ]]; then
        if [[ ! -f "$tmp/repo.zip" ]]; then
            curl -fL --retry 2 "$repo/-/archive/main/gecco26-competition-main.zip" -o "$tmp/repo.zip"
        fi
        unzip -p "$tmp/repo.zip" "*/scenarios/track-1/scenario-1/*/$name" > "$tmp/$name"
        mv "$tmp/$name" .
    fi
done
sha256sum -c ../../checksums.txt

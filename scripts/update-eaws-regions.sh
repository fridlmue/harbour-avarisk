#!/bin/sh
# Updates the bundled region names, properties and the map from https://gitlab.com/eaws/eaws-regions
# Borders and places of the map are from https://www.naturalearthdata.com (public domain)
# Usage: scripts/update-eaws-regions.sh [tag, branch or commit]
set -eu

target="$(cd "$(dirname "$0")/.." && pwd)/qml/pages/eaws-regions"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git clone --quiet --filter=blob:none --no-checkout https://gitlab.com/eaws/eaws-regions.git "$tmp/repo"
commit="$(git -C "$tmp/repo" rev-parse "${1:-HEAD}^{commit}")"
git -C "$tmp/repo" archive "$commit" LICENSE \
    public/micro-regions public/micro-regions_names public/micro-regions_properties | tar -x -C "$tmp"

mkdir "$tmp/earth"
for file in ne_50m_admin_0_countries ne_10m_populated_places_simple; do
    curl --fail --silent --show-error --location --output "$tmp/earth/$file.geojson" \
        "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$file.geojson"
done
python3 "$(dirname "$0")/build-map-data.py" "$tmp/public/micro-regions" "$tmp/earth" "$tmp/map.json"

mkdir -p "$target"
for dir in micro-regions_names micro-regions_properties; do
    rm -rf "${target:?}/$dir"
    mv "$tmp/public/$dir" "$target/$dir"
    rm -f "$target/$dir/package.json"
done
mv "$tmp/LICENSE" "$target/LICENSE"
mv "$tmp/map.json" "$target/../map.json"

sed -i "s/^eaws-regions: .*/eaws-regions: $commit/" "$target/../dep_info.txt"
echo "eaws-regions updated to $commit"

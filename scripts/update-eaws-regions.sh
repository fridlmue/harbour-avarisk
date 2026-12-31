#!/bin/sh
# Updates the bundled region names and properties from https://gitlab.com/eaws/eaws-regions
# Usage: scripts/update-eaws-regions.sh [tag, branch or commit]
set -eu

target="$(cd "$(dirname "$0")/.." && pwd)/qml/pages/eaws-regions"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git clone --quiet --filter=blob:none --no-checkout https://gitlab.com/eaws/eaws-regions.git "$tmp/repo"
commit="$(git -C "$tmp/repo" rev-parse "${1:-HEAD}^{commit}")"
git -C "$tmp/repo" archive "$commit" LICENSE \
    public/micro-regions_names public/micro-regions_properties | tar -x -C "$tmp"

mkdir -p "$target"
for dir in micro-regions_names micro-regions_properties; do
    rm -rf "${target:?}/$dir"
    mv "$tmp/public/$dir" "$target/$dir"
    rm -f "$target/$dir/package.json"
done
mv "$tmp/LICENSE" "$target/LICENSE"

sed -i "s/^eaws-regions: .*/eaws-regions: $commit/" "$target/../dep_info.txt"
echo "eaws-regions updated to $commit"

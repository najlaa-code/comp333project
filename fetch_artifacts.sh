#!/usr/bin/env bash
# Download every non-expired daily CSV artifact into ./dataset/
# Needs GitHub CLI (gh auth login). Run from inside the repo clone.
set -euo pipefail
mkdir -p dataset && cd dataset
gh api "repos/{owner}/{repo}/actions/artifacts?per_page=100" --paginate \
  --jq '.artifacts[] | select(.name | startswith("urgences-")) | select(.expired | not) | "\(.id) \(.name)"' |
while read -r id name; do
  gh api "repos/{owner}/{repo}/actions/artifacts/$id/zip" > "$name.zip"
  unzip -oq "$name.zip" && rm "$name.zip"
  echo "got $name"
done
echo "$(ls *.csv | wc -l) daily files in ./dataset"

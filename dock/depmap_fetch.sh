#!/bin/bash
# Fetch the DepMap 24Q4 files the audit needs and run it.
# The 429 MB gene-effect matrix is streamed, never stored.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p depmap
base=https://ndownloader.figshare.com/files

[ -s depmap/Model.csv ] || curl -sL -o depmap/Model.csv "$base/51065297"
[ -s depmap/common_essential.csv ] || curl -sL -o depmap/common_essential.csv "$base/51063560"
[ -s depmap/nonessential.csv ] || curl -sL -o depmap/nonessential.csv "$base/51063566"

if [ ! -s depmap/luad_gene_means.csv ]; then
  echo "streaming the 429 MB gene-effect matrix (one pass)..."
  curl -sL "$base/51064667" | python3 -u depmap_strip.py
fi

python3 -u depmap_audit.py

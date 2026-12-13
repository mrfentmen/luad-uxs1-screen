#!/bin/bash
cd "$(dirname "$0")"
set -euo pipefail
echo "streaming 507 MB expression matrix..."
curl -sL https://ndownloader.figshare.com/files/51065489 | GENE_LIST=UGDH,UXS1,UGP2 python3 -u depmap_expr.py
echo
python3 -u depmap_biomarker.py

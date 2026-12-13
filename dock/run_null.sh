#!/bin/bash
cd "$(dirname "$0")"
set -euo pipefail
echo "streaming 429 MB gene-effect matrix for the null panel..."
curl -sL https://ndownloader.figshare.com/files/51064667 | NPANEL=600 python3 -u depmap_null.py
echo
python3 -u depmap_null_audit.py

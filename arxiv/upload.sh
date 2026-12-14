#!/bin/sh
# Prepare an arXiv upload in one run, and refuse to pretend it is ready.
#
#   sh arxiv/upload.sh
#
# It stops at the first problem. It does not upload anything: arXiv upload is a
# browser flow and no script here has credentials.
set -eu

cd "$(dirname "$0")/.."

fail() { printf '\nSTOP: %s\n' "$1" >&2; exit 1; }

printf '1/6 author details\n'
field() { grep -m1 "^ *$1:" AUTHORS.md 2>/dev/null | cut -d: -f2- | sed 's/^ *//' || true; }
NAME=$(field Name); AFF=$(field Affiliation); EMAIL=$(field Email)
[ -n "$NAME" ] && [ "$NAME" != "TODO" ] || fail "AUTHORS.md has no name. Fill Name, Affiliation and Email."
[ -n "$AFF" ] && [ "$AFF" != "TODO" ] || fail "AUTHORS.md has no affiliation."
case "$EMAIL" in
  ""|TODO*) fail "AUTHORS.md has no email." ;;
  *@*) : ;;
  *) fail "AUTHORS.md email is not an address: $EMAIL" ;;
esac
printf '   ok: %s, %s, %s\n' "$NAME" "$AFF" "$EMAIL"

printf '2/6 LaTeX engine\n'
[ -x tools/tectonic ] || fail "tools/tectonic is missing. See arxiv/README.md for the download command."

printf '3/6 regenerate the source from the manuscript\n'
python3 dock/mktex.py

printf '4/6 compile\n'
tools/tectonic -X compile arxiv/luad-uxs1-screen.tex

printf '5/6 checks\n'
python3 code/arxiv_audit.py
python3 code/build_diff.py --exact

printf '6/6 source archive\n'
python3 dock/mkzip.py
python3 code/zip_check.py

cat <<'EOF'

Ready to upload, as far as a script can tell.

  Files for arXiv: arxiv/luad-uxs1-screen.tex, arxiv/sections/, arxiv/figures/
  Archive:         arxiv/luad-uxs1-screen-source.zip
  Category:        q-bio.QM, cross-list q-bio.CB
  Author details:  arxiv/metadata.txt (fill the same values as AUTHORS.md)
  Corrections:     decide whether section 7 stays - see arxiv/README.md

Still yours to do: the arXiv web form, the author list, and reading the PDF once
with your own eyes.
EOF

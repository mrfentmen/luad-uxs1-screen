#!/bin/bash
cd "$(dirname "$0")"
mkdir -p docked logs
dock_one() {
  f="$1"; id=$(basename "$f" .pdbqt)
  [ -s "docked/$id.pdbqt" ] && return 0
  ./vina --receptor rec.pdbqt --ligand "$f" \
    --center_x 41.79 --center_y 34.96 --center_z 24.85 \
    --size_x 16 --size_y 16 --size_z 16 \
    --exhaustiveness 2 --num_modes 1 --seed 42 --cpu 1 \
    --out "docked/$id.pdbqt" > "logs/$id.log" 2>&1
}
export -f dock_one
ls lig3/*.pdbqt | xargs -P 4 -I{} bash -c 'dock_one "$@"' _ {}
echo "ALL_DOCKS_DONE $(ls docked/*.pdbqt 2>/dev/null | wc -l)"

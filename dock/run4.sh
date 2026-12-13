#!/bin/bash
cd "$(dirname "$0")"
for d in chunks/c1 chunks/c2 chunks/c3 chunks/c4; do
  ./vina --receptor rec.pdbqt --batch "$d" --dir docked \
    --center_x 41.79 --center_y 34.96 --center_z 24.85 \
    --size_x 15 --size_y 15 --size_z 15 \
    --exhaustiveness 1 --num_modes 1 --seed 42 --cpu 1 \
    --max_evals 50000 > "log_$(basename $d).txt" 2>&1 &
done
wait
echo "ALL_DONE $(ls docked/*.pdbqt 2>/dev/null | wc -l)"

#!/bin/bash
# Two reference ligands into the derived-box UDP site.
# argv: $1 = ligand pdbqt, $2 = output name
set -u
for pair in "nad.pdbqt:nad_udp2b69" "lig_ref/plantainosideD.pdbqt:plantainosideD_udp2b69"; do
    lig="${pair%%:*}"
    tag="${pair#*:}"
    out="final_out/${tag}.pdbqt"
    [ -s "$out" ] && continue
    ./vina --receptor rec.pdbqt --ligand "$lig" \
        --center_x 50.48 --center_y 21.14 --center_z 23.36 \
        --size_x 19.5 --size_y 16.2 --size_z 16.8 \
        --exhaustiveness 8 --num_modes 5 --seed 42 --cpu 4 \
        --out "$out" > "docks_${tag}.log" 2>&1
    echo "done: $out"
    grep -m1 "VINA RESULT" "$out" 2>/dev/null
done
echo "ALL DOCKS COMPLETE"

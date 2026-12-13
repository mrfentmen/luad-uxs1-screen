"""General receptor preparation.

Takes a PDB, keeps chosen chains, optionally keeps chosen HETATM residues as
rigid receptor atoms, drops waters and every other heteroatom, converts MSE to
MET and resolves alternate locations. Writes a clean PDB ready for
mk_prepare_receptor.py, plus the centroid and span of every kept ligand so the
docking box can be placed on real chemistry instead of a guess.

Usage:
    python prep_receptor2.py 4gll.pdb "A" "NAD" out4gll
"""
import collections, sys

AA = set("ALA ARG ASN ASP CYS GLN GLU GLY HIS ILE LEU LYS MET PHE PRO SER THR "
         "TRP TYR VAL MSE HID HIE HIP CYX ASH GLH LYN".split())


def main():
    pdb = sys.argv[1]
    keep_chains = set(sys.argv[2].replace(" ", ""))
    keep_het = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] != "-" else set()
    stem = sys.argv[4] if len(sys.argv) > 4 else "receptor"

    dropped = collections.Counter()
    out, coords = [], collections.defaultdict(list)

    for line in open(pdb):
        if line[:6] not in ("ATOM  ", "HETATM"):
            continue
        resn = line[17:20].strip()
        chain = line[21]
        alt = line[16]
        if chain not in keep_chains:
            dropped["other_chain"] += 1
            continue
        is_het = line[:6] == "HETATM" or resn not in AA
        if is_het:
            if resn in keep_het:
                coords[resn].append((float(line[30:38]), float(line[38:46]),
                                     float(line[46:54])))
                # keep the cofactor as an ordinary atom record, no altloc
                out.append("ATOM  " + line[6:16] + " " + line[17:])
            else:
                dropped[resn] += 1
            continue
        if alt not in (" ", "A"):
            dropped["altloc"] += 1
            continue
        if line[12:16].strip() == "H":
            dropped["hydrogen"] += 1
            continue
        if resn == "MSE":
            line = line[:17] + "MET" + line[20:]
            if line[12:16].strip() == "SE":
                line = line[:12] + " SD " + line[16:]
                if len(line) >= 78:
                    line = line[:76] + " S  " + line[78:]
            line = "ATOM  " + line[6:]
        out.append(line)

    out += ["TER", "END"]
    fn = f"{stem}.pdb"
    open(fn, "w").write("".join(l if l.endswith("\n") else l + "\n" for l in out))
    atoms = sum(1 for l in out if l.startswith("ATOM"))
    print(f"{fn}: {atoms} atoms, chains {''.join(sorted(keep_chains))}, "
          f"kept het {sorted(keep_het) or 'none'}")
    print(f"  dropped: {dict(dropped)}")
    for name, pts in coords.items():
        n = len(pts)
        c = [sum(p[i] for p in pts) / n for i in range(3)]
        span = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
        print(f"  {name}: {n} atoms centre "
              f"{c[0]:.2f} {c[1]:.2f} {c[2]:.2f} span "
              f"{span[0]:.1f} {span[1]:.1f} {span[2]:.1f}")


if __name__ == "__main__":
    main()

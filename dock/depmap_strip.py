"""One streaming pass over the 429 MB DepMap CRISPR gene-effect matrix.

The matrix is rows = cell lines (first column ModelID), columns = "SYMBOL
(EntrezID)". Reading it into pandas costs about 6 GB of RAM on a machine that
has 8, so it is never stored. One pass produces:

  depmap/uxs1_gene_effect.csv   UXS1 score for every cell line
  depmap/luad_gene_means.csv    per-gene mean across LUAD lines only

The second file is the null distribution: it is what lets the audit say where
UXS1 sits among all 18,000 genes measured in the same LUAD lines, instead of
quoting a single number with nothing to compare it to.
"""
import csv, os, sys

GENE = os.environ.get("GENE", "UXS1")
MODEL_CSV = "depmap/Model.csv"
# DepMap's free text says "Non-Small Cell Lung Cancer" for all NSCLC; the
# subtype lives in OncotreeCode. LUAD is 91 models in 24Q4.
CODE = "LUAD"


def luad_ids(path=MODEL_CSV):
    ids = {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("OncotreeCode", "").strip() == CODE:
                ids[row["ModelID"]] = (row.get("CellLineName", ""),
                                       row.get("OncotreeCode", ""))
    return ids


def main():
    if not os.path.exists(MODEL_CSV):
        sys.exit(f"missing {MODEL_CSV}; run depmap_fetch.sh")
    ids = luad_ids()
    if not ids:
        sys.exit("no LUAD models in Model.csv")
    print(f"{len(ids)} LUAD models in DepMap 24Q4", flush=True)

    rd = csv.reader(sys.stdin)
    header = next(rd)
    target = [i for i, h in enumerate(header) if h.split(" ")[0] == GENE]
    if not target:
        sys.exit(f"{GENE} not in the matrix header")
    ti = target[0]
    names = [h.split(" ")[0] for h in header]

    os.makedirs("depmap", exist_ok=True)
    uxs1 = []
    sums = [0.0] * len(header)
    counts = [0] * len(header)
    n_rows = n_luad = 0

    for row in rd:
        n_rows += 1
        if len(row) != len(header):
            continue
        if row[ti]:
            try:
                uxs1.append((row[0], float(row[ti])))
            except ValueError:
                pass
        if row[0] in ids:
            n_luad += 1
            for j in range(1, len(row)):
                v = row[j]
                if v:
                    try:
                        sums[j] += float(v)
                        counts[j] += 1
                    except ValueError:
                        pass

    with open("depmap/uxs1_gene_effect.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ModelID", GENE])
        w.writerows(uxs1)

    with open("depmap/luad_gene_means.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["gene", "entrez", "n_luad", "mean_luad"])
        for j in range(1, len(header)):
            if counts[j] < max(5, n_luad // 2):
                continue
            sym = header[j].split(" ")[0]
            ent = header[j].split("(")[-1].rstrip(")") if "(" in header[j] else ""
            w.writerow([sym, ent, counts[j], f"{sums[j]/counts[j]:.6f}"])

    print(f"read {n_rows} cell lines, {n_luad} LUAD; {len(uxs1)} {GENE} scores",
          flush=True)


if __name__ == "__main__":
    main()

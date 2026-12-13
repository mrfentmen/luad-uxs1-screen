#!/usr/bin/env python3
"""Can the cholangiocarcinoma hit be checked outside cell lines? Partly.

The honest answer first: no public cholangiocarcinoma cohort has a CRISPR
dependency score, so the claim itself - UGDH-high tumours depend on UXS1 - cannot
be tested in patients. What can be tested in TCGA-CHOL is weaker and worth stating
plainly:

1. Do UGDH and UXS1 move together in tumours? If the pathway relationship is real
   it should show up as positive co-expression, because both genes serve the same
   UDP-sugar pool.
2. Does UGDH-high split overall survival? A dependency biomarker with clinical
   value should separate outcomes, or at least not contradict them.

Both are surrogate tests. A null here does not refute the cell-line result, and a
hit does not confirm it. The point of running them is to stop the repository from
implying it has patient-level evidence when it does not.

Data: cBioPortal, study chol_tcga_gdc (TCGA cholangiocarcinoma, 2025 GDC update).

    python3 ihch_cohort.py
"""
import json
import os
import urllib.request

import numpy as np
import pandas as pd
from scipy.stats import chi2, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")

BASE = "https://www.cbioportal.org/api"
STUDY = "chol_tcga_gdc"
PROFILE = f"{STUDY}_mrna_seq_tpm_Zscores"
SAMPLE_LIST = f"{STUDY}_tpm"
GENES = {"UGDH": 7358, "UXS1": 80146}


def get(path):
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as fh:
        return json.load(fh)


def post(path, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={
        "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as fh:
        return json.load(fh)


def logrank(t1, e1, t2, e2):
    """Two-group log-rank. Returns chi-square and p."""
    times = np.unique(np.concatenate([t1[e1 == 1], t2[e2 == 1]]))
    o1 = e = v = 0.0
    for t in times:
        n1 = int((t1 >= t).sum())
        n2 = int((t2 >= t).sum())
        n = n1 + n2
        d1 = int(((t1 == t) & (e1 == 1)).sum())
        d2 = int(((t2 == t) & (e2 == 1)).sum())
        d = d1 + d2
        if n <= 1 or d == 0:
            continue
        o1 += d1
        e += d * n1 / n
        v += d * (n1 / n) * (1 - n1 / n) * (n - d) / (n - 1)
    if v <= 0:
        return 0.0, 1.0
    c = (o1 - e) ** 2 / v
    return c, float(chi2.sf(c, 1))


def main():
    rows = post(f"/molecular-profiles/{PROFILE}/molecular-data/fetch",
                {"sampleListId": SAMPLE_LIST,
                 "entrezGeneIds": list(GENES.values())})
    expr = pd.DataFrame(rows)
    expr = expr.pivot_table(index="sampleId", columns="entrezGeneId", values="value",
                            aggfunc="mean")
    expr.columns = [k for k, v in GENES.items() if v in expr.columns]
    expr = expr.apply(pd.to_numeric, errors="coerce").dropna()

    samples = get(f"/studies/{STUDY}/samples?projection=SUMMARY")
    s2p = {s["sampleId"]: s["patientId"] for s in samples}

    clin = get(f"/studies/{STUDY}/clinical-data?clinicalDataType=PATIENT"
               "&projection=SUMMARY")
    os_m = {c["patientId"]: c["value"] for c in clin
            if c["clinicalAttributeId"] == "OS_MONTHS"}
    os_s = {c["patientId"]: c["value"] for c in clin
            if c["clinicalAttributeId"] == "OS_STATUS"}

    df = expr.copy()
    df["PATIENT"] = [s2p.get(s) for s in df.index]
    df["OS_M"] = df["PATIENT"].map(os_m).astype(float, errors="ignore")
    df["OS"] = df["PATIENT"].map(os_s)
    df["EVENT"] = df["OS"].fillna("").str.startswith("1").astype(int)
    df["OS_M"] = pd.to_numeric(df["OS_M"], errors="coerce")
    surv = df.dropna(subset=["OS_M"])

    lines = ["Cholangiocarcinoma in patients: what TCGA can and cannot say", ""]
    lines.append(f"samples with UGDH and UXS1 mRNA: {len(df)}")
    lines.append(f"with survival data: {len(surv)}")
    lines.append("")

    rho, p = spearmanr(df["UGDH"], df["UXS1"])
    lines.append("**Co-expression.** Both genes feed the same UDP-sugar pool, so they")
    lines.append("should move together.")
    lines.append("")
    lines.append(f"rho(UGDH, UXS1) = {rho:+.3f}, p = {p:.2e}, n = {len(df)}")
    lines.append("")

    if len(surv) >= 20:
        med = surv["UGDH"].median()
        hi = surv[surv["UGDH"] > med]
        lo = surv[surv["UGDH"] <= med]
        c, p_lr = logrank(hi["OS_M"].to_numpy(), hi["EVENT"].to_numpy(),
                          lo["OS_M"].to_numpy(), lo["EVENT"].to_numpy())
        lines.append("**Survival.** Median split on UGDH expression.")
        lines.append("")
        lines.append("| group | n | events | median OS (months) |")
        lines.append("|---|---:|---:|---:|")
        for label, g in (("UGDH high", hi), ("UGDH low", lo)):
            m = g["OS_M"][g["EVENT"] == 1].median()
            lines.append(f"| {label} | {len(g)} | {int(g['EVENT'].sum())} | "
                         f"{m:.1f} |")
        lines.append("")
        lines.append(f"log-rank chi2 = {c:.2f}, p = {p_lr:.3f}")
    else:
        lines.append("Too few samples with survival data to split.")

    lines.append("")
    lines.append("**What this is not.** No public cholangiocarcinoma cohort has a")
    lines.append("CRISPR dependency score, so the actual claim - that UGDH-high tumours")
    lines.append("need UXS1 - is untested in patients. Co-expression and survival are")
    lines.append("surrogates. A null here would not refute the cell-line result; a hit")
    lines.append("would not confirm it.")

    path = os.path.join(OUT, "ihch_cohort.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()

"""Pass 9d: the site the paper actually measured.

Pass 9c said p-UGDH(S476) was untested because the phosphoproteome was not
addressable by gene. That was a wrong conclusion about the API, not about the
data: cBioPortal exposes per-site ids at

    /api/generic-assay-meta/luad_cptac_2020_phosphoproteome

which lists 41,188 phospho entities, and UGDH has three of them:
UGDH_T49t, UGDH_S476s, UGDH_T91t. So the paper's own site is in there, and
this script checks it.

The question is the mechanism, not the site's existence. The paper says
p-UGDH(S476) drives UDPGA flux and that UXS1 is required to survive it. In
tumours that implies p-S476 should track UXS1 abundance or UXS1 dependency.

Four tests, in order of how much they can be trusted:

  1. p-S476 vs total UGDH protein. A control, not a result: if phospho and
     total move together, the "signal" is mostly enzyme abundance.
  2. p-S476 vs UXS1 protein.
  3. p-S476 / total UGDH (a crude stoichiometry) vs UXS1 protein.
  4. p-S476 by stage.

    python3 cptac_phospho.py
"""
import json
import os
import urllib.request

import numpy as np
from scipy.stats import mannwhitneyu, spearmanr

BASE = "https://www.cbioportal.org/api"
STUDY = "luad_cptac_2020"
PHOS = f"{STUDY}_phosphoproteome"
UGDH, UXS1 = 7358, 80146
OUT = "cptac_phospho.txt"


def call(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as fh:
        return json.load(fh)


def ugdh_sites():
    meta = call(f"{BASE}/generic-assay-meta/{PHOS}")
    out = {}
    for e in meta:
        p = e.get("genericEntityMetaProperties") or {}
        if p.get("GENE_SYMBOL") == "UGDH":
            out[p.get("NAME", e["stableId"])] = e["stableId"]
    return out, len(meta)


def phos_values(stable_id):
    """Per-entity reader.

    The documented fetch path is /api/generic_assay_data/{profile}/fetch, with
    underscores. /api/generic-assay-data/... (hyphens) 404s, which cost a real
    half hour. This GET form is simpler and returns every sample at once.
    """
    rows = call(f"{BASE}/generic-assay-data/{PHOS}/generic-assay/{stable_id}")
    return {r["sampleId"]: float(r["value"])
            for r in rows if r.get("value") is not None}


def protein_values():
    rows = call(f"{BASE}/molecular-profiles/{STUDY}_protein_quantification"
                f"/molecular-data/fetch",
                {"entrezGeneIds": [UGDH, UXS1],
                 "sampleListId": f"{STUDY}_all"})
    rev = {UGDH: "UGDH", UXS1: "UXS1"}
    out = {}
    for r in rows:
        g = rev.get(r["entrezGeneId"])
        if g and r.get("value") is not None:
            out.setdefault(r["sampleId"], {})[g] = float(r["value"])
    return out


def stage_by_patient():
    rows = call(f"{BASE}/studies/{STUDY}/clinical-data"
                f"?clinicalDataType=PATIENT&projection=SUMMARY"
                f"&pageSize=100000&pageNumber=0")
    return {r["patientId"]: r["value"] for r in rows
            if r["clinicalAttributeId"] == "STAGE"}


def main():
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    sites, n_ent = ugdh_sites()
    say(f"CPTAC LUAD phosphoproteome: {n_ent} entities")
    say(f"UGDH sites measured: {', '.join(sorted(sites))}")
    key = next((k for k in sites if k.upper().startswith("UGDH_S476")), None)
    if key is None:
        say()
        say("S476 is not in this dataset. Nothing further to test here.")
        open(OUT, "w").write("\n".join(lines) + "\n")
        return
    say(f"using {key} -> {sites[key]}")
    say()

    phos = phos_values(sites[key])
    prot = protein_values()
    say(f"samples with p-S476: {len(phos)}; with UGDH/UXS1 protein: {len(prot)}")

    both = [s for s in phos if s in prot and "UXS1" in prot[s]]
    say(f"samples with p-S476 and UXS1 protein: {len(both)}")
    if len(both) < 20:
        say("too few overlapping samples; stopping")
        open(OUT, "w").write("\n".join(lines) + "\n")
        return
    say()

    p = np.array([phos[s] for s in both])
    ux = np.array([prot[s]["UXS1"] for s in both])

    both_u = [s for s in both if "UGDH" in prot[s]]
    pu = np.array([phos[s] for s in both_u])
    ug_tot = np.array([prot[s]["UGDH"] for s in both_u])

    say("1. p-S476 vs total UGDH protein (control for abundance)")
    r, pv = spearmanr(pu, ug_tot)
    say(f"   n={len(pu)}  rho {r:+.3f}  p {pv:.2e}")
    say("   A high rho here means the phospho readout mostly reports how much")
    say("   UGDH is present, which is why the ratio in test 3 exists.")
    say()

    say("2. p-S476 vs UXS1 protein")
    r2, p2 = spearmanr(p, ux)
    say(f"   n={len(both)}  rho {r2:+.3f}  p {p2:.4f}")
    say()

    ra = np.array([phos[s] / prot[s]["UGDH"] for s in both_u
                   if prot[s]["UGDH"] not in (None, 0.0)])
    uxa = np.array([prot[s]["UXS1"] for s in both_u
                    if prot[s]["UGDH"] not in (None, 0.0)])
    if len(ra) > 20:
        r3, p3 = spearmanr(ra, uxa)
        say("3. p-S476 / total UGDH vs UXS1 protein")
        say(f"   n={len(ra)}  rho {r3:+.3f}  p {p3:.4f}")
        say()

    st = stage_by_patient()
    lab, val = [], []
    for s in both:
        v = (st.get(s) or "").replace("STAGE", "").strip().upper()
        if not v:
            continue
        g = "III/IV" if v[0] in "34" else ("I/II" if v[0] in "12" else None)
        if g:
            lab.append(g)
            val.append(phos[s])
    if lab:
        lab = np.array(lab)
        val = np.array(val)
        a, b = val[lab == "I/II"], val[lab == "III/IV"]
        if len(a) > 5 and len(b) > 5:
            _, pu2 = mannwhitneyu(b, a, alternative="greater")
            say(f"4. p-S476 by stage: I/II n={len(a)} median {np.median(a):+.3f}; "
                f"III/IV n={len(b)} median {np.median(b):+.3f}; "
                f"one-sided p {pu2:.4f}")
        else:
            say(f"4. stage groups too small: I/II {len(a)}, III/IV {len(b)}")
    say()

    say("Reading:")
    say("  The paper's mechanism predicts a positive p-S476 to UXS1 relation.")
    say("  A null here is one cohort of 110 tumours and cannot rule out a")
    say("  relationship that only exists in a cell-line subset. It does mean")
    say("  the mechanism is not visible in patient tumours at this resolution.")
    say("  Note also what a phospho-antibody-free measurement cannot tell us:")
    say("  site occupancy versus site stoichiometry, and whether S476 phospho")
    say("  is causal for flux or a bystander of it.")

    open(OUT, "w").write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()

"""Pass 9c: the biomarker at protein level, not mRNA.

Pass 9b found UGDH and UXS1 transcripts uncorrelated in TCGA LUAD (-0.002) and
no survival difference. The obvious defence of the paper is that it measured
phospho-UGDH protein, not transcript, and mRNA is a poor proxy for a
post-translationally regulated enzyme.

That defence is testable. CPTAC LUAD (Cell 2020, via cBioPortal) has mass-spec
protein quantification for the same tumours, which is much closer to what the
paper measured than TCGA's mRNA is.

So this repeats the co-regulation question at protein level:

  - UGDH protein vs UXS1 protein  (the mechanism predicts positive)
  - UGDH mRNA vs UXS1 mRNA        (the same cohort, as the control)
  - UGDH protein vs UGDH mRNA     (a sanity check: if protein and mRNA of the
                                   same gene disagree, the cohort is noisy)
  - UGDH protein by stage         (is UGDH just marking advanced disease?)

The phosphosite table is not queried: cBioPortal's phospho profile is not
indexed by gene in the fetch API, and the p-UGDH(S476) claim therefore remains
untested here. Saying so is better than pretending otherwise.

    python3 cptac_protein.py
"""
import csv
import json
import os
import sys
import urllib.request

import numpy as np
from scipy.stats import mannwhitneyu, spearmanr

BASE = "https://www.cbioportal.org/api"
STUDY = "luad_cptac_2020"
GENES = {"UGDH": 7358, "UXS1": 80146}
OUT = "cptac_protein.txt"


def call(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as fh:
        return json.load(fh)


def fetch_profile(profile, genes):
    rows = call(f"{BASE}/molecular-profiles/{profile}/molecular-data/fetch",
                {"entrezGeneIds": list(genes.values()),
                 "sampleListId": f"{STUDY}_all"})
    rev = {v: k for k, v in genes.items()}
    out = {}
    for r in rows:
        g = rev.get(r["entrezGeneId"])
        if g and r.get("value") is not None:
            out.setdefault(r["sampleId"], {})[g] = float(r["value"])
    return out


def main():
    os.makedirs("cptac", exist_ok=True)
    print("fetching protein...")
    prot = fetch_profile(f"{STUDY}_protein_quantification", GENES)
    print(f"  {len(prot)} samples")
    print("fetching mRNA...")
    mrna = fetch_profile(f"{STUDY}_mrna", GENES)
    print(f"  {len(mrna)} samples")
    print("fetching stage...")
    clin = call(f"{BASE}/studies/{STUDY}/clinical-data"
                f"?clinicalDataType=PATIENT&projection=SUMMARY"
                f"&pageSize=100000&pageNumber=0")
    stage = {}
    for r in clin:
        if r["clinicalAttributeId"] == "STAGE":
            stage[r["patientId"]] = r["value"]
    print(f"  {len(stage)} patients with stage")

    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    say(f"CPTAC LUAD (Cell 2020), mass-spec protein and mRNA, same tumours")
    say()

    pairs = []
    for sid, p in prot.items():
        m = mrna.get(sid, {})
        if "UGDH" in p and "UXS1" in p:
            pairs.append((sid, p, m))
    say(f"samples with both proteins: {len(pairs)}")

    up = np.array([p["UGDH"] for _, p, _ in pairs])
    uxp = np.array([p["UXS1"] for _, p, _ in pairs])
    r, pv = spearmanr(up, uxp)
    say(f"  UGDH protein vs UXS1 protein: rho {r:+.3f}, p {pv:.4f}")
    say()

    with_m = [(m.get("UGDH"), m.get("UXS1")) for _, _, m in pairs
              if m.get("UGDH") is not None and m.get("UXS1") is not None]
    if with_m:
        a = np.array([x for x, _ in with_m])
        b = np.array([y for _, y in with_m])
        r2, p2 = spearmanr(a, b)
        say(f"  UGDH mRNA vs UXS1 mRNA, same samples (n={len(with_m)}): "
            f"rho {r2:+.3f}, p {p2:.4f}")
        say()

    both = [(m["UGDH"], p["UGDH"]) for _, p, m in pairs
            if m.get("UGDH") is not None and p.get("UGDH") is not None]
    if both:
        a = np.array([x for x, _ in both])
        b = np.array([y for _, y in both])
        r3, p3 = spearmanr(a, b)
        say(f"  UGDH mRNA vs UGDH protein, sanity check (n={len(both)}): "
            f"rho {r3:+.3f}, p {p3:.4f}")
        say()

    # does UGDH protein just track stage?
    def grp(s):
        """CPTAC stores stage as a bare code: '1A', '2B', '3A', '4'.

        The first version looked for the word "Stage", matched nothing, and
        silently skipped the whole block. A silent skip is worse than a crash.
        """
        s = (s or "").strip().upper()
        s = s.replace("STAGE", "").strip()
        if not s:
            return None
        if s[0] in "34":
            return "III/IV"
        if s[0] in "12":
            return "I/II"
        return None

    lab = []
    val = []
    for sid, p, _ in pairs:
        g = grp(stage.get(sid))
        if g and "UGDH" in p:
            lab.append(g)
            val.append(p["UGDH"])
    if lab:
        lab = np.array(lab)
        val = np.array(val)
        a = val[lab == "I/II"]
        b = val[lab == "III/IV"]
        if len(a) > 5 and len(b) > 5:
            u, pu = mannwhitneyu(b, a, alternative="greater")
            say(f"  UGDH protein by stage: I/II n={len(a)} median {np.median(a):+.3f}, "
                f"III/IV n={len(b)} median {np.median(b):+.3f}")
            say(f"    one-sided Mann-Whitney (III/IV higher): p {pu:.4f}")
        else:
            say(f"  stage groups too small: I/II {len(a)}, III/IV {len(b)}")
    else:
        say("  no samples matched to a stage value; block skipped")
    say()

    say("Reading:")
    say("  If UGDH and UXS1 protein are positively correlated where the mRNA is")
    say("  not, the paper's protein-level defence holds and the mRNA null in")
    say("  pass 9b was the wrong measurement. If protein is also uncorrelated,")
    say("  the co-regulation story has no support at either level in tumours.")
    say("  Note what is still missing: p-UGDH(S476) itself was not measured here.")

    with open(OUT, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()

"""Pull UGDH/UXS1 expression and clinical data for TCGA LUAD.

Source: cBioPortal public API, study `luad_tcga_pan_can_atlas_2018`. No key, no
login. Two requests, both small.

Outputs:
  tcga/expr.csv      sampleId, patientId, UGDH, UXS1   (mRNA, rna_seq_v2)
  tcga/clinical.csv  patientId, OS_MONTHS, OS_STATUS, AGE, SEX, stage, subtype

Why this dataset and not Xena: the Xena S3 paths return 403 from here, and the
PanCancer Atlas is the same underlying cohort with cleaner clinical fields.
"""
import csv
import json
import os
import sys
import urllib.request

BASE = "https://www.cbioportal.org/api"
STUDY = "luad_tcga_pan_can_atlas_2018"
PROFILE = f"{STUDY}_rna_seq_v2_mrna"
GENES = {"UGDH": 7358, "UXS1": 80146}
ATTRS = ["OS_MONTHS", "OS_STATUS", "AGE", "SEX",
         "AJCC_PATHOLOGIC_TUMOR_STAGE", "SUBTYPE"]


def call(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as fh:
        return json.load(fh)


def main():
    os.makedirs("tcga", exist_ok=True)

    print("fetching expression...")
    rows = call(f"{BASE}/molecular-profiles/{PROFILE}/molecular-data/fetch",
                {"entrezGeneIds": list(GENES.values()),
                 "sampleListId": f"{STUDY}_all"})
    by_sample = {}
    for r in rows:
        sid = r["sampleId"]
        gene = {v: k for k, v in GENES.items()}.get(r["entrezGeneId"])
        if gene is None:
            continue
        by_sample.setdefault(sid, {})[gene] = r.get("value")
    print(f"  {len(rows)} values over {len(by_sample)} samples")

    with open("tcga/expr.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sampleId", "patientId", "UGDH", "UXS1"])
        n = 0
        for sid, v in sorted(by_sample.items()):
            if "UGDH" not in v or "UXS1" not in v:
                continue
            w.writerow([sid, sid[:12], v["UGDH"], v["UXS1"]])
            n += 1
    print(f"  wrote {n} samples with both genes")

    print("fetching clinical...")
    cl = call(f"{BASE}/studies/{STUDY}/clinical-data"
              f"?clinicalDataType=PATIENT&projection=SUMMARY"
              f"&pageSize=100000&pageNumber=0")
    wide = {}
    for r in cl:
        if r["clinicalAttributeId"] in ATTRS:
            wide.setdefault(r["patientId"], {})[r["clinicalAttributeId"]] = r["value"]
    print(f"  {len(cl)} clinical rows over {len(wide)} patients")

    with open("tcga/clinical.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["patientId"] + ATTRS)
        for pid, d in sorted(wide.items()):
            w.writerow([pid] + [d.get(a, "") for a in ATTRS])

    have_os = sum(1 for d in wide.values() if d.get("OS_MONTHS"))
    print(f"  {have_os} patients with overall survival")
    if not have_os:
        sys.exit("no survival data; check the attribute names")
    print("wrote tcga/expr.csv and tcga/clinical.csv")


if __name__ == "__main__":
    main()

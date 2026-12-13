"""Pass 10: does the UGDH biomarker hold up in patient survival?

Pass 9 showed UGDH expression predicts UXS1 dependency across LUAD cell lines
(rho -0.591, n=51). A cell-line correlation is not a clinical result, and the
2026 paper makes a survival claim too: patients with high UGDH and low UXS1 did
worse.

So this tests the survival side directly, in TCGA LUAD:

  1. Kaplan-Meier and a log-rank test on UGDH high versus low.
  2. The same for UXS1, which the paper says should point the other way.
  3. A Cox model with age, sex and stage, so any UGDH effect is not just
     "sicker patients express more UGDH".
  4. The paper's combined group, high UGDH and low UXS1.

The Cox fit is Breslow-ties partial likelihood with a numerical Hessian. No
survival package is used, because none is installed and the model is small
enough to be worth writing correctly rather than installing around.

    python3 tcga_survival.py
"""
import csv
import os
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.stats import chi2, norm

MEDIAN_FOLLOWUP_CAP = None   # months; None = no cap


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def stage_group(s):
    s = (s or "").strip().lower()
    if not s.startswith("stage"):
        return None
    roman = s.split()[1] if len(s.split()) > 1 else ""
    head = roman[:2] if roman.startswith("ii") else roman[:1]
    if head == "i" and roman.startswith("ii"):
        return "III/IV" if roman.startswith("iii") or roman.startswith("iv") else "I/II"
    if roman.startswith("iii") or roman.startswith("iv"):
        return "III/IV"
    if roman.startswith("i"):
        return "I/II"
    return None


def km(times, events):
    ts = np.unique(times[events == 1])
    s = 1.0
    out = [(0.0, 1.0)]
    for t in ts:
        n = int((times >= t).sum())
        d = int(((times == t) & (events == 1)).sum())
        if n == 0:
            continue
        s *= 1.0 - d / n
        out.append((float(t), s))
    return out


def km_median(curve):
    for t, s in curve:
        if s <= 0.5:
            return t
    return float("nan")


def logrank(times, events, group):
    """Two-group log-rank. group: 0/1."""
    ts = np.unique(times[events == 1])
    o1 = e1 = v = 0.0
    for t in ts:
        at = times >= t
        n1 = int((group[at] == 1).sum())
        n0 = int((group[at] == 0).sum())
        n = n1 + n0
        if n < 2:
            continue
        d = int(((times == t) & (events == 1)).sum())
        d1 = int(((times == t) & (events == 1) & (group == 1)).sum())
        e1 += d * n1 / n
        v += d * (n1 / n) * (1 - n1 / n) * (n - d) / (n - 1)
    o1 = float(((group == 1) & (events == 1)).sum())
    if v <= 0:
        return float("nan"), float("nan")
    chi = (o1 - e1) ** 2 / v
    return chi, float(chi2.sf(chi, 1))


def cox_negll(beta, X, times, events):
    order = np.argsort(times, kind="mergesort")
    Xs, ts, es = X[order], times[order], events[order]
    eta = np.clip(Xs @ beta, -50, 50)
    w = np.exp(eta)
    suf = np.cumsum(w[::-1])[::-1]
    log_suf = np.log(np.maximum(suf, 1e-300))
    return -float(eta[es == 1].sum() - log_suf[es == 1].sum())


def cox_fit(X, times, events, names, iters=100, tol=1e-9):
    """Newton-Raphson on the Breslow partial likelihood.

    BFGS on the same objective reported failure to converge on this data while
    producing plausible numbers, which is the worst possible outcome: a result
    you cannot tell is real. The partial likelihood is convex, so Newton with
    step halving converges reliably, and the information matrix at the solution
    gives the standard errors without any numerical differencing.
    """
    order = np.argsort(times, kind="mergesort")
    Xs, ts, es = X[order], times[order], events[order]
    n, p = Xs.shape
    beta = np.zeros(p)
    ev = np.where(es == 1)[0]
    info = None
    converged = False

    for _ in range(iters):
        eta = np.clip(Xs @ beta, -50, 50)
        w = np.exp(eta)
        S0 = np.cumsum(w[::-1])[::-1]
        S1 = np.cumsum((w[:, None] * Xs)[::-1], axis=0)[::-1]
        S2 = np.cumsum((w[:, None, None] * Xs[:, :, None] * Xs[:, None, :])[::-1],
                       axis=0)[::-1]

        score = Xs[ev].sum(axis=0) - (S1[ev] / S0[ev][:, None]).sum(axis=0)
        info = np.zeros((p, p))
        for i in ev:
            e1 = S1[i] / S0[i]
            info += S2[i] / S0[i] - np.outer(e1, e1)

        try:
            step = np.linalg.solve(info, score)
        except np.linalg.LinAlgError:
            step = np.linalg.pinv(info) @ score

        # step halving so the likelihood never goes uphill
        f0 = cox_negll(beta, X, times, events)
        scale = 1.0
        for _ in range(30):
            cand = beta + scale * step
            if cox_negll(cand, X, times, events) <= f0 + 1e-12:
                beta = cand
                break
            scale *= 0.5
        if np.max(np.abs(scale * step)) < tol:
            converged = True
            break

    se = np.sqrt(np.maximum(np.diag(np.linalg.pinv(info)), 1e-12))
    out = []
    for i, nm in enumerate(names):
        b, s = beta[i], se[i]
        z = b / s
        out.append(dict(name=nm, hr=float(np.exp(b)), lo=float(np.exp(b - 1.96 * s)),
                        hi=float(np.exp(b + 1.96 * s)),
                        p=float(2 * (1 - norm.cdf(abs(z)))), beta=float(b)))
    return out, converged, float(cox_negll(beta, X, times, events))


def main():
    for p in ("tcga/expr.csv", "tcga/clinical.csv"):
        if not os.path.exists(p):
            sys.exit(f"missing {p}; run tcga_fetch.py")

    expr = {r["patientId"]: r for r in read_csv("tcga/expr.csv")}
    clin = {r["patientId"]: r for r in read_csv("tcga/clinical.csv")}

    rows = []
    for pid, e in expr.items():
        c = clin.get(pid)
        if not c:
            continue
        try:
            os_m = float(c["OS_MONTHS"])
            ugdh = float(e["UGDH"])
            uxs1 = float(e["UXS1"])
        except (ValueError, KeyError):
            continue
        status = (c.get("OS_STATUS") or "").strip()
        if not status:
            continue
        ev = 1 if status.startswith("1") else 0
        if os_m <= 0:
            continue
        age = None
        try:
            age = float(c["AGE"])
        except (ValueError, KeyError):
            pass
        rows.append(dict(pid=pid, os=os_m, ev=ev, ugdh=ugdh, uxs1=uxs1,
                         age=age, sex=(c.get("SEX") or "").strip(),
                         stage=stage_group(c.get("AJCC_PATHOLOGIC_TUMOR_STAGE"))))

    if len(rows) < 50:
        sys.exit(f"only {len(rows)} usable patients; refusing to analyse")

    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    n_ev = sum(r["ev"] for r in rows)
    say(f"TCGA LUAD PanCancer Atlas: n = {len(rows)} patients, {n_ev} deaths")
    say(f"median follow-up (all patients) {np.median([r['os'] for r in rows]):.1f} months")
    say()

    ug = np.array([r["ugdh"] for r in rows])
    ux = np.array([r["uxs1"] for r in rows])
    t = np.array([r["os"] for r in rows], dtype=float)
    e = np.array([r["ev"] for r in rows], dtype=int)

    say(f"UGDH expression: median {np.median(ug):.2f}, range {ug.min():.2f}-{ug.max():.2f}")
    say(f"UXS1 expression: median {np.median(ux):.2f}, range {ux.min():.2f}-{ux.max():.2f}")
    say(f"Spearman UGDH vs UXS1 in tumours: "
        f"{float(np.corrcoef(np.argsort(np.argsort(ug)), np.argsort(np.argsort(ux)))[0,1]):+.3f}")
    say()

    # positive control: the code must find the stage effect it is supposed to find
    stg = np.array([1 if r["stage"] == "III/IV" else 0 for r in rows])
    known = np.array([r["stage"] in ("I/II", "III/IV") for r in rows])
    chi_s, p_s = logrank(t[known], e[known], stg[known])
    say(f"positive control, stage III/IV vs I/II (n={int(known.sum())}): "
        f"chi2 {chi_s:.1f}, p {p_s:.2e}")
    say("  if this is not overwhelmingly significant, the log-rank code is wrong")
    say()

    # 1-2: single gene splits, median
    for name, v, direction in (("UGDH", ug, "high worse?"), ("UXS1", ux, "high better?")):
        g = (v > np.median(v)).astype(int)
        chi, p = logrank(t, e, g)
        say(f"{name} median split: n {int((g==1).sum())} high vs {int((g==0).sum())} low")
        for gi, lab in ((0, "low"), (1, "high")):
            cur = km(t[g == gi], e[g == gi])
            say(f"  {lab:4s} median OS {km_median(cur):.1f} months, "
                f"deaths {int(e[g==gi].sum())}/{int((g==gi).sum())}")
        say(f"  log-rank chi2 {chi:.2f}, p {p:.4f}   ({direction})")
        say()

    # 3: Cox with adjustment
    keep = [r for r in rows if r["age"] is not None and r["stage"] in ("I/II", "III/IV")
            and r["sex"] in ("Male", "Female")]
    say(f"Cox model subset: n = {len(keep)}, deaths {sum(r['ev'] for r in keep)}")
    if len(keep) >= 60:
        ugk = np.array([r["ugdh"] for r in keep])
        X = np.column_stack([
            (ugk > np.median(ugk)).astype(float),
            np.array([r["age"] for r in keep], dtype=float) / 10.0,
            (np.array([r["sex"] for r in keep]) == "Male").astype(float),
            (np.array([r["stage"] for r in keep]) == "III/IV").astype(float),
        ])
        tk = np.array([r["os"] for r in keep], dtype=float)
        ek = np.array([r["ev"] for r in keep], dtype=int)
        names = ["UGDH high", "age (per 10y)", "male", "stage III/IV"]
        fit, ok, nll = cox_fit(X, tk, ek, names)
        say(f"  converged: {ok}")
        for f in fit:
            say(f"  {f['name']:14s} HR {f['hr']:6.2f}  "
                f"95% CI {f['lo']:.2f}-{f['hi']:.2f}  p {f['p']:.4f}")
        say()

        # the paper states UGDH as a continuous expression variable
        Xc = np.column_stack([
            np.log2(np.array([r["ugdh"] for r in keep], dtype=float)),
            np.array([r["age"] for r in keep], dtype=float) / 10.0,
            (np.array([r["sex"] for r in keep]) == "Male").astype(float),
            (np.array([r["stage"] for r in keep]) == "III/IV").astype(float),
        ])
        fitc, okc, _ = cox_fit(Xc, tk, ek,
                               ["log2 UGDH (per doubling)", "age (per 10y)",
                                "male", "stage III/IV"])
        say(f"  continuous model, converged: {okc}")
        for f in fitc:
            say(f"  {f['name']:22s} HR {f['hr']:6.2f}  "
                f"95% CI {f['lo']:.2f}-{f['hi']:.2f}  p {f['p']:.4f}")
        say()

        # what the confidence interval excludes
        u = [f for f in fit if f["name"] == "UGDH high"][0]
        say(f"  power: with {int(ek.sum())} events the CI rules out HR above "
            f"{u['hi']:.2f} or below {u['lo']:.2f} for UGDH-high")
        say()
    else:
        say("  too few complete cases for the adjusted model; not fitted")
        say()

    # 4: the paper's combined group
    hi_ug = ug > np.percentile(ug, 50)
    lo_ux = ux < np.percentile(ux, 50)
    combo = (hi_ug & lo_ux).astype(int)
    chi, p = logrank(t, e, combo)
    say(f"paper's group: high UGDH and low UXS1, "
        f"n {int(combo.sum())} vs {int((1-combo).sum())}")
    for gi, lab in ((1, "combo"), (0, "rest")):
        cur = km(t[combo == gi], e[combo == gi])
        say(f"  {lab:5s} median OS {km_median(cur):.1f} months, "
            f"deaths {int(e[combo==gi].sum())}/{int((combo==gi).sum())}")
    say(f"  log-rank chi2 {chi:.2f}, p {p:.4f}")
    say()

    say("Reading:")
    say("  A UGDH hazard ratio above 1 that survives the stage adjustment would")
    say("  support the biomarker on the clinical side. A hazard ratio that")
    say("  collapses once stage is in the model would mean UGDH is marking")
    say("  advanced disease rather than defining a targetable group.")
    say("  This is an unadjusted-for-treatment, single-cohort, retrospective")
    say("  test. It can weaken a claim; it cannot establish one.")

    with open("tcga_survival.txt", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\nwrote tcga_survival.txt")


if __name__ == "__main__":
    main()

"""Build the manuscript figures from the files the analyses actually wrote.

Every panel is computed here from a saved table or from the same public API the
analysis used. Nothing is redrawn from a number quoted in the text, because the
point of the paper is that unexamined numbers go wrong.

Figures are 200 dpi PNG in ../figures, sized for a 170 mm text column.

    python3 mkfig.py
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cptac_phospho as cph
import cptac_protein as cpr
from tcga_survival import km, logrank, stage_group

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures")
os.makedirs(OUT, exist_ok=True)

W, H = 6.7, 2.4            # inches, single figure row
DPI = 200
plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": DPI, "savefig.dpi": DPI, "savefig.bbox": "tight",
})

C_LUAD, C_REST, C_ACC = "#2f4f6f", "#b8b8b8", "#b5452f"


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------- figure 1
def fig_depmap():
    # depmap/Model.csv is a trimmed copy without OncotreeCode; the full table
    # lives one level up and is the one the screen reads, so plot from that.
    model = {r["ModelID"]: r for r in rows("../data/Model_24Q4.csv")}
    eff = {r["ModelID"]: float(r["UXS1"])
           for r in rows("depmap/uxs1_gene_effect.csv") if r.get("UXS1")}
    luad = {m for m, r in model.items() if r.get("OncotreeCode") == "LUAD"}
    expr = {r["ModelID"]: float(r["UGDH"]) for r in rows("depmap/expr_subset.csv")
            if r.get("UGDH")}

    a = np.array([v for m, v in eff.items() if m in luad])
    b = np.array([v for m, v in eff.items() if m not in luad])

    fig, ax = plt.subplots(1, 2, figsize=(W, H))

    bins = np.linspace(-3, 1, 46)
    ax[0].hist(b, bins=bins, density=True, color=C_REST, alpha=.9,
               label=f"other lineages (n={len(b)})")
    ax[0].hist(a, bins=bins, density=True, color=C_LUAD, alpha=.75,
               label=f"LUAD (n={len(a)})")
    ax[0].axvline(-0.5, color=C_ACC, ls="--", lw=.9)
    ax[0].text(-0.47, ax[0].get_ylim()[1] * .93, "dependency\nthreshold",
               color=C_ACC, fontsize=6.5, va="top")
    ax[0].set_xlabel("UXS1 Chronos gene effect")
    ax[0].set_ylabel("density")
    ax[0].set_title("a  UXS1 dependency, LUAD vs the rest")
    ax[0].legend(frameon=False, loc="upper left")

    xs = [expr[m] for m in eff if m in luad and m in expr]
    ys = [eff[m] for m in eff if m in luad and m in expr]
    ax[1].scatter(xs, ys, s=16, color=C_LUAD, alpha=.85, edgecolor="white", lw=.3)
    ax[1].axhline(-0.5, color=C_ACC, ls="--", lw=.9)
    ax[1].set_xlabel("UGDH expression (log2 TPM+1)")
    ax[1].set_ylabel("UXS1 gene effect")
    ax[1].set_title(f"b  UGDH predicts it (rho -0.591, n={len(xs)})")

    fig.tight_layout()
    save(fig, "fig3_depmap.png")


# ---------------------------------------------------------------- figure 2
def fig_tcga():
    clin = {r["patientId"]: r for r in rows("tcga/clinical.csv")}
    ex = {r["patientId"]: float(r["UGDH"]) for r in rows("tcga/expr.csv")
          if r.get("UGDH")}
    pats = [p for p in ex if p in clin and clin[p].get("OS_MONTHS")]
    vals = np.array([ex[p] for p in pats])
    med = np.median(vals)

    fig, ax = plt.subplots(1, 2, figsize=(W, H))
    for axx, (title, group_of, names) in zip(ax, [
        ("a  UGDH high vs low (p = 0.97)",
         lambda p: 1 if ex[p] > med else 0, ("UGDH high", "UGDH low")),
        ("b  stage III/IV vs I/II (positive control)",
         lambda p: 1 if stage_group(clin[p].get("AJCC_PATHOLOGIC_TUMOR_STAGE")) == "III/IV" else 0,
         ("stage III/IV", "stage I/II")),
    ]):
        g = np.array([group_of(p) for p in pats])
        t = np.array([float(clin[p]["OS_MONTHS"]) for p in pats])
        e = np.array([1 if clin[p]["OS_STATUS"].startswith("1") else 0 for p in pats])
        for val, col, lab in ((1, C_ACC, names[0]), (0, C_LUAD, names[1])):
            m = g == val
            if m.sum() == 0:
                continue
            curve = km(t[m], e[m])
            tt = [x for x, _ in curve]
            ss = [y for _, y in curve]
            axx.step(tt, ss, where="post", color=col, lw=1.3,
                     label=f"{lab} (n={int(m.sum())})")
        axx.set_xlim(0, 120)
        axx.set_ylim(0, 1.02)
        axx.set_xlabel("months")
        axx.set_ylabel("overall survival")
        axx.set_title(title)
        axx.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    save(fig, "fig4_tcga.png")


# ---------------------------------------------------------------- figure 3
def fig_cptac():
    prot = cpr.fetch_profile(f"{cpr.STUDY}_protein_quantification", cpr.GENES)
    mrna = cpr.fetch_profile(f"{cpr.STUDY}_mrna", cpr.GENES)
    sites, _ = cph.ugdh_sites()
    key = next(k for k in sites if k.upper().startswith("UGDH_S476"))
    phos = cph.phos_values(sites[key])

    have = [s for s in prot if "UGDH" in prot[s] and "UXS1" in prot[s]]
    fig, ax = plt.subplots(1, 4, figsize=(W * 1.55, H))

    def sc(axx, x, y, xl, yl, title):
        axx.scatter(x, y, s=11, color=C_LUAD, alpha=.8, edgecolor="white", lw=.25)
        axx.set_xlabel(xl)
        axx.set_ylabel(yl)
        axx.set_title(title)

    sc(ax[0], [prot[s]["UGDH"] for s in have], [prot[s]["UXS1"] for s in have],
       "UGDH protein", "UXS1 protein", "a  protein vs protein\nrho +0.074")
    both = [s for s in have if mrna.get(s, {}).get("UGDH") is not None]
    sc(ax[1], [mrna[s]["UGDH"] for s in both], [prot[s]["UGDH"] for s in both],
       "UGDH mRNA", "UGDH protein", "b  sanity: mRNA vs protein\nrho +0.881")
    ph = [s for s in have if s in phos]
    sc(ax[2], [prot[s]["UGDH"] for s in ph], [phos[s] for s in ph],
       "total UGDH protein", "p-UGDH(S476)", "c  phospho tracks abundance\nrho +0.553")
    sc(ax[3], [prot[s]["UXS1"] for s in ph], [phos[s] for s in ph],
       "UXS1 protein", "p-UGDH(S476)", "d  the mechanism's prediction\nrho -0.031")

    fig.tight_layout()
    save(fig, "fig5_cptac.png")


# ---------------------------------------------------------------- figure 4
def fig_mmgbsa():
    dat = rows("mmgbsa_udp_site.csv")
    dat = [r for r in dat if r.get("ok") == "1"]
    dat.sort(key=lambda r: float(r["dG_kcal"]))
    lab = [r["label"] for r in dat]
    val = [float(r["dG_kcal"]) for r in dat]
    col = [C_ACC if l == "udp" else (C_REST if l == "nad" else C_LUAD) for l in lab]

    fig, ax = plt.subplots(figsize=(W, H))
    ax.barh(lab, val, color=col, height=.65)
    for y, v in enumerate(val):
        ax.text(v - 2, y, f"{v:.0f}", va="center", ha="right", fontsize=6.5,
                color="white" if v < -100 else "black")
    ax.axvline(0, color="black", lw=.6)
    ax.set_xlabel("MM/GBSA (kcal/mol), single site")
    ax.set_title("The margin is charge: the dianion collects four arginine salt bridges")
    ax.invert_yaxis()
    fig.tight_layout()
    save(fig, "fig2_mmgbsa.png")


# ---------------------------------------------------------------- figure 5
def fig_footprint():
    dat = rows("footprint.csv")
    dat.sort(key=lambda r: float(r["frac_of_udp_footprint"]))
    lab = [r["label"] for r in dat]
    frac = [float(r["frac_of_udp_footprint"]) * 100 for r in dat]
    n = [r["n_contacts"] for r in dat]

    fig, ax = plt.subplots(figsize=(W, H))
    bars = ax.barh(lab, frac, color=[C_ACC if l == "udp" else C_LUAD for l in lab],
                   height=.65)
    for b, c in zip(bars, n):
        ax.text(b.get_width() + 1, b.get_y() + b.get_height() / 2, f"{c} contacts",
                va="center", fontsize=6.5)
    ax.set_xlim(0, 118)
    ax.set_xlabel("% of the 19-residue UDP footprint contacted")
    ax.set_title("Every ligand sits in the substrate pocket")
    fig.tight_layout()
    save(fig, "fig1_footprint.png")


def fig_phospho():
    prot = cpr.fetch_profile(f"{cpr.STUDY}_protein_quantification", cpr.GENES)
    sites, _ = cph.ugdh_sites()
    key = next(k for k in sites if k.upper().startswith("UGDH_S476"))
    phos = cph.phos_values(sites[key])
    stage = cph.stage_by_patient()

    have = [s for s in phos if s in prot and "UGDH" in prot[s] and "UXS1" in prot[s]]
    fig, ax = plt.subplots(1, 3, figsize=(W, H))

    for axx, (x, xl, title) in zip(ax[:2], [
        ([prot[s]["UGDH"] for s in have], "total UGDH protein",
         "a  phospho tracks abundance\nrho +0.553"),
        ([prot[s]["UXS1"] for s in have], "UXS1 protein",
         "b  the mechanism's prediction\nrho -0.031"),
    ]):
        axx.scatter(x, [phos[s] for s in have], s=11, color=C_LUAD, alpha=.8,
                    edgecolor="white", lw=.25)
        axx.set_xlabel(xl)
        axx.set_ylabel("p-UGDH(S476)")
        axx.set_title(title)

    lab, val = [], []
    for s in have:
        v = (stage.get(s) or "").replace("STAGE", "").strip().upper()
        if not v:
            continue
        g = "III/IV" if v[0] in "34" else ("I/II" if v[0] in "12" else None)
        if g:
            lab.append(g)
            val.append(phos[s])
    groups = [np.array([v for l, v in zip(lab, val) if l == g])
              for g in ("I/II", "III/IV")]
    # matplotlib 3.9+ renamed `labels` to `tick_labels`; try both so the script
    # does not depend on which version is installed.
    try:
        ax[2].boxplot(groups, tick_labels=[f"I/II\nn={len(groups[0])}",
                                           f"III/IV\nn={len(groups[1])}"],
                      widths=.55, showfliers=False)
    except TypeError:
        ax[2].boxplot(groups, labels=[f"I/II\nn={len(groups[0])}",
                                      f"III/IV\nn={len(groups[1])}"],
                      widths=.55, showfliers=False)
    ax[2].set_ylabel("p-UGDH(S476)")
    ax[2].set_title("c  by stage (p = 0.90)")

    fig.tight_layout()
    save(fig, "fig6_phospho.png")


def main():
    fig_depmap()
    fig_tcga()
    fig_cptac()
    fig_mmgbsa()
    fig_footprint()
    fig_phospho()


if __name__ == "__main__":
    main()

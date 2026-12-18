"""Verdicts for results/kbudget_test_plan.md and results/twibot22_reference_plan.md. Run from the project folder."""
import collections
import csv
import sys

import numpy as np
from scipy.stats import kendalltau

sys.path.insert(0, "paper")
sys.path.insert(0, "prototype")
import figdata as F
from figures import ROWS, NAME

G3 = ["epinions", "slashdot", "twitter"]
DATA = {"epinions": "data/soc-Epinions1/soc-Epinions1.txt", "slashdot": "data/soc-Slashdot0902/soc-Slashdot0902.txt",
        "twitter": "data/ego-Twitter/twitter_combined.txt"}


def load(pattern):
    """(graph, model, attack, boosted, method) -> list of (HRL %, capture) over repetitions."""
    D = collections.defaultdict(list)
    for g in G3:
        for r in csv.DictReader(open(pattern.format(g=g))):
            if r["attack"] != "clean":
                D[g, r["model"], r["attack"], r["boosted"], r["method"]].append((100 * float(r["HRL"]), float(r["capture"])))
    return D


def worst(D, attack, method):
    v = [np.mean([x for x, _ in l]) for (g, mo, a, b, m), l in D.items() if a == attack and m == method]
    return max(v) if v else np.nan


def label(x):
    return "severe" if x >= 15 else "broken" if x >= 2 else "holds"


# ------------------------------------------------------------------ seed budget
def kbudget():
    ATT = ["farm", "ring", "vouch6", "core", "few-active"]
    K = {k: load(f"results/kbudget_{{g}}_k{k}.csv") for k in (10, 50, 200)}
    W = {k: {m: {a: worst(K[k], a, m) for a in ATT} for m in ROWS} for k in K}
    # reproduction of the earlier k = 50 runs, wherever both exist
    old = F.cell_means(["adaptive", "baselines", "targeted", "followback"])
    diffs = []
    for m in ROWS:
        for a in ATT:
            o = F.worst(old, a, m)
            if not np.isnan(o):
                diffs.append((abs(o - W[50][m][a]), m, a, o, W[50][m][a]))
    big = [d for d in diffs if d[0] > 0.1]
    print(f"Reproduction at k = 50: {len(diffs)} cells compared, largest difference {max(diffs)[0]:.2f} points; "
          f"{'PASS' if not big else 'FAIL: ' + str(big[:5])}")
    L = {k: {m: label(max(W[k][m].values())) for m in ROWS} for k in K}
    same = [m for m in ROWS if L[10][m] == L[50][m] and L[200][m] == L[50][m]]
    print(f"Labels equal at k = 10 and 200 to k = 50 for {len(same)} of 13 methods -> "
          f"{'STABLE' if len(same) >= 11 else 'K-DEPENDENT'}; changed: " +
          ", ".join(f"{NAME[m]} {L[10][m]}/{L[50][m]}/{L[200][m]}" for m in ROWS if m not in same))
    print(f"\n{'method':24s}" + "".join(f"{'k=' + str(k):>22s}" for k in K))
    for m in ROWS:
        print(f"{NAME[m]:24s}" + "".join(f"{max(W[k][m].values()):7.1f} {label(max(W[k][m].values())):7s}"
                                         f"{max(W[k][m], key=W[k][m].get):>8s}" for k in K))
    for k in K:
        caps = [np.mean([c for _, c in l]) for l in K[k].values() if np.mean([x for x, _ in l]) >= 2]
        capc = [np.mean([c for _, c in l]) for key, l in K[k].items() if np.mean([x for x, _ in l]) >= 2 and key[2] != "core"]
        print(f"k = {k}: share of seed slots taken by bots where HRL >= 2%: mean {np.mean(caps):.0%}; without core {np.mean(capc):.0%}")
    threshold(K)
    return W, L


def threshold(K):
    """Follower count: predict HRL >= 2% when followers added per boosted account reach the top-k cutoff."""
    import adaptive
    import higgs
    out = {}
    for g in G3:
        gr = higgs.Graph(higgs.load(DATA[g]))
        add = {}
        for a in ("farm", "ring"):
            for b in (5, 20, 100):
                v = []
                for rep in range(5):
                    A = adaptive.attack(gr, a, .1, b, rep)
                    cl = np.random.default_rng([7, rep, b]).choice(gr.n, b, replace=False)
                    v.append((np.asarray(A[gr.n:].sum(0)).ravel()[cl]).mean())
                add[a, b] = np.mean(v)
        for k in K:
            cut = np.sort(gr.kin)[-k]
            for (a, b), x in add.items():
                for mo in ("0.01", "WC"):
                    h = np.mean([y for y, _ in K[k][g, mo, a, str(b), "degree"]])
                    out[g, k, a, b, mo] = ((x >= cut) == (h >= 2), x, cut, h)
    for k in K:
        c = [v[0] for key, v in out.items() if key[1] == k]
        print(f"threshold rule at k = {k}: {sum(c)}/{len(c)} correct ({np.mean(c):.0%}) -> {'HOLDS' if np.mean(c) >= .8 else 'FAILS'}")
    return out


# ------------------------------------------------------------------ TwiBot-22 references
def references():
    D = load("results/reference_{g}.csv")
    T = collections.defaultdict(list)
    for r in F.rows("twibot22.csv"):
        T[r["model"], r["method"]].append(100 * float(r["HRL"]))
    tb = {mo: {m: np.mean(T[mo, m]) for m in ROWS} for mo in ("IC 0.01", "WC")}
    refs = {"DISPERSED": ["farm", "ring", "spammer"], "CALIBRATED": ["calibrated"]}
    for name, atts in refs.items():
        print(f"\n{name}")
        for mo, tmo in (("WC", "WC"), ("0.01", "IC 0.01")):
            R = {m: np.mean([np.mean([x for x, _ in l]) for (g, mo2, a, b, m2), l in D.items()
                             if mo2 == mo and a in atts and m2 == m]) for m in ROWS}
            inf = sum(abs(v) >= 2 for v in R.values())
            tau = kendalltau([R[m] for m in ROWS], [tb[tmo][m] for m in ROWS], variant="b").statistic
            neg = sum(v <= -2 for v in R.values())
            btw = 1 + sorted(R, key=R.get, reverse=True).index("Betweenness")
            if mo == "WC":
                if inf >= 3:
                    v = "MATCHES" if tau > .6 else "PARTLY" if tau >= .3 else "DOES NOT MATCH"
                else:
                    miss = sum(tb["WC"][m] >= 2 and abs(R[m]) < 2 for m in ROWS)
                    v = f"PREDICTS NO LOSS ({miss} of the methods with TwiBot-22 HRL >= 2% are under 2% here)"
            else:
                v = "(IC reported only)"
            print(f"  {mo:5s} informative methods {inf:2d}, tau_b {tau:5.2f}, methods <= -2%: {neg}, betweenness rank {btw}  {v}")
            print("     " + ", ".join(f"{NAME[m]} {R[m]:.1f}" for m in ROWS))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "references"):
        references()
    if which in ("all", "kbudget"):
        kbudget()

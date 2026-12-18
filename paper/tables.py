"""Numbers in the paper's tables. Run from the repository root: python paper/tables.py [graphs|budget|twibot|all]

  graphs  Table 1: users, edges and reciprocity of the graphs as used (self-loops and duplicate edges removed).
          Needs the data in data/ (see data/README.md); TwiBot-22 needs the converted edge list.
  budget  Table 3: worst mean human-reach loss at k = 10, 50 and 200 (results/kbudget_*.csv).
  twibot  Table 5: TwiBot-22 per method and the three synthetic references (results/twibot22.csv, reference_*.csv).
Tables 2 and 4 contain no computed values beyond those reported in the plan files and logs under results/.
"""
import collections
import os
import sys

import numpy as np
from scipy.stats import kendalltau

sys.path.insert(0, "paper")
sys.path.insert(0, "prototype")
import figdata as F
from figures import ROWS, NAME

GRAPHS = {"email-Eu-core": "data/email-Eu-core/email-Eu-core.txt",
          "soc-Epinions1": "data/soc-Epinions1/soc-Epinions1.txt",
          "Slashdot": "data/soc-Slashdot0902/soc-Slashdot0902.txt",
          "ego-Twitter": "data/ego-Twitter/twitter_combined.txt",
          "Higgs-Twitter": "data/higgs-twitter/higgs-social_network.edgelist"}


def graphs():
    import higgs
    print(f"{'graph':16s} {'users':>10s} {'edges':>12s} {'reciprocity':>12s}")
    for name, path in GRAPHS.items():
        if not os.path.exists(path):
            print(f"{name:16s} missing: {path}")
            continue
        A = higgs.load(path).tocsr()
        print(f"{name:16s} {A.shape[0]:>10,d} {A.nnz:>12,d} {100 * A.multiply(A.T).nnz / A.nnz:>11.0f}%")
    path = "data/TwiBot-22/converted/edges.txt"
    if os.path.exists(path):
        E = np.loadtxt(path, dtype=np.int64)
        u, inv = np.unique(E.ravel(), return_inverse=True)
        E = inv.reshape(-1, 2)
        E = E[E[:, 0] != E[:, 1]]
        key = np.unique(E[:, 0] * len(u) + E[:, 1])
        rev = (key % len(u)) * len(u) + key // len(u)
        print(f"{'TwiBot-22':16s} {1_000_000:>10,d} {len(key):>12,d} {100 * np.isin(rev, key).mean():>11.0f}%"
              f"   ({len(u):,d} users with a follow edge)")
    else:
        print(f"{'TwiBot-22':16s} missing: {path} (run prototype/twibot22_convert.py)")


def budget():
    import revision_analysis as R
    try:
        R.kbudget()
    except FileNotFoundError as e:
        print(f"\n(the follower-threshold check needs the graphs: {e}; run python data/get_data.py)")


def twibot():
    import revision_analysis as R
    import twibot22 as T
    D, C = collections.defaultdict(list), collections.defaultdict(list)
    for r in F.rows("twibot22.csv"):
        D[r["model"], r["method"]].append(100 * float(r["HRL"]))
        C[r["model"], r["method"]].append(float(r["clean_reach"]))
    best = max(np.mean(C["WC", m]) for m in ROWS)
    conc = T.reference()
    ref = R.load("results/reference_{g}.csv")

    def mean_ref(attacks, m):
        return np.mean([np.mean([x for x, _ in l]) for (g, mo, a, b, m2), l in ref.items()
                        if mo == "WC" and a in attacks and m2 == m])

    cols = {"conc": {m: conc["WC", m][0] for m in ROWS},
            "disp": {m: mean_ref(["farm", "ring", "spammer"], m) for m in ROWS},
            "calib": {m: mean_ref(["calibrated"], m) for m in ROWS}}
    print(f"{'method':24s} {'WC':>6s} {'IC':>6s} {'scaled':>7s} {'reach':>6s} {'conc.':>6s} {'disp.':>6s} {'calib.':>7s}")
    for m in ROWS:
        wc, cr = np.mean(D["WC", m]), 100 * np.mean(C["WC", m]) / best
        print(f"{NAME[m]:24s} {wc:6.1f} {np.mean(D['IC 0.01', m]):6.1f} {wc * cr / 100:7.1f} {cr:6.0f} "
              f"{cols['conc'][m]:6.1f} {cols['disp'][m]:6.1f} {cols['calib'][m]:7.1f}")
    tb = [np.mean(D["WC", m]) for m in ROWS]
    print("tau_b with TwiBot-22 (WC): " + ", ".join(
        f"{k} {kendalltau([v[m] for m in ROWS], tb, variant='b').statistic:.2f}" for k, v in cols.items()))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, f in (("graphs", graphs), ("budget", budget), ("twibot", twibot)):
        if which in (name, "all"):
            print(f"\n=== {name}")
            f()

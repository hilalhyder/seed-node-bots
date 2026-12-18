"""Uncertainty for the synthetic results (review response). Run from the project folder: python paper/stats.py
Uses only existing results/*.csv; no new simulation."""
import collections
import sys

import numpy as np
from scipy import stats as st

sys.path.insert(0, "paper")
import figdata as F
from figures import ROWS, COLS, NAME, heat_matrix

T4 = st.t.ppf(0.975, 4)                                        # 5 repetitions


def per_rep():
    """(graph, model, attack, boosted, method) -> array of HRL (%) per repetition, at 10% bots."""
    D = collections.defaultdict(dict)
    for src in ["adaptive", "baselines", "targeted", "followback"]:
        for g in F.G3:
            for r in F.rows(f"{src}_{g}.csv"):
                if r["attack"] == "clean" or r.get("rate") != "0.1":
                    continue
                D[g, r["model"], r["attack"], r["boosted"], r["method"]][int(r["rep"])] = 100 * F.hrl(r)
    for g in F.G3:
        for r in F.rows(f"betweenness_{g}.csv"):
            if r["attack"] != "clean":
                D[g, r["model"], r["attack"], r["boosted"], "Betweenness"][int(r["rep"])] = 100 * float(r["HRL"])
    K = collections.defaultdict(dict)                          # cells first run in the k = 50 rerun (kbudget plan)
    for g in F.G3:
        for r in F.rows(f"kbudget_{g}_k50.csv"):
            if r["attack"] != "clean":
                K[g, r["model"], r["attack"], r["boosted"], r["method"]][int(r["rep"])] = 100 * float(r["HRL"])
    for k, v in K.items():
        if k not in D and k[4] in ("VoteRank", "Degree Discount", "Greedy") and k[2] in ("core", "few-active"):
            D[k] = v
    return {k: np.array([v[i] for i in sorted(v)]) for k, v in D.items()}


def cell_stats(P, attack, method):
    keys = [k for k in P if k[2] == attack and k[4] == method]
    if attack == "small":
        keys = [k for k in P if k[2] in ("few", "few-active") and k[4] == method]
    if not keys:
        return None
    worst = max(keys, key=lambda k: P[k].mean())
    x = P[worst]
    se = x.std(ddof=1) / np.sqrt(len(x))
    pick = max(keys, key=lambda k: P[k][:3].mean())                 # chosen on reps 0-2
    return dict(mean=x.mean(), se=se, lo=x.mean() - T4 * se, held=P[pick][3:].mean(), where=worst, n=len(x))


def labels(S, use):
    out = {}
    for m in ROWS:
        v = [S[m, a][use] for a, _ in COLS if (m, a) in S and a not in ("farm+back10", "ring+back10")]
        out[m] = "severe" if max(v) >= 15 else "broken" if max(v) >= 2 else "holds"
    return out


def greedy_floor():
    """No-bot control: greedy's clean seed sets differ between repetitions; its reference is their mean."""
    res = []
    for g in F.G3:
        for mo in ("0.01", "WC"):
            x = np.array([float(r["reach"]) for r in F.rows(f"baselines_{g}.csv")
                          if r["attack"] == "clean" and r["method"] == "Greedy" and r["model"] == mo])
            res.append(100 * np.abs(1 - x / x.mean()).max())
    return max(res)


if __name__ == "__main__":
    P = per_rep()
    S = {(m, a): cell_stats(P, a, m) for m in ROWS for a, _ in COLS}
    S = {k: v for k, v in S.items() if v}
    print("Largest standard error of a worst cell: %.1f points; median %.1f" %
          (max(v["se"] for v in S.values()), np.median([v["se"] for v in S.values()])))
    for use in ("mean", "lo", "held"):
        L = labels(S, use)
        c = collections.Counter(L.values())
        print(f"labels from {use:4s}: severe {c['severe']}, broken (not severe) {c['broken']}, holds {c['holds']}  "
              + ", ".join(f"{NAME[m]}={L[m]}" for m in ROWS if L[m] != labels(S, 'mean')[m]))
    print("\nMethods near the 15% line (mean, SE, lower bound, held-out):")
    for m in ROWS:
        a = max((a for a, _ in COLS if (m, a) in S and a not in ("farm+back10", "ring+back10")), key=lambda a: S[m, a]["mean"])
        v = S[m, a]
        print(f"  {NAME[m]:24s} {a:12s} {v['mean']:5.1f} +- {v['se']:.1f}  lo {v['lo']:5.1f}  held {v['held']:5.1f}  at {v['where'][:4]}")
    print(f"\nGreedy no-bot control: largest |loss| of one repetition's clean seeds against their mean: {greedy_floor():.1f}%")
    print("Betweenness and TrustRank: at zero bots the clean and 'contaminated' draws are the same, so the loss is 0 by "
          "construction; every other method is deterministic and shares simulations (common random numbers): 0.")
    print("\nFollower count, 15.5% cells:", sorted({str(S['degree', a]['where'][:4]) for a, _ in COLS if ('degree', a) in S and abs(S['degree', a]['mean'] - 15.5) < 0.05}))
    print("Degree Discount, 15.4% cells:", sorted({str(S['Degree Discount', a]['where'][:4]) for a, _ in COLS if ('Degree Discount', a) in S and abs(S['Degree Discount', a]['mean'] - 15.4) < 0.05}))

"""Worst mean loss per method at realistic settings, from the saved IC/WC results (reference for lt.py).
Run: python -I lt_ref.py   (from the project folder)
Realistic, as in followback_test_plan.md: attacks with no follow-backs (farm, ring, +pop10, vouching, core), plus
churn@3, ring+back@3, few and few-active. Left out: '+back10' and targeted.py's churn, churn-low and verified (30%),
follow-back rates of 13% and 20%, and verified@f (public list, reported apart). Removal runs contribute only their no-detector rows. Greedy is left out (model-specific seeds).
"""
import csv
import sys
from collections import defaultdict
from statistics import mean

G = ("epinions", "slashdot", "twitter")
UPPER = {"churn", "churn-low", "verified"}


def realistic(src, attack):
    if attack == "clean" or "+back10" in attack or (src == "targeted" and attack in UPPER):
        return False
    return "@" not in attack or attack in ("churn@3", "ring+back@3")


def rows(models=("0.01", "WC")):
    for g in G:
        for src in ("baselines", "targeted", "followback", "betweenness", "removal", "removal_hard", "removal_random"):
            for r in csv.DictReader(open(f"results/{src}_{g}.csv")):
                if r["model"] not in models or not realistic(src, r["attack"]):
                    continue
                if src.startswith("removal") and (r["caught"], r["wrong"]) != ("0", "0"):
                    continue
                m = "Betweenness" if src == "betweenness" else r["method"]
                if m == "Greedy":
                    continue
                h = float(r.get("HRL") or r["HRL_or_clean_share"])
                yield g, r["model"], src, r["attack"], r.get("rate", "0.1"), r["boosted"], m, int(r["rep"]), 100 * h


def worst(it):
    D = defaultdict(list)
    for *k, rep, h in it:
        D[tuple(k)].append(h)
    W = {}
    for k, v in D.items():
        m = k[-1]
        if m not in W or mean(v) > W[m][0]:
            W[m] = (mean(v), k)
    return W


if __name__ == "__main__":
    W = worst(rows())
    for m, (v, k) in sorted(W.items(), key=lambda x: -x[1][0]):
        print(f"{m:18} {v:6.1f}  {'severe' if v >= 15 else 'broken' if v >= 2 else 'not broken'}  {k[:-1]}")

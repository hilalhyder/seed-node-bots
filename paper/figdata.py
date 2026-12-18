"""Aggregates used by the paper's figures. Means over repetitions; worst = max over graphs, models, boosted counts."""
import csv, collections
import numpy as np
R = "results/"
G3 = {"epinions": "soc-Epinions1", "slashdot": "Slashdot", "twitter": "ego-Twitter"}

def rows(f):
    return list(csv.DictReader(open(R + f)))

def hrl(r):
    return float(r.get("HRL") or r.get("HRL_or_clean_share") or r.get("loss"))

def cell_means(files, rate="0.1"):
    """(graph, model, attack, boosted, method) -> mean HRL (%) over reps."""
    D = collections.defaultdict(list)
    for src in files:
        for g in G3:
            for r in rows(f"{src}_{g}.csv"):
                if r["attack"] == "clean" or r.get("rate", rate) != rate:
                    continue
                D[g, r["model"], r["attack"], r["boosted"], r["method"]].append(100 * hrl(r))
    return {k: np.mean(v) for k, v in D.items()}

def worst(M, attack, method):
    v = [x for (g, mo, a, b, m), x in M.items() if a == attack and m == method]
    return max(v) if v else np.nan

if __name__ == "__main__":
    M = cell_means(["adaptive", "baselines", "targeted", "followback"])
    for a, m in [("vouch6", "trusted PageRank"), ("core", "k-shell"), ("few", "LeaderRank"), ("few", "TrustRank"),
                 ("ring+back10", "SDC"), ("ring", "VoteRank"), ("farm", "Greedy"), ("churn@3", "PageRank")]:
        print(a, m, round(worst(M, a, m), 1))
    print(sorted({k[2] for k in M}))

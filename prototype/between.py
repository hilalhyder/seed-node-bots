"""Betweenness at realistic follow-back settings (rules: results/betweenness_test_plan.md).
Run:  python -I between.py <edge list> <out csv> <reps> <samples>
"""
import csv
import os
import pickle
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import followback
import higgs
import hrl
import numpy as np
import targeted
from baselines import betweenness

KINDS = ["ring+back@3", "few", "few-active", "churn@3", "core"]


def pick(A, n, rep):
    """Top 50 by estimated betweenness; nodes >= n are bots. Sources as in baselines.all_seeds."""
    N, At, kin = A.shape[0], A.T.tocsr(), higgs.vec(A.sum(0)).astype(float)
    s = np.random.default_rng([13]).choice(n, 100, replace=False)
    if N > n:
        s = np.r_[s, np.random.default_rng([12, rep]).choice(np.arange(n, N), max(1, round(100 * (N - n) / n)), replace=False)]
    return np.lexsort((-kin, -betweenness(A, At, s)))[:higgs.K]


def main():
    t0 = time.time()
    g = higgs.Graph(higgs.load(sys.argv[1]))
    out, reps, samples = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    top, save = int(hrl.coreness(g.A).max()), out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def keep(key, make):
        if key not in done:
            done[key] = make()
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        return done[key]
    fs = lambda x: frozenset(x[x < g.n].tolist())
    build = lambda a, b, r: targeted.attack(g, a, .1, b, r, top) if a == "core" else followback.attack(g, a, .1, b, r)
    clean, rec = fs(keep("clean", lambda: pick(g.A, g.n, 0))), []
    print(f"[{time.time() - t0:.0f}s] {g.n} nodes, clean seeds ready", flush=True)
    for a in KINDS:
        for b in (5, 20, 100):
            for r in range(reps):
                x = keep((a, b, r), lambda: pick(build(a, b, r), g.n, r))
                rec.append([a, b, r, (x >= g.n).mean(), fs(x)])
            print(f"[{time.time() - t0:.0f}s] seeds done {a} {b}", flush=True)
    sets, rows = list({clean, *(r[4] for r in rec)}), []
    for model in (0.01, "WC"):
        sig = dict(zip(sets, higgs.spreads(g.A, sets, model, samples, 99)))
        print(f"\n[{time.time() - t0:.0f}s] {model}, clean reach {sig[clean]:.1f}", flush=True)
        rows.append([model, "clean", 0, 0, 0, sig[clean], 0])
        for i in range(0, len(rec), reps):
            q = rec[i:i + reps]
            h = [1 - sig[r[4]] / sig[clean] for r in q]
            rows += [[model, *r[:4], sig[r[4]], x] for r, x in zip(q, h)]
            print(f"{q[0][0]:12} ->{q[0][1]:<4} loss {np.mean(h):6.1%} (sd {np.std(h, ddof=1):.1%})  bot seats {np.mean([r[3] for r in q]):.0%}", flush=True)
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "attack", "boosted", "rep", "capture", "reach", "HRL"]] + rows)
    print("finished", round(time.time() - t0))


if __name__ == "__main__":
    main()

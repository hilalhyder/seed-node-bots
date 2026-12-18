"""Remove suspected bots with a simulated detector, then choose seeds (rules: results/removal_test_plan.md).
Run:  python -I removal.py <edge list> <out csv> <reps> <samples>
"""
import csv
import os
import pickle
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive
import followback
import higgs
import hrl
import numpy as np
import targeted
from targeted import M, seeds, verified

DET = [(0, 0), (50, 1), (50, 5), (80, 1), (90, 1), (95, 1), (95, 5)]
ATT = [(a, b) for a in ("farm", "ring", "vouch6", "few-active", "core") for b in (5, 20)] + [("ring", 100)]


def build(g, a, b, r, top):
    if a == "core":
        return targeted.attack(g, a, .1, b, r, top)
    return followback.attack(g, a, .1, b, r) if a == "few-active" else adaptive.attack(g, a, .1, b, r)


def keepers(g, N, det, rep):
    """Ids left after removal. Prefixes of fixed random orders, so stronger detectors remove a superset."""
    n, (catch, wrong) = g.n, det
    gen = np.random.default_rng([51, rep]).permutation(np.setdiff1d(np.arange(n), verified(g, rep)))
    bots = n + np.random.default_rng([52, rep]).permutation(N - n)
    gone = np.r_[gen[:round(wrong / 100 * n)], bots[:round(catch / 100 * (N - n))]]
    return np.setdiff1d(np.arange(N), gone)


def choose(g, A, det, rep):
    ids = keepers(g, A.shape[0], det, rep)
    S = A if len(ids) == A.shape[0] else A[ids][:, ids].tocsr()
    S.sort_indices()
    ver = np.searchsorted(ids, verified(g, rep))
    return {m: ids[x] for m, x in seeds(higgs.Graph(S), ver).items()}


def main():
    t0 = time.time()
    g = higgs.Graph(higgs.load(sys.argv[1]))
    out, reps, samples = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    n, top, save = g.n, int(hrl.coreness(g.A).max()), out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def store():
        with open(save + ".tmp", "wb") as f:
            pickle.dump(done, f)
        os.replace(save + ".tmp", save)
    fs = lambda x: frozenset(x[x < n].tolist())
    for r in range(reps):
        for det in ((0, 0), (0, 1), (0, 5)):
            if ("clean", 0, r, det) not in done:
                done["clean", 0, r, det] = choose(g, g.A, det, r)
    store()
    print(f"[{time.time() - t0:.0f}s] {n} nodes, clean seeds ready", flush=True)
    for a, b in ATT:
        for r in range(reps):
            if (a, b, r, DET[-1]) not in done:
                A = build(g, a, b, r, top)
                for det in DET:
                    ids = keepers(g, A.shape[0], det, r)
                    assert (ids >= n).sum() == A.shape[0] - n - round(det[0] / 100 * (A.shape[0] - n))
                    done[a, b, r, det] = choose(g, A, det, r)
                store()
        print(f"[{time.time() - t0:.0f}s] seeds done {a} {b}", flush=True)
    picks = {k: v for k, v in done.items() if k[0] != "sig"}
    sets = sorted({fs(x) for v in picks.values() for x in v.values()}, key=sorted)
    print(len(sets), "distinct seed sets", flush=True)
    rows = []
    for model in (0.01, "WC"):
        for i in range(0, len(sets), 600):                     # same random cascades for every block
            if ("sig", model, i) not in done:
                done["sig", model, i] = higgs.spreads(g.A, sets[i:i + 600], model, samples, 99)
                store()
            print(f"[{time.time() - t0:.0f}s] {model}: {min(i + 600, len(sets))} sets simulated", flush=True)
        sig = dict(zip(sets, np.concatenate([done["sig", model, i] for i in range(0, len(sets), 600)])))
        for (a, b, r, det), v in picks.items():
            for m in M:
                base = sig[fs(picks["clean", 0, r, (0, 0)][m])]
                rows.append([model, a, b, *det, r, m, (v[m] >= n).mean(), sig[fs(v[m])], 1 - sig[fs(v[m])] / base])
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "attack", "boosted", "caught", "wrong", "rep", "method", "capture", "reach", "HRL"]] + rows)
    print("finished", round(time.time() - t0))


if __name__ == "__main__":
    main()

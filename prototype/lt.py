"""Re-simulate every saved seed set under the Linear Threshold model (rules: results/lt_test_plan.md).
Run:  python -I lt.py check <edge list>
      python -I lt.py <edge list> <graph name> <out csv> <samples>
Seeds are not chosen again: they are read from the .partial.pkl files of earlier runs on the same graph.
LT here: a user u is influenced by each account it follows with weight 1/(accounts u follows), threshold uniform on [0, 1].
Simulated as live edges (Kempe, Kleinberg and Tardos 2003): each user keeps one followee, chosen uniformly at random.
"""
import csv
import os
import pickle
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import higgs                                                   # adds the user's package folder first
import numpy as np
import scipy.sparse as sp

SRC = ("baselines", "targeted", "followback", "betweenness", "removal", "removal_hard", "removal_random")


def spreads_lt(A, sets, samples, seed, batch=60):
    """Mean number of nodes reached under LT (seeds included); same structure as higgs.spreads."""
    n = A.shape[0]
    k = np.diff(A.indptr)
    u = np.repeat(np.arange(n, dtype=np.int32), k)
    v = A.indices
    has = np.flatnonzero(k > 0)
    rng, total = np.random.default_rng(seed), np.zeros(len(sets))
    for _ in range(samples):
        pick = A.indptr[has] + (rng.random(len(has)) * k[has]).astype(np.int64)
        uu, vv = u[pick], v[pick]
        rows, ri = np.unique(uu, return_inverse=True)
        touched = np.unique(np.r_[rows, vv])
        loc = np.full(n, -1, np.int32); loc[touched] = np.arange(len(touched))
        L = sp.csr_matrix((np.ones(len(uu), np.float32), (ri, loc[vv])), shape=(len(rows), len(touched)))
        lr = loc[rows]
        for i in range(0, len(sets), batch):
            part = sets[i:i + batch]
            X = np.zeros((len(touched), len(part)), np.float32)
            for j, S in enumerate(part):
                a = loc[list(S)]
                total[i + j] += (a < 0).sum()
                X[a[a >= 0], j] = 1
            cur = X[lr]
            while True:
                new = np.maximum((L @ X) > 0, cur)
                if new.sum() == cur.sum():
                    break
                cur = new.astype(np.float32)
                X[lr] = cur
            total[i:i + batch] += X.sum(0, dtype=np.float64)
    return total / samples


def direct_lt(A, S, samples, rng):
    """Threshold simulation, for the check only."""
    n = A.shape[0]
    k = np.diff(A.indptr).astype(float)
    W = sp.diags(1 / np.maximum(k, 1)) @ A                     # W[u, v] = 1/k[u] if u follows v
    out = 0
    for _ in range(samples):
        th = rng.random(n)
        on = np.zeros(n, bool); on[list(S)] = True
        while True:
            new = on | (W @ on.astype(float) >= th) & (k > 0)
            if new.sum() == on.sum():
                break
            on = new
        out += on.sum()
    return out / samples


def gather(name, n):
    """(source, attack, rate, boosted, caught, wrong, rep, method) -> seed set, and clean (source, rep, method) -> seed set."""
    fs = lambda x: frozenset(np.asarray(x)[np.asarray(x) < n].tolist())
    cells, clean = {}, {}
    for src in SRC:
        d = pickle.load(open(f"results/{src}_{name}.csv.partial.pkl", "rb"))
        for key, v in d.items():
            if isinstance(key, tuple) and key[0] == "sig":
                continue
            if src == "betweenness":
                if key == "clean":
                    for r in range(5):
                        clean[src, r, "Betweenness"] = fs(v)
                else:
                    a, b, r = key
                    cells[src, a, 0.1, b, 0, 0, r, "Betweenness"] = fs(v)
                continue
            if src.startswith("removal"):
                a, b, r, (c, w) = key
                rate = 0.1
            elif key[0] == "clean":
                a, r, b, rate, c, w = "clean", key[1], 0, 0, 0, 0
            else:
                (a, rate, b), r = key
                c = w = 0
            for m, x in v.items():
                if isinstance(m, tuple):                       # greedy seeds are tied to IC or WC
                    continue
                if a == "clean" and (c, w) == (0, 0):
                    clean[src, r, m] = fs(x)
                else:
                    cells[src, a, rate, b, c, w, r, m] = fs(x)
    return cells, clean


def check(path):
    """Live-edge simulation against direct threshold simulation: means must agree within 4 standard errors."""
    g = higgs.Graph(higgs.load(path))
    A, n = g.A, g.n
    rng = np.random.default_rng(3)
    sets = [frozenset(rng.choice(n, 5, replace=False).tolist()) for _ in range(4)]
    sets.append(frozenset(np.argsort(-g.kin)[:5].tolist()))
    for S in sets:
        f = np.array([spreads_lt(A, [S], 1, 1000 + i)[0] for i in range(3000)])
        d = np.array([direct_lt(A, S, 1, rng) for _ in range(3000)])
        z = (f.mean() - d.mean()) / np.sqrt(f.var() / len(f) + d.var() / len(d))
        print(f"live-edge {f.mean():7.2f}   threshold {d.mean():7.2f}   difference {z:+.1f} standard errors")
        assert abs(z) < 4
    print("check passed")


def main():
    if sys.argv[1] == "check":
        return check(sys.argv[2])
    t0 = time.time()
    g = higgs.Graph(higgs.load(sys.argv[1]))
    name, out, samples = sys.argv[2], sys.argv[3], int(sys.argv[4])
    n, save = g.n, out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}
    cells, clean = gather(name, n)
    sets = sorted({*cells.values(), *clean.values()}, key=sorted)
    print(f"[{time.time() - t0:.0f}s] {n} nodes, {len(cells)} attacked cells, {len(sets)} distinct seed sets", flush=True)
    for i in range(0, len(sets), 600):
        if ("sig", i) not in done:
            done["sig", i] = spreads_lt(g.A, sets[i:i + 600], samples, 99)
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        print(f"[{time.time() - t0:.0f}s] LT: {min(i + 600, len(sets))} sets simulated", flush=True)
    sig = dict(zip(sets, np.concatenate([done["sig", i] for i in range(0, len(sets), 600)])))
    rows = [[src, "clean", 0, 0, 0, 0, r, m, sig[s], 0.0] for (src, r, m), s in clean.items()]
    for (src, a, rate, b, c, w, r, m), s in cells.items():
        rows.append([src, a, rate, b, c, w, r, m, sig[s], 1 - sig[s] / sig[clean[src, r, m]]])
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["source", "attack", "rate", "boosted", "caught", "wrong", "rep", "method", "reach", "HRL"]] + rows)
    print("finished", round(time.time() - t0))


if __name__ == "__main__":
    main()

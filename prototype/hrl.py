"""Human-reach loss for seed selection under bot contamination.
A[u, v] = 1: u follows v, so influence runs v -> u. Reach is always simulated
on the clean graph; bot seeds stay in the budget and contribute nothing.
Run:  python -I hrl.py <edge list> <output csv> [reps] [k] [samples]
"""
import csv
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sparse_signals as q
import variants
import numpy as np
import scipy.sparse as sp

vec = q.vec


class Injector(q.Injector):
    """Adds concentrated attacks: many bots aimed at few genuine accounts."""
    def farm_few(self, bots, rng, clients=20):
        cl = rng.choice(self.n, clients, replace=False)
        for b in bots:
            yield b, rng.choice(cl, rng.integers(1, 4), replace=False), ()

    def ring_few(self, bots, rng, clients=20):
        cl = rng.choice(self.n, clients, replace=False)
        for r in np.array_split(bots, int(np.ceil(len(bots) / 25))):
            t = rng.choice(cl, 5, replace=False)
            for b in r:
                yield b, np.r_[r[rng.random(len(r)) < .9], t], ()


def pagerank(A, d=0.85, T=None):
    """With T, node u passes on a share T(u) of its rank; the rest is spread uniformly."""
    n, k = A.shape[0], vec(A.sum(1))
    share = np.where(k > 0, 1.0 if T is None else T, 0)
    P = (sp.diags(1 / np.maximum(k, 1)) @ A).T.tocsr()
    x = np.full(n, 1 / n)
    for _ in range(100):
        y = d * (P @ (x * share) + (x * (1 - share)).sum() / n) + (1 - d) / n
        if np.abs(y - x).sum() < 1e-9:
            break
        x = y
    return y


def coreness(A):
    U = (A + A.T).tocsr()
    ptr, idx = U.indptr.tolist(), U.indices.tolist()
    deg = np.diff(U.indptr).tolist()
    buckets = [[] for _ in range(max(deg) + 1)]
    for v, d in enumerate(deg):
        buckets[d].append(v)
    core, d = [-1] * len(deg), 0
    while d < len(buckets):
        if not buckets[d]:
            d += 1
            continue
        v = buckets[d].pop()
        if core[v] >= 0 or deg[v] != d:
            continue
        core[v] = d
        for p in range(ptr[v], ptr[v + 1]):
            u = idx[p]
            if core[u] < 0 and deg[u] > d:
                deg[u] -= 1
                buckets[deg[u]].append(u)
    return np.array(core, float)


def degree_discount(A, need, p=0.01):
    """Directed degree discount; returns the first `need` picks in order."""
    d, t = vec(A.sum(0)), np.zeros(A.shape[0])
    At, score, picks = A.T.tocsr(), vec(A.sum(0)).copy(), []
    for _ in range(need):
        v = int(np.argmax(score))
        picks.append(v)
        score[v] = -np.inf
        f = At.indices[At.indptr[v]:At.indptr[v + 1]]
        t[f] += 1
        live = f[np.isfinite(score[f])]
        score[live] = d[live] - 2 * t[live] - (d[live] - t[live]) * t[live] * p
    return np.array(picks)


def orderings(A, k):
    """Node order per method, best first; ties broken by follower count."""
    fol, out = vec(A.sum(0)), vec(A.sum(1))
    T = variants.trusts(A)["Rx*D*F5"]
    wfol = vec(A.T @ T)
    scores = {"degree": fol, "k-shell": coreness(A), "PageRank": pagerank(A),
              "SDC (netdegree)": fol - out,
              "trusted PageRank": pagerank(A, T=T),
              "trusted followers": wfol,               # ablation: no outgoing term
              "BR-SDC literal": wfol - T * out,        # proposal: both sides weighted
              "BR-SDC full cost": wfol - out}          # outgoing edges at full cost
    o = {m: np.lexsort((-fol, -x)) for m, x in scores.items()}
    o["DegreeDiscount"] = degree_discount(A, 6 * k)
    return o


def spreads(A, sets, model, samples, rng):
    """Expected clean-graph reach of each seed set, on shared live-edge samples."""
    n, k = A.shape[0], vec(A.sum(1))
    u = np.repeat(np.arange(n), np.diff(A.indptr))
    v = A.indices
    p = 1 / k[u] if model == "WC" else np.full(len(u), model)
    X0 = np.zeros((n, len(sets)), np.float32)
    for j, S in enumerate(sets):
        X0[list(S), j] = 1
    total = np.zeros(len(sets))
    for _ in range(samples):
        on = rng.random(len(u)) < p
        L = sp.csr_matrix((np.ones(on.sum(), np.float32), (u[on], v[on])), shape=(n, n))
        rows = np.flatnonzero(np.diff(L.indptr))       # only these can be activated
        Lr, X = L[rows], X0.copy()
        while True:
            new = ((Lr @ X) > 0) | (X[rows] > 0)
            if new.sum() == X[rows].sum():
                break
            X[rows] = new
        total += X.sum(0)
    return total / samples


def main():
    A0, out = q.load(sys.argv[1]), sys.argv[2]
    reps, k, samples = (int(x) for x in (sys.argv[3:6] + ["5", "50", "300"][len(sys.argv[3:6]):]))
    t0, n = time.time(), A0.shape[0]
    inj = Injector(A0, q.louvain((A0 + A0.T).sign().tocsr(), np.random.default_rng(0)))
    fol, fee = vec(A0.sum(0)), vec(A0.sum(1))
    print(f"{n} nodes, k={k}, followers needed for top {k}: {np.sort(fol)[-k]:.0f}")
    print(f"SDC seed rule (>=1) on clean graph: {(fol - fee >= 1).mean():.0%} of nodes with influence "
          f"direction, {(fee - fol >= 1).mean():.0%} with raw follow direction", flush=True)
    cases = [("farm", {}), ("ring", {}), ("spammer", {}), ("mimic", {}), ("mixed", {}),
             ("farm_few", {}), ("ring_few", {}), ("ring", {"camo": 20}),
             ("spammer", {"back": .3}), ("spammer", {"back": .6})]
    clean = {m: frozenset(o[:k].tolist()) for m, o in orderings(A0, k).items()}
    rec = []
    print(f"\nshare of bots passing SDC seed rule: influence direction / raw follow direction")
    for ci, (kind, kw) in enumerate(cases):
        rule = []
        for rep in range(reps):
            A, bot = inj.inject(kind, .1, np.random.default_rng([31, ci, rep]), **kw)
            nd = vec(A.sum(0)) - vec(A.sum(1))
            rule.append([(nd[bot] >= 1).mean(), (-nd[bot] >= 1).mean()])
            for m, o in orderings(A, k).items():
                S, g = o[:k], o[o < n][:k]
                assert len(g) == k
                rec.append([kind + (" " + str(kw) if kw else ""), rep, m, (S >= n).mean(),
                            frozenset(S[S < n].tolist()), frozenset(g.tolist())])
        a = np.mean(rule, 0)
        print(f"  {kind + ' ' + str(kw or ''):24}{a[0]:6.0%} / {a[1]:.0%}", flush=True)
    sets = list({*clean.values(), *(r[4] for r in rec), *(r[5] for r in rec)})
    print(f"{len(sets)} distinct seed sets, {time.time() - t0:.0f}s so far", flush=True)

    methods, names = list(clean), list(dict.fromkeys(r[0] for r in rec))
    tab = lambda val: [print(f"{c:26}" + "".join(
        f"{np.mean([val(r) for r in rec if r[0] == c and r[2] == m]):18.3f}" for m in methods)) for c in names]
    head = lambda s: print(f"\n{s:26}" + "".join(f"{m:>18}" for m in methods))
    head("bot capture rate")
    tab(lambda r: r[3])
    rows = []
    for model in (0.01, 0.05, "WC"):
        sig = {}
        for i in range(0, len(sets), 150):              # same samples for every batch
            part = sets[i:i + 150]
            sig |= dict(zip(part, spreads(A0, part, model, samples, np.random.default_rng(99))))
        best = max(sig[s] for s in clean.values())
        label = model if model == "WC" else f"IC {model}"
        head(f"{label}: clean reach")
        print(f"{'':26}" + "".join(f"{sig[clean[m]]:18.1f}" for m in methods))
        hrl = lambda r: 1 - sig[r[4]] / sig[clean[r[2]]]
        head(f"{label}: HRL"); tab(hrl)
        head(f"{label}: displacement"); tab(lambda r: 1 - sig[r[5]] / sig[clean[r[2]]])
        head(f"{label}: RHR"); tab(lambda r: sig[r[4]] / best)
        rows += [[label, *r[:4], sig[r[4]], sig[r[5]], sig[clean[r[2]]], hrl(r), sig[r[4]] / best] for r in rec]
        sds = [np.std([hrl(r) for r in rec if r[0] == c and r[2] == m], ddof=1) for c in names for m in methods]
        print(f"largest SD of HRL across runs: {max(sds):.3f}   ({time.time() - t0:.0f}s)", flush=True)
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "bots", "rep", "method", "capture", "reach", "reach_if_bots_skipped",
                                  "clean_reach", "HRL", "RHR"]] + rows)


if __name__ == "__main__":
    main()

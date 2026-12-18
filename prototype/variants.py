"""Compare fixes for the trust score.
  Farm fix:    score v's share of weak followers as a smoothed excess over the graph norm.
  Masking fix: B  = steeper redundancy penalty, (1-d)^beta
               N  = redundancy relative to the graph's typical value, min(1, typical/d)
               Rx = reciprocity from look-alike accounts does not count
Run:  python -I variants.py <edge list> <output csv> <reps> <all | comma-separated names>
"""
import csv
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sparse_signals as q
import signals as s
import numpy as np
import scipy.sparse as sp

CASES = [(k, .1, {}) for k in s.TYPES] + [
    ("farm", .1, {"camo": 5}), ("farm", .1, {"camo": 10}),
    ("ring", .1, {"dens": .3}), ("ring", .1, {"camo": 20}), ("ring", .1, {"dens": .3, "camo": 20}),
    ("spammer", .1, {"back": .3}), ("spammer", .1, {"back": .6}),
    ("mixed", .01, {}), ("mixed", .2, {})]


def trusts(A):
    n, vec = A.shape[0], q.vec
    k, kin = vec(A.sum(1)), vec(A.sum(0))
    M = A.multiply(A.T).tocsr()
    m, k1 = vec(M.sum(1)), np.maximum(k, 1)
    deg = k + kin - m

    def recip(m):
        r = m.sum() / k.sum()
        return s.EPS + (1 - s.EPS) * np.minimum(1, (m + r) / (k + 1) / r) if r else np.ones(n)

    u, inter = q.common(A, A)
    J = inter / np.maximum(k[u] + k[A.indices] - inter, 1)
    d = np.bincount(u, weights=J, minlength=n) / k1
    mutual = vec(A.multiply(sp.csr_matrix((np.arange(1, A.nnz + 1), A.indices, A.indptr), A.shape))
                 .tocsr().data)                      # edge ids, to align J with A
    ids = M.multiply(sp.csr_matrix((mutual, A.indices, A.indptr), A.shape)).tocsr().data.astype(int) - 1
    mx = np.bincount(u[ids], weights=1 - J[ids], minlength=n)
    R, Rx, D = recip(m), recip(mx), 1 - d
    typ = np.median(d[d > 0])
    N = np.minimum(1, typ / np.maximum(d, 1e-12))

    weak = sp.diags((deg <= s.LOW_DEG).astype(float)) @ (A - M)
    w = vec(weak.sum(0))
    old = 1 - (weak @ (w / np.maximum(kin, 1))) / k1
    base = w.sum() / A.nnz

    def farm(kap):
        x = ((w + kap * base) / (kin + kap) - base) / (1 - base)
        return 1 - (weak @ np.maximum(x, 0)) / k1
    F5, F10 = farm(5), farm(10)
    return {"R*D": R * D, "R*D*Fold": R * D * old,
            "R*D*F5": R * D * F5, "R*D*F10": R * D * F10,
            "R*D^4*F5": R * D**4 * F5, "R*D^8*F5": R * D**8 * F5, "R*N*F5": R * N * F5,
            "Rx*D*F5": Rx * D * F5, "Rx*D^4*F5": Rx * D**4 * F5, "Rx*N*F5": Rx * N * F5,
            "Rx*D^4": Rx * D**4, "Rx*N": Rx * N}


def main():
    A0 = q.load(sys.argv[1])
    t0, reps = time.time(), int(sys.argv[3])
    com = q.louvain((A0 + A0.T).sign().tocsr(), np.random.default_rng(0))
    inj = q.Injector(A0, com)
    k0 = q.vec(A0.sum(1))
    names = list(trusts(A0)) if sys.argv[4] == "all" else sys.argv[4].split(",")
    print(f"{A0.shape[0]} nodes, {A0.nnz} edges, reciprocity {inj.mut.sum() / A0.nnz:.3f}, "
          f"{((inj.mut + inj.out + inj.inn)[k0 > 0] <= s.LOW_DEG).mean():.0%} of voters low-degree", flush=True)
    print(f"{'AUC':36}" + "".join(f"{x:>11}" for x in names), flush=True)
    rows, table = [], []
    for ci, (kind, rate, kw) in enumerate(CASES):
        res = []
        for rep in range(reps):
            A, bot = inj.inject(kind, rate, np.random.default_rng([23, ci, rep]), **kw)
            v, t = q.vec(A.sum(1)) > 0, trusts(A)
            res.append([s.auc(t[x][v], bot[v]) for x in names])
            rows += [[kind, rate, kw, rep, x, a, t[x][v & bot].mean(), t[x][v & ~bot].mean()]
                     for x, a in zip(names, res[-1])]
        mean = np.mean(res, 0)
        if kind != "mimic":
            table.append(mean)
        print(f"{kind + ' ' + format(rate, '.0%') + ' ' + str(kw or ''):36}"
              + "".join(f"{x:11.2f}" for x in mean), flush=True)
    print(f"{'MEAN without mimic':36}" + "".join(f"{x:11.3f}" for x in np.mean(table, 0)))
    print(f"{'WORST without mimic':36}" + "".join(f"{x:11.3f}" for x in np.min(table, 0)))
    c = trusts(A0)
    print("clean graph, mean trust by out-degree")
    for lo, hi in [(1, 2), (3, 5), (6, 10), (11, 30), (31, 100), (101, 10**6)]:
        i = (k0 >= lo) & (k0 <= hi)
        print(f"{f'{lo}-{hi} (n={i.sum()})':36}" + "".join(f"{c[x][i].mean():11.2f}" for x in names))
    with open(sys.argv[2], "w", newline="") as f:
        csv.writer(f).writerows([["type", "rate", "options", "rep", "trust", "auc", "bot_trust", "genuine_trust"]] + rows)
    print(f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

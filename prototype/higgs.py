"""Confirmation test on a large graph (rules: results/higgs_test_plan.md).
Farm and ring bots only add edges out of bots, so genuine users' overlaps and
returned follows never change: they are computed once on the clean graph.
Run:  python -I higgs.py check <edge list>
      python -I higgs.py time  <edge list> <cache.npz>
      python -I higgs.py run   <edge list> <cache.npz> <out csv> <reps> <samples> [method the verdict is about]
"""
import csv
import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import signals as s
import sparse_signals as q
import hrl
import variants
import numpy as np
import scipy.sparse as sp

vec, K = q.vec, 50
METHODS = ["degree", "PageRank", "SDC", "trusted followers", "trusted PageRank", "BR-SDC"]
PAIRS = [("trusted followers", "degree"), ("BR-SDC", "SDC"), ("trusted PageRank", "PageRank")]


def load(path):
    e = np.loadtxt(path, dtype=np.int32)
    e = e[e[:, 0] != e[:, 1]]
    ids, inv = np.unique(e, return_inverse=True)
    inv = inv.reshape(-1, 2).astype(np.int32)
    n = len(ids)
    A = sp.csr_matrix((np.ones(len(inv), np.float32), (inv[:, 0], inv[:, 1])), shape=(n, n))
    A.sum_duplicates()
    A.data[:] = 1
    return A


def overlap(F, u, w, chunk=20000):
    return np.concatenate([vec(F[u[i:i + chunk]].multiply(F[w[i:i + chunk]]).sum(1))
                           for i in range(0, len(u), chunk)]) if len(u) else np.zeros(0)


class Graph:
    def __init__(self, A, cache=None):
        self.A, self.n = A, A.shape[0]
        self.At = A.T.tocsr()
        self.k, self.kin = vec(A.sum(1)).astype(float), vec(A.sum(0)).astype(float)
        M = A.multiply(self.At).tocsr()
        self.mut = vec(M.sum(1)).astype(float)
        self.U = (A - M).tocsr()
        self.U.eliminate_zeros()                       # unreturned follows
        self.Ut = self.U.T.tocsr()
        if cache and os.path.exists(cache):
            z = np.load(cache)
            self.d, self.mx = z["d"], z["mx"]
        else:
            u = np.repeat(np.arange(self.n, dtype=np.int32), np.diff(A.indptr))
            w = A.indices
            J = overlap(A, u, w)
            J = J / np.maximum(self.k[u] + self.k[w] - J, 1)
            self.d = np.bincount(u, weights=J, minlength=self.n) / np.maximum(self.k, 1)
            M.sort_indices()
            A.sort_indices()
            key = u.astype(np.int64) * self.n + w
            mu = np.repeat(np.arange(self.n, dtype=np.int64), np.diff(M.indptr))
            pos = np.searchsorted(key, mu * self.n + M.indices)
            self.mx = np.bincount(mu, weights=1 - J[pos], minlength=self.n)
            if cache:
                np.savez(cache, d=self.d, mx=self.mx)

    def bots(self, kind, rate, boosted, rng):
        """Bot rows: B (bots -> genuine) and C (bots -> bots)."""
        nb = max(1, round(rate * self.n))
        cl = rng.choice(self.n, boosted, replace=False)
        bu, bv, cu, cv = [], [], [], []
        if kind == "farm":
            for b in range(nb):
                t = rng.choice(cl, rng.integers(1, 4), replace=False)
                bu.append(np.full(len(t), b)); bv.append(t)
        else:
            for r in np.array_split(np.arange(nb), int(np.ceil(nb / 25))):
                t = rng.choice(cl, 5, replace=False)
                H = rng.random((len(r), len(r))) < 0.9
                np.fill_diagonal(H, False)
                i, j = np.nonzero(H)
                cu.append(r[i]); cv.append(r[j])
                bu.append(np.repeat(r, 5)); bv.append(np.tile(t, len(r)))
        mk = lambda a, b, m: sp.csr_matrix(
            (np.ones(sum(map(len, a)), np.float32),
             (np.concatenate(a), np.concatenate(b)) if a else (np.zeros(0, int), np.zeros(0, int))), shape=(nb, m))
        return mk(bu, bv, self.n), mk(cu, cv, nb)

    def scores(self, B=None, C=None):
        n, nb = self.n, 0 if B is None else B.shape[0]
        if nb == 0:
            B, C = sp.csr_matrix((0, n), dtype=np.float32), sp.csr_matrix((0, 0), dtype=np.float32)
        k = np.r_[self.k, vec(B.sum(1)) + vec(C.sum(1))]
        kin = np.r_[self.kin + vec(B.sum(0)), vec(C.sum(0))]
        k1 = np.maximum(k, 1)
        Cm = C.multiply(C.T).tocsr()
        Cu = (C - Cm).tocsr()
        deg = k + kin - np.r_[self.mut, vec(Cm.sum(1))]
        # overlaps on bot edges only
        F = sp.vstack([sp.hstack([self.A[:0], sp.csr_matrix((0, nb), dtype=np.float32)]),
                       sp.hstack([B, C])]).tocsr() if nb else None
        db, mb = np.zeros(nb), np.zeros(nb)
        if nb:
            bu = np.repeat(np.arange(nb), np.diff(B.indptr)); bw = B.indices
            uniq, inv = np.unique(bw, return_inverse=True)
            R = self.A[uniq]                            # rows of the boosted accounts
            parts = [vec(B[bu[i:i + 50000]].multiply(R[inv[i:i + 50000]]).sum(1)) for i in range(0, len(bu), 50000)]
            x = np.concatenate(parts)
            J = x / np.maximum(k[n + bu] + k[bw] - x, 1)
            db += np.bincount(bu, weights=J, minlength=nb)
            C.sort_indices()
            cu = np.repeat(np.arange(nb), np.diff(C.indptr)); cw = C.indices
            if len(cu):
                x = overlap(F, cu, cw)
                J = x / np.maximum(k[n + cu] + k[n + cw] - x, 1)
                db += np.bincount(cu, weights=J, minlength=nb)
                back = vec(C[cw, cu]) > 0
                mb += np.bincount(cu[back], weights=1 - J[back], minlength=nb)
        d = np.r_[self.d, db / k1[n:]]
        mx = np.r_[self.mx, mb]
        r = mx.sum() / k.sum()
        R = s.EPS + (1 - s.EPS) * np.minimum(1, (mx + r) / (k + 1) / r)
        low = (deg <= s.LOW_DEG).astype(float)
        w = np.r_[self.Ut @ low[:n] + B.T @ low[n:], Cu.T @ low[n:]]
        base = w.sum() / k.sum()
        ex = np.maximum(((w + 5 * base) / (kin + 5) - base) / (1 - base), 0)
        Fm = 1 - low * np.r_[self.U @ ex[:n], B @ ex[:n] + Cu @ ex[n:]] / k1
        T = R * (1 - d) * Fm
        into = lambda y: np.r_[self.At @ y[:n] + B.T @ y[n:], C.T @ y[n:]]
        tf = into(T)

        def pr(share):
            N, x = n + nb, np.full(n + nb, 1 / (n + nb))
            share = np.where(k > 0, share, 0)
            for _ in range(100):
                y = 0.85 * (into(x * share / k1) + (x * (1 - share)).sum() / N) + 0.15 / N
                done = np.abs(y - x).sum() < 1e-9
                x = y
                if done:
                    break
            return x
        sc = {"degree": kin, "PageRank": pr(np.ones(n + nb)), "SDC": kin - k, "trusted followers": tf,
              "trusted PageRank": pr(T), "BR-SDC": tf - T * k}
        return T, sc, kin

    def seeds(self, B=None, C=None):
        _, sc, kin = self.scores(B, C)
        return {m: np.lexsort((-kin, -x))[:K] for m, x in sc.items()}


def spreads(A, sets, model, samples, seed, batch=60):
    n = A.shape[0]
    k = vec(A.sum(1)).astype(np.float32)
    u = np.repeat(np.arange(n, dtype=np.int32), np.diff(A.indptr))
    v = A.indices
    p = (1 / k[u]).astype(np.float32) if model == "WC" else np.float32(model)
    rng, total = np.random.default_rng(seed), np.zeros(len(sets))
    for _ in range(samples):
        on = rng.random(len(u), dtype=np.float32) < p
        uu, vv = u[on], v[on]
        rows, ri = np.unique(uu, return_inverse=True)
        touched = np.unique(np.r_[rows, vv])            # everything else is inert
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


def check(path):
    A0 = q.load(path)
    g = Graph(load(path))
    for kind in ("farm", "ring"):
        B, C = g.bots(kind, .1, 20, np.random.default_rng(1))
        nb = B.shape[0]
        A = sp.vstack([sp.hstack([A0, sp.csr_matrix((g.n, nb))]), sp.hstack([B, C])]).tocsr().astype(float)
        A.eliminate_zeros(); A.sort_indices()
        T, sc, _ = g.scores(B, C)
        T2 = variants.trusts(A)["Rx*D*F5"]
        print(kind, "max difference: trust %.1e" % np.abs(T - T2).max(),
              "trusted followers %.1e" % np.abs(sc["trusted followers"] - A.T @ T2).max(),
              "PageRank %.1e" % (np.abs(sc["PageRank"] - hrl.pagerank(A)).max() * A.shape[0]),
              "trusted PageRank %.1e" % (np.abs(sc["trusted PageRank"] - hrl.pagerank(A, T=T2)).max() * A.shape[0]))
    sets = [frozenset(x.tolist()) for x in g.seeds().values()]
    for m in (0.01, "WC"):
        print(m, "new", spreads(g.A, sets, m, 200, 1).round(0), "\n   old", hrl.spreads(A0, sets, m, 200, np.random.default_rng(2)).round(0))


def choose_p(g, clean, samples):
    for p in (0.01, 0.005, 0.002, 0.001, 0.0005):
        best = spreads(g.A, clean, p, samples, 5).max()
        print(f"IC {p}: best clean reach {best:.0f} = {best / g.n:.2%} of nodes", flush=True)
        if best <= 0.03 * g.n:
            return p


def main():
    mode, path = sys.argv[1:3]
    if mode == "check":
        return check(path)
    t0 = time.time()
    tick = lambda m: print(f"[{time.time() - t0:.0f}s] {m}", flush=True)
    g = Graph(load(path), sys.argv[3])
    tick(f"{g.n} nodes, {g.A.nnz} edges, {g.mut.sum() / g.A.nnz:.0%} returned, "
         f"max followers {g.kin.max():.0f}, max followed {g.k.max():.0f}, top-{K} needs {np.sort(g.kin)[-K]:.0f} followers")
    clean = {m: frozenset(x.tolist()) for m, x in g.seeds().items()}
    tick("clean seeds ready")
    cs = list(clean.values())
    if mode == "time":
        for kind in ("farm", "ring"):
            bc = g.bots(kind, .1, 20, np.random.default_rng(0)); tick(f"{kind} bots built")
            g.seeds(*bc); tick(f"{kind} seeds chosen")
        choose_p(g, cs, 5); tick("IC scan, 5 simulations each")
        spreads(g.A, cs * 20, "WC", 3, 1); tick("WC, 3 simulations, 120 sets")
        return
    out, reps, samples = sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
    primary = sys.argv[7] if len(sys.argv) > 7 else "trusted followers"
    pairs = sorted(PAIRS, key=lambda x: x[0] != primary)
    assert pairs[0][0] == primary
    print(f"verdict is about: {primary} vs {pairs[0][1]}", flush=True)
    cells = [(kd, .1, b) for kd in ("farm", "ring") for b in (5, 20, 100, 1000)]
    cells += [(kd, r, 20) for kd in ("farm", "ring") for r in (.01, .05)]
    rec = []
    for ci, (kd, r, b) in enumerate(cells):
        for rep in range(reps):
            for m, x in g.seeds(*g.bots(kd, r, b, np.random.default_rng([41, ci, rep]))).items():
                rec.append([kd, r, b, rep, m, (x >= g.n).mean(), frozenset(x[x < g.n].tolist())])
        tick(f"seeds done: {kd} {r:.0%} {b} boosted")
    sets = list({*cs, *(x[6] for x in rec)})
    tick(f"{len(sets)} distinct seed sets")
    p = choose_p(g, cs, samples)
    rows, ok, informative = [], True, 0
    for model in (p, "WC"):
        name = "WC" if model == "WC" else f"IC {model}"
        sig = dict(zip(sets, spreads(g.A, sets, model, samples, 99)))
        best = max(sig[c] for c in cs)
        tick(f"{name} simulated")
        print(f"\n{name:28}" + "".join(f"{m:>20}" for m in METHODS))
        print(f"{'clean reach (% of best)':28}" + "".join(f"{sig[clean[m]]:12.0f} ({sig[clean[m]] / best:.1%})" for m in METHODS))
        ok &= sig[clean[primary]] >= 0.95 * best
        for kd, r, b in cells:
            h = {m: np.array([1 - sig[x[6]] / sig[clean[m]] for x in rec if x[:3] == [kd, r, b] and x[4] == m]) for m in METHODS}
            rows += [[name, *x[:6], sig[x[6]], 1 - sig[x[6]] / sig[clean[x[4]]], sig[x[6]] / best]
                     for x in rec if x[:3] == [kd, r, b]]
            note = ""
            if r == .1:
                for i, (a, c) in enumerate(pairs):
                    if h[c].mean() >= 0.02:
                        good = h[a].mean() < h[c].mean() / 3
                        note += f" {a}:{'pass' if good else 'FAIL'}"
                        if i == 0:
                            informative += 1
                            ok &= good
            print(f"{f'{kd} {r:.0%}, {b} boosted':28}" + "".join(f"{h[m].mean():12.1%} ({h[m].std(ddof=1):.1%})" for m in METHODS) + note)
    cap = max(x[5] for x in rec)
    print(f"\nlargest bot capture rate: {cap:.2f}\nVERDICT: "
          + ("INCONCLUSIVE" if not informative else "PASS" if ok else "FAIL") + f" ({informative} informative cells)")
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "bots", "rate", "boosted", "rep", "method", "capture", "reach", "HRL", "RHR"]] + rows)
    tick("finished")


if __name__ == "__main__":
    main()

"""Sparse version of signals.py for larger graphs, plus evasion tests.

Run:  python -I sparse_signals.py check <small edge list>
      python -I sparse_signals.py run   <edge list> <output csv>
A[u, v] = 1 means u follows v. Bot labels are used only for scoring.
"""
import csv
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import signals as s
import numpy as np
import scipy.sparse as sp

REPS, Z_REPS = 5, 2     # surprise needs Louvain, so it gets fewer runs


def build(u, v, n):
    keep = u != v
    A = sp.csr_matrix((np.ones(keep.sum()), (u[keep], v[keep])), shape=(n, n))
    A.sum_duplicates()
    A.data[:] = 1
    return A


def load(path):
    e = np.loadtxt(path, dtype=int)
    e = e[e[:, 0] != e[:, 1]]
    ids, e = np.unique(e, return_inverse=True)
    e = e.reshape(-1, 2)
    return build(e[:, 0], e[:, 1], len(ids))


def vec(x):
    return np.asarray(x).ravel()


def louvain(U, rng):
    label, W = np.arange(U.shape[0]), U.tocsr()
    while True:
        n = W.shape[0]
        deg = vec(W.sum(1)).tolist()
        two_m = sum(deg)
        ptr, idx, dat = W.indptr.tolist(), W.indices.tolist(), W.data.tolist()
        com, tot, improved = list(range(n)), deg[:], False
        for _ in range(50):
            moves = 0
            for i in rng.permutation(n).tolist():
                c, d = com[i], deg[i]
                tot[c] -= d
                links = {c: 0.0}
                for p in range(ptr[i], ptr[i + 1]):
                    j = idx[p]
                    if j != i:
                        q = com[j]
                        links[q] = links.get(q, 0.0) + dat[p]
                best, top = c, links[c] - d * tot[c] / two_m + 1e-9
                for q, w in links.items():
                    gain = w - d * tot[q] / two_m
                    if gain > top:
                        best, top = q, gain
                com[i] = best
                tot[best] += d
                moves += best != c
            improved |= moves > 0
            if moves <= n * 1e-3:
                break
        _, com = np.unique(com, return_inverse=True)
        label = com[label]
        if not improved:
            return label
        P = sp.csr_matrix((np.ones(n), (np.arange(n), com)))
        W = (P.T @ W @ P).tocsr()


# -------------------------------------------------------------- signals
def common(F, G, chunk=20000):
    """|N_F(u) & N_F(w)| for every edge (u, w) of G, in CSR order."""
    u = np.repeat(np.arange(G.shape[0]), np.diff(G.indptr))
    return u, np.concatenate([
        vec(F[u[i:i + chunk]].multiply(F[G.indices[i:i + chunk]]).sum(1))
        for i in range(0, len(u), chunk)])


def all_trust(A, rng, with_z):
    n = A.shape[0]
    k, kin = vec(A.sum(1)), vec(A.sum(0))
    M = A.multiply(A.T).tocsr()
    m = vec(M.sum(1))
    deg = k + kin - m
    k1 = np.maximum(k, 1)
    raw, rbar = np.where(k > 0, m / k1, 1.0), m.sum() / k.sum()
    R = s.EPS + (1 - s.EPS) * np.minimum(1, (m + s.KAPPA * rbar) / (k + s.KAPPA) / rbar)
    u, inter = common(A, A)
    J = inter / np.maximum(k[u] + k[A.indices] - inter, 1)
    D = 1 - np.bincount(u, weights=J, minlength=n) / k1
    low = sp.diags((deg <= s.LOW_DEG).astype(float))
    weak = low @ (A - M)
    Fm = 1 - (weak @ (vec(weak.sum(0)) / np.maximum(kin, 1))) / k1
    t = {"degree (control)": deg, "raw r": raw, "smoothed R": R, "1-d": D,
         "farm": Fm, "T (R,d)": R * D, "T (R,d,farm)": R * D * Fm}
    if with_z:
        U = (A + A.T - M).tocsr()
        U.eliminate_zeros()
        uu, tri = common(U, U)
        c = np.bincount(uu, weights=tri, minlength=n) / np.maximum(deg * (deg - 1), 1)
        x = np.log((deg + 1) / (c + 0.01))
        com, z = louvain(U, rng), np.zeros(n)
        order = np.argsort(com, kind="stable")
        for i in np.split(order, np.flatnonzero(np.diff(com[order])) + 1):
            dev = x[i] - np.median(x[i])
            z[i] = dev / max(1.4826 * np.median(np.abs(dev)), 0.1)
        Z = np.exp(-np.abs(z))
        t |= {"exp(-|z|)": Z, "T (R,d,z)": R * D * Z}
    return t


# ----------------------------------------------------------- generators
class Injector:
    def __init__(self, A, com):
        self.A, self.n, self.com = A, A.shape[0], com
        self.eu = np.repeat(np.arange(self.n), np.diff(A.indptr))
        self.ev = A.indices.astype(int)
        self.pool = np.r_[self.ev, np.arange(self.n)]       # P(v) ~ indegree + 1
        M = A.multiply(A.T)
        self.mut = vec(M.sum(1)).astype(int)
        self.out = vec(A.sum(1)).astype(int) - self.mut
        self.inn = vec(A.sum(0)).astype(int) - self.mut
        U = (A + A.T).tocsr()
        self.nb = np.split(U.indices.astype(int), U.indptr[1:-1])

    def popular(self, k, rng):
        t = self.pool[rng.integers(0, len(self.pool), 4 * k + 20)]
        _, first = np.unique(t, return_index=True)
        return t[np.sort(first)][:k]

    def farm(self, bots, rng, camo=0):
        cl = rng.choice(self.n, max(3, len(bots) // 10), replace=False)
        for b in bots:
            yield b, rng.choice(cl, rng.integers(1, 4), replace=False), ()
            if camo:
                yield b, self.popular(camo, rng), ()

    def ring(self, bots, rng, dens=0.9, camo=0):
        for r in np.array_split(bots, int(np.ceil(len(bots) / 25))):
            t = rng.choice(self.n, 5, replace=False)
            for b in r:
                yield b, np.r_[r[rng.random(len(r)) < dens], t], ()
                if camo:
                    yield b, self.popular(camo, rng), ()

    def spammer(self, bots, rng, back=0.05):
        for b in bots:
            t = self.popular(rng.integers(20, 51), rng)
            yield b, t, t[rng.random(len(t)) < back]

    def mimic(self, bots, rng):
        cand = np.flatnonzero(self.out + self.mut)
        for b in bots:
            t = rng.choice(cand)
            m, o = self.mut[t], self.out[t]
            need, home = m + o + self.inn[t], self.com[t]
            first = int(rng.choice(np.flatnonzero(self.com == home)))
            chosen, inside, pool, anyp = [first], {first}, [], []
            def grow(v):
                nb = self.nb[v]
                anyp.extend(nb.tolist())
                pool.extend(nb[self.com[nb] == home].tolist())
            grow(first)
            while len(chosen) < need:
                for src in (pool, anyp):        # community first, then anywhere
                    v = None
                    for _ in range(200):
                        if not src:
                            break
                        x = src[int(rng.random() * len(src))]
                        if x not in inside:
                            v = x
                            break
                    if v is not None:
                        break
                if v is None:
                    break
                chosen.append(v)
                inside.add(v)
                grow(v)
            c = rng.permutation(chosen)
            yield b, c[:m + o], np.r_[c[:m], c[m + o:]]

    def inject(self, kind, rate, rng, **kw):
        nb = max(1, round(rate * self.n))
        bots = np.arange(self.n, self.n + nb)
        kinds = ["farm", "ring", "spammer", "mimic"]
        parts = zip(kinds, np.array_split(bots, 4)) if kind == "mixed" else [(kind, bots)]
        us, vs = [self.eu], [self.ev]
        for k, bb in parts:
            for b, outs, ins in getattr(self, k)(bb, rng, **kw):
                us += [np.full(len(outs), b), np.asarray(ins, int)]
                vs += [np.asarray(outs, int), np.full(len(ins), b)]
        N = self.n + nb
        return build(np.concatenate(us), np.concatenate(vs), N), np.arange(N) >= self.n


# ----------------------------------------------------------------- runs
def check(path):
    D0 = s.load(path)
    com = s.louvain(D0 | D0.T, np.random.default_rng(0))
    for kind in s.TYPES:
        D, _ = s.inject(D0, kind, 0.1, com, np.random.default_rng(1))
        a = s.all_trust(D, np.random.default_rng(2))
        b = all_trust(sp.csr_matrix(D.astype(float)), np.random.default_rng(2), False)
        print(kind, {x: float(f"{np.abs(a[x] - b[x]).max():.1e}") for x in b if x in a})
    # generators + sparse Louvain end to end: should reproduce the dense AUCs
    inj = Injector(sp.csr_matrix(D0.astype(float)), com)
    for kind in s.TYPES:
        r = []
        for rep in range(10):
            rng = np.random.default_rng([3, rep])
            A, bot = inj.inject(kind, 0.1, rng)
            v = vec(A.sum(1)) > 0
            r.append({x: s.auc(t[v], bot[v]) for x, t in all_trust(A, rng, True).items()})
        print(kind, {x: round(float(np.mean([q[x] for q in r])), 2) for x in r[0]})


def run(path, out):
    A0 = load(path)
    t0 = time.time()
    com = louvain((A0 + A0.T).sign().tocsr(), np.random.default_rng(0))
    inj = Injector(A0, com)
    k0 = vec(A0.sum(1))
    deg0 = inj.mut + inj.out + inj.inn
    print(f"clean: {A0.shape[0]} nodes, {A0.nnz} edges, reciprocity {inj.mut.sum() / A0.nnz:.3f}, "
          f"{com.max() + 1} communities, {(k0 == 0).sum()} without out-edges, "
          f"{(deg0[k0 > 0] <= s.LOW_DEG).mean():.0%} of voters have degree <= {s.LOW_DEG}", flush=True)
    cases = [(k, p, {}) for p in (0.01, 0.10, 0.20) for k in s.TYPES]
    cases += [("farm", .1, {"camo": 5}), ("farm", .1, {"camo": 10}),
              ("ring", .1, {"dens": .3}), ("ring", .1, {"camo": 20}), ("ring", .1, {"dens": .3, "camo": 20}),
              ("spammer", .1, {"back": .3}), ("spammer", .1, {"back": .6})]
    rows, head = [], None
    for ci, (kind, rate, kw) in enumerate(cases):
        res = []
        for rep in range(REPS):
            rng = np.random.default_rng([11, ci, rep])
            A, bot = inj.inject(kind, rate, rng, **kw)
            v = vec(A.sum(1)) > 0
            t = all_trust(A, rng, rep < Z_REPS and rate == .1 and not kw)
            res.append({x: (s.auc(q[v], bot[v]), q[v & bot].mean(), q[v & ~bot].mean()) for x, q in t.items()})
            rows += [[kind, rate, kw, rep, x, *q] for x, q in res[-1].items()]
        if head is None:
            head = [x for x in res[0]]
            print(f"{'AUC':36}" + "".join(f"{x:>17}" for x in head + ["exp(-|z|)", "T (R,d,z)"]))
        mean = lambda x, j: np.mean([r[x][j] for r in res if x in r]) if x in res[0] else np.nan
        sd = max(np.std([r[x][0] for r in res], ddof=1) for x in head)
        print(f"{kind + ' ' + format(rate, '.0%') + ' ' + str(kw or ''):36}"
              + "".join(f"{mean(x, 0):17.2f}" for x in head + ["exp(-|z|)", "T (R,d,z)"])
              + f"  max sd {sd:.3f} | T bots/genuine {mean('T (R,d,farm)', 1):.2f}/{mean('T (R,d,farm)', 2):.2f}", flush=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("type rate options rep signal auc bot_trust genuine_trust".split())
        w.writerows(rows)
    c = all_trust(A0, np.random.default_rng(0), True)
    print("\nclean graph, mean trust by out-degree")
    print(f"{'out-degree':12}{'nodes':>7}" + "".join(f"{x:>17}" for x in list(c)[1:]))
    for lo, hi in [(1, 2), (3, 5), (6, 10), (11, 30), (31, 100), (101, 10**6)]:
        i = (k0 >= lo) & (k0 <= hi)
        print(f"{f'{lo}-{hi}' if hi < 10**6 else f'{lo}+':12}{i.sum():7}" + "".join(f"{c[x][i].mean():17.2f}" for x in list(c)[1:]))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    check(sys.argv[2]) if sys.argv[1] == "check" else run(sys.argv[2], sys.argv[3])

"""Concentrated attackers that hide or exploit the trust formula (rules: results/adaptive_test_plan.md).
Run:  python -I adaptive.py <edge list> <out csv> <reps> <samples>      (reps 0 = self-check only)
"""
import csv
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import higgs
import numpy as np
import scipy.sparse as sp

K, M = higgs.K, ["degree", "PageRank", "trusted followers", "trusted PageRank"]
VARIANTS = ["farm", "farm+pop10", "farm+back10", "ring", "ring+pop10", "ring+back10", "vouch6", "vouch20"]


def attack(g, variant, rate, boosted, rep):
    """Contaminated graph; bots are the last rows. Same boosted accounts for every variant."""
    n, nb = g.n, round(rate * g.n)
    cl = np.random.default_rng([7, rep, boosted]).choice(n, boosted, replace=False)
    rng = np.random.default_rng([8, rep, boosted, round(rate * 1000), VARIANTS.index(variant)])
    b, (kind, _, hide) = np.arange(nb), variant.partition("+")
    E = []                                                     # (follower, followed)
    if kind == "farm":
        for x in b:
            t = rng.choice(cl, rng.integers(1, 4), replace=False)
            E.append((np.full(len(t), n + x), t))
    elif kind == "ring":
        for r in np.array_split(b, int(np.ceil(nb / 25))):
            H = rng.random((len(r), len(r))) < 0.9
            np.fill_diagonal(H, False)
            i, j = np.nonzero(H)
            t = rng.choice(cl, 5, replace=False)
            E += [(n + r[i], n + r[j]), (n + np.repeat(r, 5), np.tile(t, len(r)))]
    else:                                                      # sparse mutual follows, one client each
        for _ in range(int(kind[5:]) // 2):
            c = rng.permutation(nb)
            E += [(n + c, n + np.roll(c, 1)), (n + np.roll(c, 1), n + c)]
        E.append((n + b, rng.choice(cl, nb)))
    if hide:
        src = np.repeat(b, 10)
        if hide == "pop10":                                    # popular accounts, never returned
            t = rng.choice(n, len(src), p=g.kin / g.kin.sum())
        else:                                                  # ordinary active accounts, 30% return it
            t = rng.choice(np.flatnonzero(g.k > 0), len(src))
            y = rng.random(len(src)) < 0.3
            E.append((t[y], n + src[y]))
        E.append((n + src, t))
    u, v = (np.concatenate([e[i] for e in E]) for i in (0, 1))
    C = g.A.tocoo()
    A = sp.csr_matrix((np.ones(C.nnz + len(u), np.float32), (np.r_[C.row, u], np.r_[C.col, v])), shape=(n + nb,) * 2)
    A.sum_duplicates()
    A.data[:] = 1
    return A


def main():
    t0 = time.time()
    g = higgs.Graph(higgs.load(sys.argv[1]))
    out, reps, samples = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    B, C = g.bots("ring", .1, 20, np.random.default_rng(1))    # self-check: full build = incremental build
    full = higgs.Graph(sp.vstack([sp.hstack([g.A, sp.csr_matrix((g.n, B.shape[0]))]), sp.hstack([B, C])]).tocsr().astype(np.float32))
    a, c = g.scores(B, C)[1], full.scores()[1]
    err = max(np.abs(a[m] - c[m]).max() for m in M)
    print(f"{g.n} nodes; self-check difference {err:.1e}", flush=True)
    assert err < 1e-6
    if not reps:
        return
    clean = {m: frozenset(x.tolist()) for m, x in g.seeds().items() if m in M}
    cells = [(v, .1, b) for v in VARIANTS for b in (5, 20, 100)] + [("vouch6", r, 5) for r in (.01, .02, .05)]
    rec = []
    for cell in cells:
        for rep in range(reps):
            T, sc, kin = higgs.Graph(attack(g, *cell, rep)).scores()
            for m in M:
                x = np.lexsort((-kin, -sc[m]))[:K]
                rec.append([*cell, rep, m, (x >= g.n).mean(), T[g.n:].mean() / T[:g.n].mean(),
                            frozenset(x[x < g.n].tolist())])
        print(f"[{time.time() - t0:.0f}s] seeds done {cell}", flush=True)
    sets, rows = list({*clean.values(), *(r[7] for r in rec)}), []
    print(len(sets), "distinct seed sets", flush=True)
    for model in (0.01, "WC"):
        sig = dict(zip(sets, higgs.spreads(g.A, sets, model, samples, 99)))
        print(f"\n[{time.time() - t0:.0f}s] {model}\n{'attack':26}" + "".join(f"{m:>26}" for m in M) + "   bot/user trust")
        for cell in cells:
            s = f"{f'{cell[0]} {cell[1]:.0%} ->{cell[2]}':26}"
            for m in M:
                q = [r for r in rec if tuple(r[:3]) == cell and r[4] == m]
                h = [1 - sig[r[7]] / sig[clean[m]] for r in q]
                rows += [[model, *r[:7], sig[r[7]], x] for r, x in zip(q, h)]
                s += f"{np.mean(h):9.1%} ({np.std(h, ddof=1):.1%}) cap {np.mean([r[5] for r in q]):4.0%}"
            print(s + f"   {np.mean([r[6] for r in q]):.2f}", flush=True)
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "attack", "rate", "boosted", "rep", "method", "capture", "bot_user_trust", "reach", "HRL"]] + rows)
    print("finished", round(time.time() - t0))


if __name__ == "__main__":
    main()

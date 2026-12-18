"""Follow-back attacks at published follow-back rates (rules: results/followback_test_plan.md).
Run:  python -I followback.py check <edge list>
      python -I followback.py <edge list> <out csv> <reps> <samples>
"""
import csv
import os
import pickle
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import higgs
import numpy as np
import scipy.sparse as sp
from targeted import M, seeds, verified

KINDS = [f"{a}@{f}" for a in ("churn", "ring+back", "verified") for f in (3, 13, 20)] + ["few", "few-active"]


def group(g, kind, rep):
    """The 3.3% of active accounts that always follow back."""
    act = np.flatnonzero(g.k > 0)
    p = g.k[act] / g.k[act].sum() if kind == "few-active" else None
    return np.random.default_rng([32, rep, KINDS.index(kind)]).choice(act, round(.033 * len(act)), replace=False, p=p)


def attack(g, kind, rate, boosted, rep):
    """Contaminated graph; bots are the last rows."""
    n, nb = g.n, round(rate * g.n)
    cl = np.random.default_rng([7, rep, boosted]).choice(n, boosted, replace=False)      # as in earlier tests
    rng = np.random.default_rng([31, rep, boosted, KINDS.index(kind)])
    b, (base, _, f) = np.arange(nb), kind.partition("@")
    E, act = [], np.flatnonzero(g.k > 0)
    if base == "ring+back":
        for r in np.array_split(b, int(np.ceil(nb / 25))):
            H = rng.random((len(r), len(r))) < 0.9
            np.fill_diagonal(H, False)
            i, j = np.nonzero(H)
            E += [(n + r[i], n + r[j]), (n + np.repeat(r, 5), np.tile(rng.choice(cl, 5, replace=False), len(r)))]
    else:
        E.append((n + np.repeat(b, 5), np.concatenate([rng.choice(cl, 5, replace=False) for _ in b])))
    src = np.repeat(b, {"verified": 1, "few": 90, "few-active": 90}.get(base, 10))
    t = rng.choice(verified(g, rep) if base == "verified" else act, len(src))
    if f:
        y = rng.random(len(src)) < int(f) / 100
    else:
        y = np.isin(t, group(g, kind, rep))
    E.append((t[y], n + src[y]))
    if base == "ring+back":
        E.append((n + src, t))                                 # these bots keep their follows
    u, v = (np.concatenate([e[i] for e in E]) for i in (0, 1))
    C = g.A.tocoo()
    A = sp.csr_matrix((np.ones(C.nnz + len(u), np.float32), (np.r_[C.row, u], np.r_[C.col, v])), shape=(n + nb,) * 2)
    A.sum_duplicates()
    A.data[:] = 1
    return A


def check(path):
    g = higgs.Graph(higgs.load(path))
    n = g.n
    for kind in KINDS:
        A = attack(g, kind, .1, 20, 0)
        nb, back = A.shape[0] - n, A[:n, n:]
        assert (A[:n, :n] != g.A).nnz == 0 and A.diagonal().sum() == 0
        who = np.unique(back.nonzero()[0])
        if kind.startswith("few"):
            assert np.isin(who, group(g, kind, 0)).all()
        print(f"{kind}: {back.nnz / nb:.2f} genuine followers per bot from {len(who)} accounts, "
              f"which follow {g.k[who].mean() if len(who) else 0:.0f} others on average; {A[n:, :n].nnz / nb:.1f} follows per bot")


def main():
    if sys.argv[1] == "check":
        return check(sys.argv[2])
    t0 = time.time()
    g = higgs.Graph(higgs.load(sys.argv[1]))
    out, reps, samples = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    save = out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def keep(key, make):
        if key not in done:
            done[key] = make()
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        return done[key]
    fs = lambda x: frozenset(x[x < g.n].tolist())
    clean = [{m: fs(x) for m, x in keep(("clean", r), lambda: seeds(g, verified(g, r))).items()} for r in range(reps)]
    print(f"[{time.time() - t0:.0f}s] {g.n} nodes, clean seeds ready", flush=True)
    cells, rec = [(a, .1, b) for a in KINDS for b in (5, 20, 100)], []
    for cell in cells:
        for rep in range(reps):
            for m, x in keep((cell, rep), lambda: seeds(higgs.Graph(attack(g, *cell, rep)), verified(g, rep))).items():
                rec.append([*cell, rep, m, (x >= g.n).mean(), fs(x)])
        print(f"[{time.time() - t0:.0f}s] seeds done {cell}", flush=True)
    sets, rows = list({*(s for c in clean for s in c.values()), *(r[6] for r in rec)}), []
    print(len(sets), "distinct seed sets", flush=True)
    for model in (0.01, "WC"):
        sig = dict(zip(sets, higgs.spreads(g.A, sets, model, samples, 99)))
        print(f"\n[{time.time() - t0:.0f}s] {model}\n{'attack':22}" + "".join(f"{m:>22}" for m in M))
        rows += [[model, "clean", 0, 0, r, m, 0, sig[c[m]], 0] for r, c in enumerate(clean) for m in M]
        for cell in cells:
            line = f"{f'{cell[0]} ->{cell[2]}':22}"
            for m in M:
                q = [r for r in rec if tuple(r[:3]) == cell and r[4] == m]
                h = [1 - sig[r[6]] / sig[clean[r[3]][m]] for r in q]
                rows += [[model, *r[:6], sig[r[6]], x] for r, x in zip(q, h)]
                line += f"{np.mean(h):8.1%} ({np.std(h, ddof=1) if reps > 1 else 0:.1%}) c{np.mean([r[5] for r in q]):4.0%}"
            print(line, flush=True)
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "attack", "rate", "boosted", "rep", "method", "capture", "reach", "HRL"]] + rows)
    print("finished", round(time.time() - t0))


if __name__ == "__main__":
    main()

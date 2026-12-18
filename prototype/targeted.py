"""Attacks aimed at k-shell, LeaderRank and TrustRank (rules: results/targeted_test_plan.md).
Run:  python -I targeted.py check <edge list>
      python -I targeted.py <edge list> <out csv> <reps> <samples>
"""
import csv
import os
import pickle
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import baselines
import higgs
import hrl
import numpy as np
import scipy.sparse as sp

K = higgs.K
M = ["k-shell", "LeaderRank", "TrustRank", "degree", "PageRank", "SDC", "BR-SDC", "trusted followers", "trusted PageRank"]
ATTACKS = ["core", "churn", "churn-low", "verified"]


def verified(g, rep):                                          # same draw as baselines.all_seeds
    return np.random.default_rng([14, rep]).permutation(np.flatnonzero(g.k > 0))[:g.n // 100]


def attack(g, kind, rate, boosted, rep, top):
    """Contaminated graph; bots are the last rows. top = largest coreness of the clean graph."""
    n, nb = g.n, round(rate * g.n)
    cl = np.random.default_rng([7, rep, boosted]).choice(n, boosted, replace=False)      # as in adaptive.attack
    rng = np.random.default_rng([21, rep, boosted, round(rate * 1000), ATTACKS.index(kind)])
    b = np.arange(nb)
    E = [(n + np.repeat(b, 5), np.concatenate([rng.choice(cl, 5, replace=False) for _ in b]))]
    if kind == "core":
        c = min(top + 5, nb - 1)
        t = np.concatenate([rng.choice(nb - 1, c, replace=False) for _ in b])
        src = np.repeat(b, c)
        E.append((n + src, n + t + (t >= src)))                # skip self
    else:
        pool = {"churn": np.flatnonzero(g.k > 0), "churn-low": np.flatnonzero((g.k > 0) & (g.k <= 5)),
                "verified": verified(g, rep)}[kind]
        src = np.repeat(b, 1 if kind == "verified" else 10)
        t, y = rng.choice(pool, len(src)), rng.random(len(src)) < 0.3
        E.append((t[y], n + src[y]))                           # the bot's own follow is withdrawn
    u, v = (np.concatenate([e[i] for e in E]) for i in (0, 1))
    C = g.A.tocoo()
    A = sp.csr_matrix((np.ones(C.nnz + len(u), np.float32), (np.r_[C.row, u], np.r_[C.col, v])), shape=(n + nb,) * 2)
    A.sum_duplicates()
    A.data[:] = 1
    return A


def seeds(g, ver):
    _, sc, kin = g.scores()
    sc = {**sc, "k-shell": hrl.coreness(g.A), "LeaderRank": baselines.leaderrank(g.A), "TrustRank": baselines.trustrank(g.A, ver)}
    return {m: np.lexsort((-kin, -sc[m]))[:K] for m in M}


def check(path):
    g = higgs.Graph(higgs.load(path))
    n, top = g.n, int(hrl.coreness(g.A).max())
    for kind in ATTACKS:
        A = attack(g, kind, .1, 20, 0, top)
        nb = A.shape[0] - n
        assert (A[:n, :n] != g.A).nnz == 0 and A.diagonal().sum() == 0
        assert (np.asarray(A[n:, :n].sum(1)).ravel() == 5).all()
        back, inside = A[:n, n:], A[n:, n:]
        print(f"{kind}: {nb} bots, {back.nnz / nb:.2f} genuine followers per bot, {inside.nnz / nb:.1f} bot follows per bot", end="")
        if kind == "core":
            c = hrl.coreness(A)
            cl = np.random.default_rng([7, 0, 20]).choice(n, 20, replace=False)
            print(f"; clean top coreness {top}, bots at least {c[n:].min():.0f}, boosted at least {c[cl].min():.0f}", end="")
            assert back.nnz == 0 and c[n:].min() > top
        else:
            ok = {"churn": g.k > 0, "churn-low": (g.k > 0) & (g.k <= 5), "verified": np.isin(np.arange(n), verified(g, 0))}[kind]
            assert inside.nnz == 0 and ok[np.unique(back.nonzero()[0])].all()
        print()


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
    top = int(hrl.coreness(g.A).max())
    fs = lambda x: frozenset(x[x < g.n].tolist())
    clean = [{m: fs(x) for m, x in keep(("clean", r), lambda: seeds(g, verified(g, r))).items()} for r in range(reps)]
    print(f"[{time.time() - t0:.0f}s] {g.n} nodes, top coreness {top}, clean seeds ready", flush=True)
    cells = [(a, .1, b) for a in ATTACKS for b in (5, 20, 100)] + [(a, r, 5) for a in ATTACKS for r in (.01, .02, .05)]
    rec = []
    for cell in cells:
        for rep in range(reps):
            for m, x in keep((cell, rep), lambda: seeds(higgs.Graph(attack(g, *cell, rep, top)), verified(g, rep))).items():
                rec.append([*cell, rep, m, (x >= g.n).mean(), fs(x)])
        print(f"[{time.time() - t0:.0f}s] seeds done {cell}", flush=True)
    sets, rows = list({*(s for c in clean for s in c.values()), *(r[6] for r in rec)}), []
    print(len(sets), "distinct seed sets", flush=True)
    for model in (0.01, "WC"):
        sig = dict(zip(sets, higgs.spreads(g.A, sets, model, samples, 99)))
        print(f"\n[{time.time() - t0:.0f}s] {model}\n{'attack':22}" + "".join(f"{m:>22}" for m in M))
        print(f"{'clean reach (people)':22}" + "".join(f"{np.mean([sig[c[m]] for c in clean]):22.0f}" for m in M))
        rows += [[model, "clean", 0, 0, r, m, 0, sig[c[m]], 0] for r, c in enumerate(clean) for m in M]
        for cell in cells:
            line = f"{f'{cell[0]} {cell[1]:.0%} ->{cell[2]}':22}"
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

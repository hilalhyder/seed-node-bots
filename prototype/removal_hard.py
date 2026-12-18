"""Remove suspected bots with a detector that misses the best-hidden bots first (rules: results/removal_hard_test_plan.md).
Run:  python -I removal_hard.py check <edge list>
      python -I removal_hard.py <edge list> <out csv> <reps> <samples>
Same as removal.py except the order in which bots are caught: fewest genuine followers first, then fewest mutual
follows, then the random order removal.py used. Where bots tie (all farm and ring bots), the result equals removal.py's.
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
from removal import DET
from targeted import M, seeds, verified

ATT = [("farm", 20)] + [(a, b) for a in ("few-active", "churn@3", "ring+back@3", "churn@13", "core") for b in (5, 20)]


def build(g, a, b, r, top):
    if a == "core":
        return targeted.attack(g, a, .1, b, r, top)
    if a == "farm":
        import adaptive
        return adaptive.attack(g, a, .1, b, r)
    return followback.attack(g, a, .1, b, r)


def bot_order(A, n, rep):
    """Bots in the order the detector catches them: most obvious first."""
    N = A.shape[0]
    old = np.random.default_rng([52, rep]).permutation(N - n)          # removal.py's random order
    pos = np.empty(N - n, int)
    pos[old] = np.arange(N - n)
    genf = np.asarray(A[:n, n:].sum(0)).ravel()                        # genuine users following each bot
    B = A[n:]
    mut = np.asarray(B.multiply(A[:, n:].T).sum(1)).ravel()            # mutual follows of each bot
    return n + np.lexsort((pos, mut, genf))


def keepers(g, A, det, rep):
    n, N, (catch, wrong) = g.n, A.shape[0], det
    gen = np.random.default_rng([51, rep]).permutation(np.setdiff1d(np.arange(n), verified(g, rep)))
    bots = bot_order(A, n, rep)
    gone = np.r_[gen[:round(wrong / 100 * n)], bots[:round(catch / 100 * (N - n))]]
    return np.setdiff1d(np.arange(N), gone)


def choose(g, A, det, rep):
    ids = keepers(g, A, det, rep)
    S = A if len(ids) == A.shape[0] else A[ids][:, ids].tocsr()
    S.sort_indices()
    ver = np.searchsorted(ids, verified(g, rep))
    return {m: ids[x] for m, x in seeds(higgs.Graph(S), ver).items()}


def check(path):
    import removal
    g = higgs.Graph(higgs.load(path))
    n, top = g.n, int(hrl.coreness(g.A).max())
    for a, b in ATT:
        A = build(g, a, b, 0, top)
        o = bot_order(A, n, 0)
        genf = np.asarray(A[:n, n:].sum(0)).ravel()[o - n]
        assert sorted(o.tolist()) == list(range(n, A.shape[0])) and (np.diff(genf) >= 0).all()
        for det in DET:
            k = keepers(g, A, det, 0)
            assert (k >= n).sum() == A.shape[0] - n - round(det[0] / 100 * (A.shape[0] - n))
        same = (keepers(g, A, (50, 1), 0) == removal.keepers(g, A.shape[0], (50, 1), 0)).all()
        kept = keepers(g, A, (50, 1), 0)
        kb = kept[kept >= n]
        print(f"{a} {b}: genuine followers per bot {genf.mean():.2f}; kept bots at 50% have {np.asarray(A[:n, kb].sum(0)).mean():.2f}, "
              f"caught have {genf[:round(.5 * len(o))].mean():.2f}; same removals as random-miss run: {bool(same)}")
    A = build(g, "farm", 20, 0, top)
    assert (keepers(g, A, (50, 1), 0) == removal.keepers(g, A.shape[0], (50, 1), 0)).all()
    print("farm: identical to removal.py, as required")


def main():
    if sys.argv[1] == "check":
        return check(sys.argv[2])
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
        if ("clean", 0, r, (0, 0)) not in done:
            done["clean", 0, r, (0, 0)] = choose(g, g.A, (0, 0), r)
    store()
    print(f"[{time.time() - t0:.0f}s] {n} nodes, clean seeds ready", flush=True)
    for a, b in ATT:
        for r in range(reps):
            if (a, b, r, DET[-1]) not in done:
                A = build(g, a, b, r, top)
                for det in DET:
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

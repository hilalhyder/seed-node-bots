"""Bot removal before seed choice, on TwiBot-22's real bots (rules: results/twibot22_test_plan.md, "Bot removal").
Same simulated detectors as removal.py (random misses) and removal_hard.py (misses the bots with most genuine followers
first), the same 9 methods (targeted.seeds), and the same IC p as twibot22.py. Input format as in twibot22.py.
Run:  python -I prototype/twibot22_removal.py check <email-Eu-core edge list> <out csv>
      python -I prototype/twibot22_removal.py run <edges> <labels> <out csv> <reps> <samples>
Loss = 1 - reach / reach of the same method's seeds on the clean graph (humans only, nobody removed), so it includes the
cost of wrongly removed humans. Reach is simulated on the clean graph, as everywhere else.
"""
import csv
import os
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import higgs
import removal_hard
import twibot22 as tb
from removal import DET                       # none, 50/1, 50/5 (realistic), 80/1, 90/1, 95/1, 95/5 (optimistic)
from targeted import M, seeds
import numpy as np

KINDS = ("random", "hidden")
WRONG_ONLY = [(0, 1), (0, 5)]                 # no bots caught: the cost of wrong removals alone


def bot_order(A, n, rep, kind):
    if kind == "random":
        return n + np.random.default_rng([52, rep]).permutation(A.shape[0] - n)       # as removal.keepers
    return removal_hard.bot_order(A, n, rep)


def keepers(A, n, det, rep, kind, protect):
    """Ids left after removal: prefixes of fixed orders, so a stronger detector removes a superset."""
    N, (catch, wrong) = A.shape[0], det
    gen = np.random.default_rng([51, rep]).permutation(np.setdiff1d(np.arange(n), protect))
    gone = np.r_[gen[:round(wrong / 100 * n)], bot_order(A, n, rep, kind)[:round(catch / 100 * (N - n))]]
    return np.setdiff1d(np.arange(N), gone)


def choose(A, n, det, rep, kind, ver):
    ids = keepers(A, n, det, rep, kind, ver)
    S = A if len(ids) == A.shape[0] else A[ids][:, ids].tocsr()
    S.sort_indices()
    return {m: ids[x] for m, x in seeds(higgs.Graph(S), np.searchsorted(ids, ver)).items()}


def verdicts(L):
    """L[kind][method][det] = worst mean loss (%) over models. Rules of removal_test_plan.md, plus NOTHING TO PROTECT."""
    out = {}
    for kind, W in L.items():
        for m, w in W.items():
            none, r1, r5 = w[0, 0], w[50, 1], w[50, 5]
            if none < 2:
                v = "NOTHING TO PROTECT"
            elif r1 < 2 and r5 < 2:
                v = "WORKS TODAY"
            elif max(r1, r5) <= none / 2:
                v = "HELPS"
            else:
                v = "NOT ENOUGH"
            need = next((f"{c}/{x}" for c, x in ((50, 1), (80, 1), (90, 1), (95, 1)) if w[c, x] < 2), ">95/1")
            out[kind, m] = (v, need)
    return out


def run(A, n, verified, out, reps, samples):
    t0 = time.time()
    tick = lambda s: print(f"[{time.time() - t0:.0f}s] {s}", flush=True)
    Ah = A[:n][:, :n].tocsr()
    v, rand_v = tb.trust_lists(Ah, verified, n)
    save = out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def keep(key, make):
        if key not in done:
            done[key] = make()
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        return done[key]
    # IC p exactly as twibot22.py chooses it (same seed sets, same simulations)
    base = keep("tb clean", lambda: tb.seeds(Ah, n, 0, (), v, rand_v, {"base"}, {}))
    p, met = keep("p", lambda: tb.choose_p(Ah, [frozenset(x[0].tolist()) for x in base.values()], 20, n))
    tick(f"IC p = {p}" + ("" if met else "  WARNING: no p met the 3% rule"))
    picks = {("clean", (0, 0), 0): keep(("clean", (0, 0), 0), lambda: choose(Ah, n, (0, 0), 0, "random", v))}
    picks[("none", (0, 0), 0)] = keep(("none", (0, 0), 0), lambda: choose(A, n, (0, 0), 0, "random", v))
    tick("clean and no-detector seeds ready")
    for r in range(reps):
        for det in WRONG_ONLY:
            picks["clean", det, r] = keep(("clean", det, r), lambda: choose(Ah, n, det, r, "random", v))
        for kind in KINDS:
            for det in DET[1:]:
                picks[kind, det, r] = keep((kind, det, r), lambda: choose(A, n, det, r, kind, v))
        tick(f"repetition {r}: seeds ready for {len(DET) - 1} detectors x {len(KINDS)} kinds of miss")
    fs = lambda x: frozenset(x[x < n].tolist())
    sets = sorted({fs(x) for d in picks.values() for x in d.values()}, key=sorted)
    rows, L = [], {k: defaultdict(dict) for k in KINDS}
    clean = picks["clean", (0, 0), 0]
    for mo in (p, "WC"):
        name = "WC" if mo == "WC" else f"IC {mo}"
        sig = dict(zip(sets, keep(("sig", str(mo)), lambda: higgs.spreads(Ah, sets, mo, samples, 99))))
        tick(f"{name}: {len(sets)} seed sets simulated")
        loss = lambda m, x: 1 - sig[fs(x)] / sig[fs(clean[m])]
        mean = defaultdict(list)
        for (kind, det, r), d in picks.items():
            for m in M:
                rows.append([name, kind, *det, r, m, (d[m] >= n).mean(), sig[fs(d[m])], loss(m, d[m])])
                mean[kind, det, m].append(100 * loss(m, d[m]))
        for kind in KINDS:
            for m in M:
                for det in DET:
                    x = np.mean(mean["none", det, m] if det == (0, 0) else mean[kind, det, m])
                    L[kind][m][det] = max(L[kind][m].get(det, -np.inf), x)
        print(f"\n{name}: mean loss (%) by detector (caught/wrong); wrong removals alone at 0/1 and 0/5")
        print(f"{'method':20}" + "".join(f"{f'{c}/{w}':>8}" for c, w in DET) + f"{'0/1':>8}{'0/5':>8}   kind")
        for kind in KINDS:
            for m in M:
                vals = [np.mean(mean["none", d, m] if d == (0, 0) else mean[kind, d, m]) for d in DET]
                vals += [np.mean(mean["clean", d, m]) for d in WRONG_ONLY]
                print(f"{m:20}" + "".join(f"{x:8.1f}" for x in vals) + f"   {kind}")
    V = verdicts(L)
    print("\nVERDICTS (worst mean loss over IC and WC; realistic detectors 50/1 and 50/5)")
    print(f"{'method':20}{'no detector':>12}{'random misses':>22}{'need':>8}{'hidden-bot misses':>22}{'need':>8}")
    for m in M:
        print(f"{m:20}{L['random'][m][0, 0]:12.1f}" + "".join(f"{V[k, m][0]:>22}{V[k, m][1]:>8}" for k in KINDS))
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "kind", "caught", "wrong", "rep", "method", "capture", "reach", "loss"]] + rows)
    tick("finished")
    return V, L


def check(path, out):
    e, bot, ver = tb.fake_labels(path)
    A, n, verified = tb.build(e, bot, ver)
    N, Ah = A.shape[0], A[:n][:, :n].tocsr()
    v, rand_v = tb.trust_lists(Ah, verified, n)
    # 1. with no detector, the 9 methods pick exactly what twibot22.py picks
    a = choose(A, n, (0, 0), 0, "random", v)
    b = tb.seeds(A, n, 0, (), v, rand_v, {"base"}, {})
    assert all((a[m] == b[m][0]).all() for m in M)
    c = choose(Ah, n, (0, 0), 0, "random", v)
    assert all((c[m] == tb.seeds(Ah, n, 0, (), v, rand_v, {"base"}, {})[m][0]).all() for m in M)
    print("1. no detector: same seeds as twibot22.py for all 9 methods, contaminated and clean")
    # 2. removal counts, supersets, verified humans never removed, hidden order
    for kind in KINDS:
        for r in range(2):
            gone = {}
            for det in DET:
                k = keepers(A, n, det, r, kind, v)
                g = np.setdiff1d(np.arange(N), k)
                assert (g >= n).sum() == round(det[0] / 100 * (N - n)) and (g < n).sum() == round(det[1] / 100 * n)
                assert not np.isin(v, g).any()
                gone[det] = set(g.tolist())
            assert gone[50, 1] <= gone[80, 1] <= gone[90, 1] <= gone[95, 1] <= gone[95, 5] and gone[50, 1] <= gone[50, 5]
    o = bot_order(A, n, 0, "hidden")
    gf = np.asarray(A[:n, n:].sum(0)).ravel()[o - n]
    assert sorted(o.tolist()) == list(range(n, N)) and (np.diff(gf) >= 0).all()
    k = keepers(A, n, (50, 1), 0, "hidden", v)
    print(f"2. removal counts exact, stronger detectors remove supersets, verified humans kept; hidden-bot detector: caught "
          f"bots have {gf[:round((N - n) / 2)].mean():.1f} genuine followers on average, missed ones "
          f"{np.asarray(A[:n, k[k >= n]].sum(0)).mean():.1f}")
    # 3. full pipeline
    print("3. full pipeline, 14% random labels:")
    run(A, n, verified, out, 2, 20)
    rows = list(csv.DictReader(open(out)))
    reps = 2                                       # models x methods x (clean + none + per rep: wrong-only + detectors)
    expect = 2 * len(M) * (2 + reps * (len(WRONG_ONLY) + len(KINDS) * (len(DET) - 1)))
    assert len(rows) == expect, (len(rows), expect)
    assert all(abs(float(r["loss"])) < 1e-12 for r in rows if r["kind"] == "clean" and r["wrong"] == "0")
    print(f"   {len(rows)} rows as expected; clean reference loses 0\ncode check passed")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2], sys.argv[3])
    else:
        A, n, ver = tb.load(sys.argv[2], sys.argv[3])
        run(A, n, ver, sys.argv[4], int(sys.argv[5]), int(sys.argv[6]))

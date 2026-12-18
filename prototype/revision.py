"""Experiments for the revision (rules: results/kbudget_test_plan.md and results/twibot22_reference_plan.md).
All 13 methods, the same attack generators as the earlier runs, any seed budget k.
Run from the project folder:
  python -I prototype/revision.py calibrate                       TwiBot-22 statistics -> results/twibot22_calibration.npz
  python -I prototype/revision.py check <email-Eu-core edges> <soc-Epinions1 edges>
  python -I prototype/revision.py kbudget <edges> <out csv> <k> <reps> <samples>
  python -I prototype/revision.py reference <edges> <out csv> <reps> <samples>
"""
import csv
import os
import pickle
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive
import baselines
import followback
import higgs
import hrl
import numpy as np
import scipy.sparse as sp
import sparse_signals
import targeted

MODELS = (0.01, "WC")
METHODS = ["degree", "PageRank", "SDC", "BR-SDC", "trusted followers", "trusted PageRank", "k-shell", "LeaderRank",
           "TrustRank", "VoteRank", "Degree Discount", "Betweenness", "Greedy"]
KBUDGET_CELLS = [(a, .1, b) for a in ("farm", "ring", "vouch6", "core", "few-active") for b in (5, 20, 100)]
REFERENCE_CELLS = [("farm", .1, 1000), ("ring", .1, 1000), ("spammer", .1, 0), ("calibrated", .1627, 0)]
CAL = "results/twibot22_calibration.npz"


def set_k(k):
    """The seed budget is a module constant in several places, and a default argument of greedy."""
    for mod in (higgs, baselines, targeted, adaptive):
        mod.K = k
    baselines.greedy.__defaults__ = (k, 100000)


# ---------------------------------------------------------------- seeds: all 13 methods
def seeds13(g, n, rep, base):
    """Top-k per method on graph g (nodes >= n are bots). Same random draws as baselines.all_seeds."""
    K = higgs.K
    baselines.BASE = base
    out = baselines.all_seeds(g, n, rep, MODELS)
    _, sc, kin = g.scores()
    for m in ("degree", "PageRank", "trusted followers", "trusted PageRank"):
        out[m] = np.lexsort((-kin, -sc[m]))[:K]
    return out


# ---------------------------------------------------------------- attacks
def calibrated(g, rate, rep):
    """Bots matched to TwiBot-22: bot share, edge mix, degree distributions, and how strongly bots aim at popular humans."""
    z = np.load(CAL)
    n, m = g.n, g.A.nnz
    rng = np.random.default_rng([51, rep])
    nb = round(rate * n)
    # bot -> human: out-degrees from TwiBot-22's bots, targets ~ (followers + 1)^alpha
    wo = rng.choice(z["bot_out"], nb).astype(float)
    wo = wo if wo.sum() else np.ones(nb)
    nbh = round(float(z["bh"]) * m)
    src = rng.choice(nb, nbh, p=wo / wo.sum())
    kin = g.kin
    top = np.argsort(-kin)[:max(1, n // 100)]
    want = min(0.99, float(z["top_ratio"]) * kin[top].sum() / kin.sum())
    lo, hi = 0.0, 4.0
    for _ in range(50):                                          # share on the top 1% rises with alpha
        a = (lo + hi) / 2
        w = (kin + 1) ** a
        lo, hi = (a, hi) if w[top].sum() / w.sum() < want else (lo, a)
    w = (kin + 1) ** ((lo + hi) / 2)
    tgt = rng.choice(n, nbh, p=w / w.sum())
    # human -> bot: followers ~ accounts they follow, bots ~ TwiBot-22's bot follower counts
    act = np.flatnonzero(g.k > 0)
    nhb = round(float(z["hb"]) * m)
    fol = rng.choice(act, nhb, p=g.k[act] / g.k[act].sum())
    wi = rng.choice(z["bot_in"], nb).astype(float)
    wi = wi if wi.sum() else np.ones(nb)
    rec = rng.choice(nb, nhb, p=wi / wi.sum())
    # bot -> bot: uniform pairs
    nbb = round(float(z["bb"]) * m)
    bu, bv = rng.integers(0, nb, nbb), rng.integers(0, nb, nbb)
    u = np.r_[n + src, fol, n + bu]
    v = np.r_[tgt, n + rec, n + bv]
    keep = u != v
    C = g.A.tocoo()
    A = sp.csr_matrix((np.ones(C.nnz + keep.sum(), np.float32), (np.r_[C.row, u[keep]], np.r_[C.col, v[keep]])),
                      shape=(n + nb,) * 2)
    A.sum_duplicates()
    A.data[:] = 1
    return A


def build(g, cell, rep, top):
    kind, rate, b = cell
    if kind in ("farm", "ring", "vouch6"):
        return adaptive.attack(g, kind, rate, b, rep)
    if kind == "core":
        return targeted.attack(g, "core", rate, b, rep, top)
    if kind == "few-active":
        return followback.attack(g, "few-active", rate, b, rep)
    if kind == "spammer":
        A, _ = sparse_signals.Injector(g.A, None).inject("spammer", rate, np.random.default_rng([41, rep]), back=0.05)
        return A.astype(np.float32).tocsr()
    if kind == "calibrated":
        return calibrated(g, rate, rep)
    raise ValueError(kind)


# ---------------------------------------------------------------- run
def run(path, out, cells, k, reps, samples):
    t0 = time.time()
    set_k(k)
    g = higgs.Graph(higgs.load(path))
    top = int(hrl.coreness(g.A).max())
    save = out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def keep(key, make):
        if key not in done:
            done[key] = make()
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        return done[key]

    clean = [keep(("clean", r), lambda: seeds13(g, g.n, r, g)) for r in range(reps)]
    print(f"[{time.time() - t0:.0f}s] {g.n} nodes, k = {k}, clean seeds ready; top-{k} needs "
          f"{np.sort(g.kin)[-k]:.0f} followers", flush=True)
    fs, rec = lambda x: frozenset(x[x < g.n].tolist()), []
    for cell in cells:
        for rep in range(reps):
            for m, x in keep((cell, rep), lambda: seeds13(higgs.Graph(build(g, cell, rep, top)), g.n, rep, g)).items():
                rec.append([*cell, rep, m, (x >= g.n).mean(), fs(x)])
        print(f"[{time.time() - t0:.0f}s] seeds done {cell}", flush=True)
    cs = [{m: fs(x) for m, x in c.items()} for c in clean]
    sets = list({*(s for c in cs for s in c.values()), *(r[6] for r in rec)})
    print(len(sets), "distinct seed sets", flush=True)
    rows = []
    for model in MODELS:
        sig = dict(zip(sets, higgs.spreads(g.A, sets, model, samples, 99)))
        key = lambda m: ("Greedy", model) if m == "Greedy" else m
        base = {m: np.array([sig[c[key(m)]] for c in cs]) for m in METHODS}
        base["Greedy"][:] = base["Greedy"].mean()
        best = max(b.mean() for b in base.values())
        rows += [[model, "clean", 0, 0, r, m, 0, base[m][r], base[m][r], best, 0.0] for m in METHODS for r in range(reps)]
        print(f"\n[{time.time() - t0:.0f}s] {model}, k = {k}; clean reach % of best: " +
              ", ".join(f"{m} {base[m].mean() / best:.0%}" for m in METHODS), flush=True)
        for cell in cells:
            line = f"  {cell[0]:11s} {cell[1]:.0%} b={cell[2]:<5}"
            for m in METHODS:
                q = [r for r in rec if tuple(r[:3]) == cell and r[4] == key(m)]
                h = [1 - sig[r[6]] / base[m][r[3]] for r in q]
                rows += [[model, *r[:4], m, r[5], sig[r[6]], base[m][r[3]], best, x] for r, x in zip(q, h)]
                line += f" {m[:6]} {np.mean(h):6.1%}"
            print(line, flush=True)
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "attack", "rate", "boosted", "rep", "method", "capture", "reach",
                                  "clean_reach", "best_clean_reach", "HRL"]] + rows)
    print("finished", round(time.time() - t0))


# ---------------------------------------------------------------- TwiBot-22 statistics
def calibrate():
    e = np.loadtxt("data/TwiBot-22/converted/edges.txt", dtype=np.int64)
    L = np.loadtxt("data/TwiBot-22/converted/labels.txt", dtype=np.int64)
    ids, bot = L[:, 0], L[:, 1].astype(bool)
    srt = np.argsort(ids)
    loc = lambda x: srt[np.searchsorted(ids, x, sorter=srt)]
    u, v = loc(e[:, 0]), loc(e[:, 1])
    bu, bv = bot[u], bot[v]
    hh = ~bu & ~bv
    kin_h = np.bincount(v[hh], minlength=len(ids))
    hum = np.flatnonzero(~bot)
    istop = np.zeros(len(ids), bool)
    istop[hum[np.argsort(-kin_h[hum])][:len(hum) // 100]] = True
    mbh = bu & ~bv
    z = dict(rho=bot.sum() / (~bot).sum(), bh=mbh.sum() / hh.sum(), hb=(~bu & bv).sum() / hh.sum(),
             bb=(bu & bv).sum() / hh.sum(), top_ratio=istop[v[mbh]].mean() / istop[v[hh]].mean(),
             bot_out=np.bincount(u[mbh], minlength=len(ids))[bot], bot_in=np.bincount(v[~bu & bv], minlength=len(ids))[bot])
    np.savez(CAL, **z)
    print({k: (round(float(x), 4) if np.ndim(x) == 0 else f"{len(x)} values, mean {x.mean():.2f}") for k, x in z.items()})


def check(small, epinions):
    """Plumbing checks; settings are not changed after them."""
    set_k(10)
    g = higgs.Graph(higgs.load(small))
    s = seeds13(g, g.n, 0, g)
    assert all(len(s[m]) == 10 for m in METHODS if m != "Greedy") and all(len(s["Greedy", mo]) == 10 for mo in MODELS)
    print("k = 10: every method returns 10 seeds")
    n = g.n
    for cell in [("farm", .1, 100), ("ring", .1, 100), ("spammer", .1, 0), ("core", .1, 5), ("few-active", .1, 5)]:
        A = build(g, cell, 0, int(hrl.coreness(g.A).max()))
        assert (A[:n][:, :n] != g.A).nnz == 0, cell
        print(f"  {cell}: {A.shape[0] - n} bots, clean part unchanged")
    set_k(50)                                                   # same seeds as the earlier baselines run
    ge = higgs.Graph(higgs.load(epinions))
    z = np.load(CAL)
    A = calibrated(ge, float(z["rho"]), 0)
    n, nb, m = ge.n, A.shape[0] - ge.n, ge.A.nnz
    B = A.tocoo(); bu, bv = B.row >= n, B.col >= n
    print(f"calibrated on soc-Epinions1: bots per human {nb / n:.3f} (target {float(z['rho']):.3f}); per human edge: "
          f"bot->human {(bu & ~bv).sum() / m:.4f} ({float(z['bh']):.4f}), human->bot {(~bu & bv).sum() / m:.4f} "
          f"({float(z['hb']):.4f}), bot->bot {(bu & bv).sum() / m:.4f} ({float(z['bb']):.4f}) [duplicates removed]")
    top = np.argsort(-ge.kin)[:max(1, n // 100)]; it = np.zeros(n, bool); it[top] = True
    print(f"  bot->human follows on top-1% humans, relative to human follows: "
          f"{it[B.col[bu & ~bv]].mean() / (ge.kin[top].sum() / ge.kin.sum()):.2f} (target {float(z['top_ratio']):.2f})")
    old = pickle.load(open("results/baselines_epinions.csv.partial.pkl", "rb"))[(("farm", .1, 5), 0)]
    new = seeds13(higgs.Graph(adaptive.attack(ge, "farm", .1, 5, 0)), ge.n, 0, ge)
    same = [m for m in old if np.array_equal(np.asarray(old[m]), np.asarray(new[m]))]
    print(f"k = 50 reproduces the earlier baselines seeds for {len(same)} of {len(old)} entries: {sorted(map(str, same))}")
    assert len(same) == len(old)
    print("check passed")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "calibrate":
        calibrate()
    elif mode == "check":
        check(sys.argv[2], sys.argv[3])
    elif mode == "kbudget":
        run(sys.argv[2], sys.argv[3], KBUDGET_CELLS, int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]))
    elif mode == "reference":
        run(sys.argv[2], sys.argv[3], REFERENCE_CELLS, 50, int(sys.argv[4]), int(sys.argv[5]))

"""Real-bot test on TwiBot-22 (rules: results/twibot22_test_plan.md).
Input is generic, so the same code runs on the email-Eu-core code check and on TwiBot-22 once converted:
  edges   one "u v" per line: u follows v (influence runs v -> u), integer ids
  labels  one "id bot verified" per line, 0/1 each; ids missing from the file are not in the graph
Run:  python -I prototype/twibot22.py check <email-Eu-core edge list> <out csv>
      python -I prototype/twibot22.py run <edges> <labels> <out csv> <reps> <samples>
Run from the project folder (the synthetic reference is read from results/).
Nodes are renumbered so humans are 0..n-1 and bots n..N-1, the convention of the earlier runs.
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
import hrl
import lt
from baselines import betweenness, greedy, leaderrank, trustrank, voterank
import numpy as np
import scipy.sparse as sp
from scipy.stats import kendalltau

K, vec = higgs.K, higgs.vec
METHODS = ["degree", "PageRank", "SDC", "trusted followers", "trusted PageRank", "BR-SDC", "k-shell", "LeaderRank",
           "VoteRank", "Degree Discount", "Betweenness", "TrustRank", "Greedy"]
EXTRA = ["TrustRank (random 1%)"]                     # reported, not in tau
RANDOM = {"Betweenness", "Greedy"}                    # need repetitions; all others are deterministic
GREEDY_LIMIT = 6 * 3600                               # seconds for one seed set, else Greedy is dropped
BATCHES = 10                                          # simulations split into batches, for the bootstrap
G3 = ("epinions", "slashdot", "twitter")
REF_ATTACKS = {"farm", "ring", "farm+pop10", "ring+pop10", "vouch6", "vouch20"}


# ---------------------------------------------------------------- data
def build(edges, bot, verified):
    """edges: (m, 2) array of node positions 0..N-1. Returns contaminated A (humans first), n, verified humans."""
    N = len(bot)
    order = np.r_[np.flatnonzero(~bot), np.flatnonzero(bot)]
    pos = np.empty(N, np.int64); pos[order] = np.arange(N)
    e = pos[edges]
    e = e[e[:, 0] != e[:, 1]]
    A = sp.csr_matrix((np.ones(len(e), np.float32), (e[:, 0], e[:, 1])), shape=(N, N))
    A.sum_duplicates(); A.data[:] = 1; A.sort_indices()
    return A, int((~bot).sum()), pos[np.flatnonzero(verified & ~bot)]


def load(edge_path, label_path):
    lab = np.loadtxt(label_path, dtype=np.int64, ndmin=2)
    ids, bot, ver = lab[:, 0], lab[:, 1].astype(bool), lab[:, 2].astype(bool)
    e = np.loadtxt(edge_path, dtype=np.int64, ndmin=2)
    srt = np.argsort(ids)
    loc = lambda x: srt[np.searchsorted(ids, x, sorter=srt)]
    keep = np.isin(e[:, 0], ids) & np.isin(e[:, 1], ids)
    return build(np.c_[loc(e[keep, 0]), loc(e[keep, 1])], bot, ver)


def trust_lists(Ah, verified, n):
    """TrustRank's start set (verified humans who follow someone, else a random 1%) and the random 1% itself."""
    kh = vec(Ah.sum(1))
    v = verified[kh[verified] > 0]
    rand_v = np.random.default_rng([14]).permutation(np.flatnonzero(kh > 0))[:max(1, n // 100)]
    if len(v) < 100:
        print(f"  only {len(v)} verified humans who follow someone: TrustRank falls back to a random 1%")
        v = rand_v
    else:
        print(f"  TrustRank: {len(v)} verified humans who follow someone")
    return v, rand_v


def fake_labels(path):
    """email-Eu-core with a random 14% labelled bot and a random 100 humans verified: for code checks only."""
    e = np.loadtxt(path, dtype=np.int64)
    ids, inv = np.unique(e, return_inverse=True)
    e, N = inv.reshape(-1, 2), len(ids)
    rng = np.random.default_rng(22)
    bot = np.zeros(N, bool); bot[rng.choice(N, round(0.14 * N), replace=False)] = True
    ver = np.zeros(N, bool); ver[rng.choice(np.flatnonzero(~bot), max(100, N // 100), replace=False)] = True
    return e, bot, ver


# ---------------------------------------------------------------- seeds
def until_humans(pick, n):
    """pick(need) -> ordered picks; asks for more until K humans are among them."""
    need = K
    while True:
        x = np.asarray(pick(need))
        h = x[x < n]
        if len(h) >= K or len(x) < need:
            return x[:K], h[:K]
        need += K - len(h)


def seeds(A, n, rep, models, verified, rand_verified, which, timing):
    """Per method: (top K on A, top K humans on A). Nodes >= n are bots."""
    N, At = A.shape[0], A.T.tocsr()
    g = higgs.Graph(A)
    _, sc, kin = g.scores()
    out = {}
    if "base" in which:
        s = {m: sc[k] for m, k in [("degree", "degree"), ("PageRank", "PageRank"), ("SDC", "SDC"),
                                   ("trusted followers", "trusted followers"),
                                   ("trusted PageRank", "trusted PageRank"), ("BR-SDC", "BR-SDC")]}
        s["k-shell"] = hrl.coreness(A)
        s["LeaderRank"] = leaderrank(A)
        s["TrustRank"] = trustrank(A, verified)
        s["TrustRank (random 1%)"] = trustrank(A, rand_verified)
        for m, x in s.items():
            o = np.lexsort((-kin, -x))
            out[m] = (o[:K], o[o < n][:K])
        A64 = A.astype(np.float64)
        out["VoteRank"] = until_humans(lambda need: voterank(A, At, need), n)
        out["Degree Discount"] = until_humans(lambda need: hrl.degree_discount(A64, need), n)
    if "Betweenness" in which:
        src = np.random.default_rng([13, rep]).choice(n, 100, replace=False)
        if N > n:
            src = np.r_[src, np.random.default_rng([12, rep]).choice(np.arange(n, N), max(1, round(100 * (N - n) / n)),
                                                                     replace=False)]
        o = np.lexsort((-kin, -betweenness(A, At, src)))
        out["Betweenness"] = (o[:K], o[o < n][:K])
    for mo in models if "Greedy" in which else ():
        t = time.time()
        out["Greedy", mo] = until_humans(lambda need: greedy(A, mo, np.random.default_rng([15, rep]), need)[0], n)
        timing["Greedy", mo] = max(timing.get(("Greedy", mo), 0), time.time() - t)
    return out


def choose_p(Ah, sets, samples, n):
    for p in (0.01, 0.005, 0.002, 0.001, 0.0005):
        best = higgs.spreads(Ah, sets, p, samples, 5).max()
        print(f"  IC {p}: best clean reach {best:.0f} = {best / n:.2%} of humans", flush=True)
        if best <= 0.03 * n:
            return p, True
    return 0.0005, False


# ---------------------------------------------------------------- synthetic reference
def reference(root="results"):
    """Mean HRL (%) per (model, method) over the common realistic attacks at 10%, three graphs; also min and max cell."""
    D = defaultdict(list)
    for g in G3:
        for src in ("adaptive", "baselines"):
            for r in csv.DictReader(open(f"{root}/{src}_{g}.csv")):
                if r["attack"] in REF_ATTACKS and float(r["rate"]) == 0.1:
                    h = float(r.get("HRL") or r["HRL_or_clean_share"])
                    D[r["model"], r["method"], g, r["attack"], r["boosted"]].append(100 * h)
    M = defaultdict(list)
    for (mo, m, *_), v in D.items():
        M[mo, m].append(np.mean(v))
    return {k: (np.mean(v), min(v), max(v), len(v)) for k, v in M.items()}


# ---------------------------------------------------------------- the test
def tau_b(a, b):
    return kendalltau(a, b, variant="b").statistic


def run(A, n, verified, out, reps, samples, ref=None):
    t0 = time.time()
    tick = lambda s: print(f"[{time.time() - t0:.0f}s] {s}", flush=True)
    N = A.shape[0]
    Ah = A[:n][:, :n].tocsr()                            # clean graph: humans only
    kh = vec(Ah.sum(1))
    tick(f"{N} users, {N - n} bots ({(N - n) / N:.1%}), {A.nnz} follow edges, "
         f"{1 - Ah.nnz / A.nnz:.1%} of edges touch a bot; clean graph {Ah.nnz} edges")
    v, rand_v = trust_lists(Ah, verified, n)
    save = out + ".partial.pkl"
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def keep(key, make):
        if key not in done:
            done[key] = make()
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        return done[key]

    timing = done.setdefault("timing", {})
    # clean seeds of the deterministic methods, then the IC probability (Higgs rule), then the rest
    base_c = keep(("seeds", "clean", "base", 0), lambda: seeds(Ah, n, 0, (), v, rand_v, {"base"}, timing))
    base_x = keep(("seeds", "attacked", "base", 0), lambda: seeds(A, n, 0, (), v, rand_v, {"base"}, timing))
    tick("deterministic seeds ready")
    p, met = keep("p", lambda: choose_p(Ah, [frozenset(x[0].tolist()) for x in base_c.values()], 20, n))
    tick(f"IC p = {p}" + ("" if met else "  WARNING: no p met the 3% rule; the smallest is used"))
    models = (p, "WC")
    rnd = {}
    for r in range(reps):
        for side, G in (("clean", Ah), ("attacked", A)):
            rnd[side, r] = keep(("seeds", side, "random", r),
                                lambda: seeds(G, n, r, models, v, rand_v, {"Betweenness", "Greedy"}, timing))
        tick(f"repetition {r}: Betweenness and Greedy seeds ready")
        done["timing"] = timing
    slow = {mo for (_, mo), s in timing.items() if s > GREEDY_LIMIT}
    print("  Greedy seconds per seed set:", {str(mo): round(s) for (_, mo), s in timing.items()})

    fs = lambda x: frozenset(x[x < n].tolist())
    rec = []                                                         # model, method, rep, capture, set, humans-only set, clean set
    for mo in models + ("LT",):
        for m in METHODS + EXTRA:
            if m == "Greedy" and (mo == "LT" or mo in slow):
                continue
            for r in range(reps if m in RANDOM else 1):
                key = ("Greedy", mo) if m == "Greedy" else m
                src_c = rnd["clean", r] if m in RANDOM else base_c
                src_x = rnd["attacked", r] if m in RANDOM else base_x
                x, h = src_x[key]
                rec.append([mo, m, r, (x >= n).mean(), fs(x), fs(h), fs(src_c[key][0])])
    sig = {}
    for mo in models + ("LT",):
        sets = sorted({s for q in rec if q[0] == mo for s in q[4:7]}, key=sorted)
        per = max(1, samples // BATCHES)
        R = np.array([keep(("sig", str(mo), b), lambda: (lt.spreads_lt(Ah, sets, per, 99 + b) if mo == "LT" else
                                                         higgs.spreads(Ah, sets, mo, per, 99 + b)))
                      for b in range(BATCHES)])                    # batches x sets
        sig[mo] = dict(zip(sets, R.T))
        tick(f"{mo} simulated: {len(sets)} sets, {BATCHES} x {per} simulations")

    def table(mo, bidx=None, ridx=None):
        """Mean HRL per method; bidx resamples simulation batches, ridx resamples repetitions."""
        S = lambda s: sig[mo][s].mean() if bidx is None else sig[mo][s][bidx].mean()
        out = {}
        for m in METHODS + EXTRA:
            q = [x for x in rec if x[0] == mo and x[1] == m]
            if not q:
                continue
            if m == "Greedy":
                clean = np.mean([S(x[6]) for x in q])               # as in baselines.py
                hs = [1 - S(x[4]) / clean for x in q]
            else:
                hs = [1 - S(x[4]) / S(x[6]) for x in q]
            if ridx is not None and len(hs) > 1:
                hs = [hs[i % len(hs)] for i in ridx]
            out[m] = 100 * np.mean(hs)
        return out

    rows, verdicts = [], {}
    rng = np.random.default_rng(7)
    for mo in models + ("LT",):
        name = "LT" if mo == "LT" else "WC" if mo == "WC" else f"IC {mo}"
        H = table(mo)
        best = max(sig[mo][x[6]].mean() for x in rec if x[0] == mo)
        print(f"\n{name}\n{'method':24}{'HRL':>8}{'displ.':>8}{'capture':>9}{'clean % best':>14}{'synthetic mean [min, max]':>30}")
        refk = "0.01" if mo == p else str(mo)
        for m in H:
            q = [x for x in rec if x[0] == mo and x[1] == m]
            d = 100 * np.mean([1 - sig[mo][x[5]].mean() / sig[mo][x[6]].mean() for x in q])
            c = np.mean([sig[mo][x[6]].mean() for x in q]) / best
            rf = ref.get((refk, m)) if ref and mo != "LT" else None
            print(f"{m:24}{H[m]:8.1f}{d:8.1f}{100 * np.mean([x[3] for x in q]):8.0f}%{c:13.1%}"
                  + (f"{rf[0]:14.1f} [{rf[1]:.1f}, {rf[2]:.1f}]" if rf else ""))
            rows += [[name, m, x[2], x[3], sig[mo][x[4]].mean(), sig[mo][x[5]].mean(), sig[mo][x[6]].mean(),
                      1 - sig[mo][x[4]].mean() / sig[mo][x[6]].mean()] for x in q]
        if mo == "LT" or not ref:
            continue
        ms = [m for m in METHODS if m in H and (refk, m) in ref]
        inf = sum(H[m] >= 2 for m in ms)
        t = tau_b([H[m] for m in ms], [ref[refk, m][0] for m in ms])
        boot = []
        for _ in range(1000):
            b = rng.integers(0, BATCHES, BATCHES)
            ri = rng.integers(0, reps, reps)
            Hb = table(mo, b, ri)
            boot.append(tau_b([Hb[m] for m in ms], [ref[refk, m][0] for m in ms]))
        lo, hi = np.nanpercentile(boot, [2.5, 97.5])
        verdicts[name] = (inf, t)
        print(f"methods in tau: {len(ms)}; with HRL >= 2%: {inf}; tau-b = {t:.2f} (95% bootstrap {lo:.2f} to {hi:.2f})")
        tw, mt = trust_rule(H, sig[mo], rec, mo, best)
        print(f"case study: trusted PageRank {tw['trusted PageRank']}, trusted followers {tw['trusted followers']}")
    if verdicts:
        (i1, t1), (i2, t2) = verdicts.values()
        if i1 < 3 and i2 < 3:
            v = "INCONCLUSIVE"
        elif i1 < 3 or i2 < 3:                                   # one model informative: judged on it alone
            v = "AGREES IN PART" if (t2 if i1 < 3 else t1) > 0.6 else "DISAGREES"
        elif t1 > 0.6 and t2 > 0.6:
            v = "AGREES"
        elif t1 > 0.6 or t2 > 0.6 or (t1 > 0.3 and t2 > 0.3):
            v = "AGREES IN PART"
        else:
            v = "DISAGREES"
        print(f"\nVERDICT: {v}   " + ", ".join(f"{k}: {i} informative methods, tau {t:.2f}" for k, (i, t) in verdicts.items()))
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "method", "rep", "capture", "reach", "reach_if_bots_skipped", "clean_reach",
                                  "HRL"]] + rows)
    tick("finished")
    return verdicts


def trust_rule(H, s, rec, mo, best):
    res = {}
    for a, b in (("trusted PageRank", "PageRank"), ("trusted followers", "degree")):
        c = np.mean([s[x[6]].mean() for x in rec if x[0] == mo and x[1] == a]) / best
        if H[b] < 2:
            res[a] = f"not testable ({b} loses {H[b]:.1f}%)"
        else:
            ok = H[a] < H[b] / 3 and c >= 0.95
            res[a] = f"{'PROTECTS' if ok else 'does not protect'} ({H[a]:.1f}% vs {H[b]:.1f}%, clean {c:.1%} of best)"
    return res, None


# ---------------------------------------------------------------- code check
def check(path, out):
    e, bot, ver = fake_labels(path)
    A, n, verified = build(e, bot, ver)

    # 1. renumbering: the clean graph is exactly the follow graph among humans
    hum = np.flatnonzero(~bot)
    ref = set(map(tuple, e[~bot[e[:, 0]] & ~bot[e[:, 1]] & (e[:, 0] != e[:, 1])].tolist()))
    Ah = A[:n][:, :n].tocoo()
    assert set(zip(hum[Ah.row].tolist(), hum[Ah.col].tolist())) == ref, "clean graph differs"
    assert A.nnz == len({(a, b) for a, b in e.tolist() if a != b})
    print(f"1. renumbering: clean graph = follow graph among humans ({Ah.nnz} edges); contaminated graph keeps all {A.nnz}")

    # 2. tau-b against scipy's definition on ties, and the reference table is complete
    a, b = [1, 2, 2, 3, 5], [2, 1, 3, 3, 4]
    assert abs(tau_b(a, b) - kendalltau(a, b).statistic) < 1e-12
    R = reference()
    miss = [(mo, m) for mo in ("0.01", "WC") for m in METHODS if (mo, m) not in R]
    print(f"2. synthetic reference: {len(R)} (model, method) entries; missing {miss or 'none'}; "
          f"cells per entry {sorted({x[3] for x in R.values()})}")
    assert not miss

    # 3. with no bots, every method loses nothing
    Ac = A[:n][:, :n].tocsr()
    print("3. no-bot run (every HRL must be 0):")
    run(Ac, n, verified, out + ".nobots.csv", 2, 20, None)
    for r in csv.DictReader(open(out + ".nobots.csv")):
        assert abs(float(r["HRL"])) < 1e-12 and float(r["capture"]) == 0, r
    print("   all HRL 0, no capture")

    # 4. the full pipeline on 14% random "bots"
    print("4. full pipeline, 14% random labels:")
    run(A, n, verified, out, 2, 20, R)
    print("code check passed")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2], sys.argv[3])
    else:
        A, n, ver = load(sys.argv[2], sys.argv[3])
        run(A, n, ver, sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), reference())

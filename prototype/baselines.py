"""Remaining baselines on the adaptive-attack graphs (rules: results/baselines_test_plan.md).
Run:  python -I baselines.py check
      python -I baselines.py <edge list> <out csv> <reps> <samples>
"""
import csv
import os
import pickle
import sys
import time
from collections import deque
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive
import higgs
import hrl
import numpy as np
import scipy.sparse as sp

K, vec = higgs.K, higgs.vec
M = ["SDC", "BR-SDC", "k-shell", "LeaderRank", "VoteRank", "Degree Discount", "Betweenness", "TrustRank", "Greedy"]


def leaderrank(A):
    A = A.astype(np.float64)
    n, k = A.shape[0], vec(A.sum(1))
    P, x, g = (sp.diags(1 / (k + 1)) @ A).T.tocsr(), np.ones(A.shape[0]), 0.0
    for _ in range(1000):
        y, h = P @ x + g / n, (x / (k + 1)).sum()
        done = np.abs(y - x).sum() + abs(h - g) < 1e-9 * n
        x, g = y, h
        if done:
            break
    return x + g / n


def trustrank(A, verified, d=0.85):
    A = A.astype(np.float64)
    n, k = A.shape[0], vec(A.sum(1))
    P, t = (sp.diags(1 / np.maximum(k, 1)) @ A).T.tocsr(), np.zeros(n)
    t[verified] = 1 / len(verified)
    x = t
    for _ in range(200):
        y = d * (P @ x + x[k == 0].sum() * t) + (1 - d) * t
        done = np.abs(y - x).sum() < 1e-10
        x = y
        if done:
            break
    return x


def voterank(A, At, need):
    """Followers vote for the accounts they follow; voters of an elected account lose 1/(mean degree)."""
    va, score, fol = np.ones(A.shape[0]), vec(A.sum(0)).astype(float), vec(A.sum(0))
    cut, picks, row = A.shape[0] / A.nnz, [], lambda X, i: X.indices[X.indptr[i]:X.indptr[i + 1]]
    alive = np.ones(len(va), bool)
    for _ in range(need):
        top = np.flatnonzero(alive & (score >= score[alive].max() - 1e-9))
        v = int(top[np.argmax(fol[top])])
        picks.append(v)
        alive[v] = False
        lost = {v: va[v]}
        for u in row(At, v):
            if u != v:
                lost[u] = min(va[u], cut)
        u = np.fromiter(lost, int)
        dv = np.fromiter(lost.values(), float)
        va[u] -= dv
        score -= A[u].T @ dv
    return np.array(picks)


def betweenness(A, At, sources, batch=25):
    """Brandes dependencies summed over source nodes, along follow edges."""
    n, out = A.shape[0], np.zeros(A.shape[0])
    for i in range(0, len(sources), batch):
        s = sources[i:i + batch]
        j = np.arange(len(s))
        sig = np.zeros((n, len(s)), np.float64); sig[s, j] = 1
        seen, front, levels = sig > 0, sig, [sig > 0]
        while True:
            nxt = At @ front
            nxt[seen] = 0
            if not nxt.any():
                break
            new = nxt > 0
            seen |= new
            sig += nxt
            levels.append(new)
            front = nxt
        dep = np.zeros_like(sig)
        for l in range(len(levels) - 1, 0, -1):
            c = np.where(levels[l], (1 + dep) / np.where(sig > 0, sig, 1), 0)
            dep += np.where(levels[l - 1], sig * (A @ c), 0)
        dep[s, j] = 0
        out += dep.sum(1)
    return out


def rr_sets(A, model, count, rng):
    """(set id, node) pairs: node reaches the set's random root. u is reached through accounts it follows."""
    n, k, ptr = A.shape[0], np.diff(A.indptr), A.indptr.astype(np.int64)
    sid, node = np.arange(count), rng.integers(0, n, count)
    seen = sid.astype(np.int64) * n + node
    fs, fu = sid, node
    while len(fs):
        kk = k[fu]
        c = rng.binomial(kk, np.where(kk > 0, 1 / np.maximum(kk, 1), 0) if model == "WC" else model)
        s, u = np.repeat(fs, c), np.repeat(fu, c)
        if not len(s):
            break
        # c distinct follows per node: draw, then redraw duplicates within the same (frontier row)
        r = np.repeat(np.arange(len(fs)), c).astype(np.int64)
        pick = (rng.random(len(s)) * k[u]).astype(np.int64)
        while True:
            key = r * (int(k.max()) + 1) + pick
            o = np.argsort(key, kind="stable")
            dup = np.zeros(len(s), bool)
            dup[o[1:]] = key[o[1:]] == key[o[:-1]]
            if not dup.any():
                break
            pick[dup] = (rng.random(dup.sum()) * k[u[dup]]).astype(np.int64)
        v = A.indices[ptr[u] + pick]
        new = np.setdiff1d(s.astype(np.int64) * n + v, seen)
        seen = np.concatenate([seen, new])
        fs, fu = new // n, new % n
    return seen // n, seen % n


def greedy(A, model, rng, need=K, count=100000):
    s, v = rr_sets(A, model, count, rng)
    R = sp.csr_matrix((np.ones(len(s), np.int32), (v, s)), shape=(A.shape[0], count))
    Rt, gain, live, picks = R.T.tocsr(), vec(R.sum(1)).astype(np.int64), np.ones(count, bool), []
    for _ in range(need):
        b = int(np.argmax(gain))
        picks.append(b)
        c = R.indices[R.indptr[b]:R.indptr[b + 1]]
        c = c[live[c]]
        live[c] = False
        gain -= vec(Rt[c].sum(0)).astype(np.int64)
    return np.array(picks), len(s) / count


def all_seeds(g, n, rep, models):
    """Top-k per method; g is the (attacked) graph, nodes >= n are bots."""
    A, At, N = g.A, g.At, g.n
    _, sc, kin = g.scores()
    rng = np.random.default_rng([12, rep])
    sources = np.random.default_rng([13]).choice(n, 100, replace=False)
    if N > n:
        sources = np.r_[sources, rng.choice(np.arange(n, N), max(1, round(100 * (N - n) / n)), replace=False)]
    verified = np.random.default_rng([14, rep]).permutation(np.flatnonzero(BASE.k > 0))[:n // 100]
    s = {"SDC": sc["SDC"], "BR-SDC": sc["BR-SDC"], "k-shell": hrl.coreness(A), "LeaderRank": leaderrank(A),
         "Betweenness": betweenness(A, At, sources), "TrustRank": trustrank(A, verified)}
    out = {m: np.lexsort((-kin, -x))[:K] for m, x in s.items()}
    out["VoteRank"] = voterank(A, At, K)
    out["Degree Discount"] = hrl.degree_discount(A.astype(np.float64), K)
    for mo in models:
        out["Greedy", mo] = greedy(A, mo, rng)[0]
    return out


def check():
    rng = np.random.default_rng(0)
    n = 60
    D = (rng.random((n, n)) < .08).astype(np.float32)
    np.fill_diagonal(D, 0)
    A = sp.csr_matrix(D)
    ref = np.zeros(n)                                          # textbook Brandes
    nb = [np.flatnonzero(D[i]) for i in range(n)]
    for s in range(n):
        S, P, sig, dist, Q = [], [[] for _ in range(n)], np.zeros(n), np.full(n, -1), deque([s])
        sig[s], dist[s] = 1, 0
        while Q:
            x = Q.popleft(); S.append(x)
            for w in nb[x]:
                if dist[w] < 0:
                    dist[w] = dist[x] + 1; Q.append(w)
                if dist[w] == dist[x] + 1:
                    sig[w] += sig[x]; P[w].append(x)
        de = np.zeros(n)
        for w in S[::-1]:
            for x in P[w]:
                de[x] += sig[x] / sig[w] * (1 + de[w])
            if w != s:
                ref[w] += de[w]
    print("betweenness error %.1e" % np.abs(betweenness(A, A.T.tocsr(), np.arange(n)) - ref).max())
    va, picks = np.ones(n), []                                 # plain VoteRank
    cut = n / D.sum()
    for _ in range(10):
        sc = D.T @ va
        sc[picks] = -1
        top = np.flatnonzero(sc >= sc.max() - 1e-9)
        v = top[np.argmax(D.sum(0)[top])]
        picks.append(int(v))
        va[np.flatnonzero(D[:, v])] = np.maximum(va[np.flatnonzero(D[:, v])] - cut, 0)
        va[v] = 0
    print("VoteRank same picks:", picks == voterank(A, A.T.tocsr(), 10).tolist())
    G = np.zeros((n + 1, n + 1)); G[:n, :n] = D; G[n, :n] = 1; G[:n, n] = 1
    w, V = np.linalg.eig((G / G.sum(1, keepdims=True)).T)
    z = np.real(V[:, np.argmax(np.real(w))]); z *= n / z.sum()
    print("LeaderRank error %.1e" % np.abs(leaderrank(A) - z[:n] - z[n] / n).max())
    t = np.zeros(n); t[[3, 9]] = .5
    k = D.sum(1); W = np.where(k[:, None] > 0, D / np.maximum(k, 1)[:, None], t)
    print("TrustRank error %.1e" % np.abs(trustrank(A, np.array([3, 9])) - .15 * np.linalg.solve(np.eye(n) - .85 * W.T, t)).max())
    for mo in (.2, "WC"):
        s, v = rr_sets(A, mo, 200000, np.random.default_rng(1))
        est = np.bincount(v, minlength=n) * n / 200000
        sim = higgs.spreads(A, [frozenset([i]) for i in range(n)], mo, 20000, 3)
        print(f"reverse-reachable reach vs simulation, {mo}: largest gap {np.abs(est / sim - 1).max():.1%}")


def main():
    global BASE
    if sys.argv[1] == "check":
        return check()
    t0 = time.time()
    BASE = g = higgs.Graph(higgs.load(sys.argv[1]))
    out, reps, samples, models = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), (0.01, "WC")
    save = out + ".partial.pkl"                                 # finished work, so a stopped run can resume
    done = pickle.load(open(save, "rb")) if os.path.exists(save) else {}

    def keep(key, make):
        if key not in done:
            done[key] = make()
            with open(save + ".tmp", "wb") as f:
                pickle.dump(done, f)
            os.replace(save + ".tmp", save)
        return done[key]
    clean = [keep(("clean", r), lambda: all_seeds(g, g.n, r, models)) for r in range(reps)]
    print(f"[{time.time() - t0:.0f}s] {g.n} nodes, clean seeds ready", flush=True)
    cells = [(v, .1, b) for v in adaptive.VARIANTS for b in (5, 20, 100)] + [("vouch6", r, 5) for r in (.01, .02, .05)]
    fs, rec = lambda x: frozenset(x[x < g.n].tolist()), []
    for cell in cells:
        for rep in range(reps):
            for m, x in keep((cell, rep), lambda: all_seeds(higgs.Graph(adaptive.attack(g, *cell, rep)), g.n, rep, models)).items():
                rec.append([*cell, rep, m, (x >= g.n).mean(), fs(x)])
        print(f"[{time.time() - t0:.0f}s] seeds done {cell}", flush=True)
    ref = {m: fs(np.lexsort((-g.kin, -x))[:K]) for m, x in g.scores()[1].items()}   # for "best clean method"
    cs = [{m: fs(x) for m, x in c.items()} for c in clean]
    sets, rows = list({*ref.values(), *(s for c in cs for s in c.values()), *(r[6] for r in rec)}), []
    print(len(sets), "distinct seed sets", flush=True)
    for model in models:
        sig = dict(zip(sets, higgs.spreads(g.A, sets, model, samples, 99)))
        key = lambda m: ("Greedy", model) if m == "Greedy" else m
        base = {m: np.array([sig[c[key(m)]] for c in cs]) for m in M}
        base["Greedy"][:] = base["Greedy"].mean()
        best = max([sig[s] for s in ref.values()] + [b.mean() for b in base.values()])
        print(f"\n[{time.time() - t0:.0f}s] {model}\n{'attack':24}" + "".join(f"{m:>22}" for m in M))
        print(f"{'clean reach, % of best':24}" + "".join(f"{base[m].mean() / best:22.1%}" for m in M))
        rows += [[model, "clean", 0, 0, r, m, 0, base[m][r], base[m][r] / best] for m in M for r in range(reps)]
        for cell in cells:
            line = f"{f'{cell[0]} {cell[1]:.0%} ->{cell[2]}':24}"
            for m in M:
                q = [r for r in rec if tuple(r[:3]) == cell and r[4] == key(m)]
                h = [1 - sig[r[6]] / base[m][r[3]] for r in q]
                rows += [[model, *r[:4], m, r[5], sig[r[6]], x] for r, x in zip(q, h)]
                line += f"{np.mean(h):8.1%} ({np.std(h, ddof=1) if reps > 1 else 0:.1%}) c{np.mean([r[5] for r in q]):4.0%}"
            print(line, flush=True)
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows([["model", "attack", "rate", "boosted", "rep", "method", "capture", "reach", "HRL_or_clean_share"]] + rows)
    print("finished", round(time.time() - t0))


if __name__ == "__main__":
    main()

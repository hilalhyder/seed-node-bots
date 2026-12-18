"""Which structural signals separate injected bots from genuine users?

Prototype for BR-SDC on email-Eu-core. Convention: A[u, v] = True means
u follows v (here: u emailed v). Every signal is computed on the contaminated
graph only; bot labels are used solely for scoring.

Run:  python -I signals.py <edge list> <output directory>
"""
import csv
import site
import sys
from pathlib import Path

sys.path.append(site.getusersitepackages())  # skipped by python -I

import numpy as np
from scipy.stats import rankdata

KAPPA, EPS = 1.0, 0.1      # reciprocity smoothing and floor
LOW_DEG = 5                # "low-degree follower" cut-off in the farm signal
RATES = [0.01, 0.05, 0.10, 0.20]
TYPES = ["farm", "ring", "spammer", "mimic", "mixed"]
REPS = 10


# ---------------------------------------------------------------- graph
def load(path):
    e = np.loadtxt(path, dtype=int)
    n = e.max() + 1
    A = np.zeros((n, n), dtype=bool)
    A[e[:, 0], e[:, 1]] = True
    np.fill_diagonal(A, False)
    keep = A.any(0) | A.any(1)          # drop nodes left with no edges
    return A[np.ix_(keep, keep)]


def louvain(U, rng):
    """Louvain communities of a symmetric boolean adjacency matrix."""
    W = U.astype(float)
    label = np.arange(len(W))
    while True:
        n, deg, two_m = len(W), W.sum(1), W.sum()
        com, tot = np.arange(n), deg.copy()
        improved = False
        for _ in range(50):
            moved = False
            for i in rng.permutation(n):
                c = com[i]
                tot[c] -= deg[i]
                links = np.bincount(com, weights=W[i], minlength=n)
                links[c] -= W[i, i]
                gain = links - deg[i] * tot / two_m
                best = int(np.argmax(gain))
                if gain[best] <= gain[c] + 1e-9:
                    best = c
                com[i] = best
                tot[best] += deg[i]
                moved |= best != c
            improved |= moved
            if not moved:
                break
        _, com = np.unique(com, return_inverse=True)
        label = com[label]
        if not improved:
            return label
        P = np.eye(com.max() + 1)[com]
        W = P.T @ W @ P


# ----------------------------------------------------------- generators
def add_farm(A, g, bots, com, rng):
    """Each bot follows 1-3 clients; about one client per 10 bots."""
    clients = rng.choice(g, max(3, len(bots) // 10), replace=False)
    for b in bots:
        A[b, rng.choice(clients, rng.integers(1, 4), replace=False)] = True


def add_ring(A, g, bots, com, rng):
    """Near-cliques of up to 25 bots, each boosting the same 5 targets."""
    for ring in np.array_split(bots, int(np.ceil(len(bots) / 25))):
        A[np.ix_(ring, ring)] = rng.random((len(ring), len(ring))) < 0.9
        A[np.ix_(ring, rng.choice(g, 5, replace=False))] = True
    A[bots, bots] = False


def add_spammer(A, g, bots, com, rng):
    """20-50 follows by preferential attachment; 5% are followed back."""
    p = A[np.ix_(g, g)].sum(0) + 1.0
    p /= p.sum()
    for b in bots:
        t = rng.choice(g, rng.integers(20, 51), replace=False, p=p)
        A[b, t] = True
        A[t[rng.random(len(t)) < 0.05], b] = True


def add_mimic(A, g, bots, com, rng):
    """Copy a real user's mutual/out-only/in-only edge counts and place the
    edges by triadic closure inside one community."""
    G = A[np.ix_(g, g)].copy()
    U = G | G.T
    mutual = (G & G.T).sum(1)
    out_only, in_only = G.sum(1) - mutual, G.sum(0) - mutual
    cand = np.flatnonzero(G.any(1))
    for b in bots:
        t = rng.choice(cand)
        need = mutual[t] + out_only[t] + in_only[t]
        member = com == com[t]
        chosen = [rng.choice(np.flatnonzero(member))]
        reach = U[chosen[0]].astype(float)       # edges into chosen set
        while len(chosen) < need:
            w = reach * member
            w[chosen] = 0
            if w.sum() == 0:                     # community exhausted
                w = reach.copy()
                w[chosen] = 0
            if w.sum() == 0:
                break
            v = rng.choice(len(g), p=w / w.sum())
            chosen.append(v)
            reach += U[v]
        c = g[rng.permutation(chosen)]
        m, o = mutual[t], out_only[t]
        A[b, c[:m + o]] = True
        A[np.r_[c[:m], c[m + o:]], b] = True


def inject(A0, kind, rate, com, rng):
    n = len(A0)
    nb = max(1, round(rate * n))
    A = np.zeros((n + nb, n + nb), dtype=bool)
    A[:n, :n] = A0
    g, bots = np.arange(n), np.arange(n, n + nb)
    fns = {"farm": add_farm, "ring": add_ring,
           "spammer": add_spammer, "mimic": add_mimic}
    parts = [(kind, bots)] if kind != "mixed" else zip(fns, np.array_split(bots, 4))
    for k, b in parts:
        if len(b):
            fns[k](A, g, b, com, rng)
    return A, np.arange(n + nb) >= n


# -------------------------------------------------------------- signals
def reciprocity(A, kappa=KAPPA, eps=EPS):
    k, m = A.sum(1), (A & A.T).sum(1)
    raw = np.where(k > 0, m / np.maximum(k, 1), 1.0)
    rbar = m.sum() / k.sum()
    if rbar == 0:
        return raw, np.ones(len(A))
    R = eps + (1 - eps) * np.minimum(1, (m + kappa * rbar) / (k + kappa) / rbar)
    return raw, R


def redundancy(A):
    F = A.astype(np.float32)
    inter = F @ F.T
    k = F.sum(1)
    J = inter / np.maximum(k[:, None] + k[None, :] - inter, 1)
    return (J * F).sum(1) / np.maximum(k, 1)


def surprise(A, rng):
    U = A | A.T
    F = U.astype(np.float32)
    deg = F.sum(1)
    tri = ((F @ F) * F).sum(1)
    c = tri / np.maximum(deg * (deg - 1), 1)
    x = np.log((deg + 1) / (c + 0.01))
    com, z = louvain(U, rng), np.zeros(len(A))
    for q in np.unique(com):
        i = com == q
        dev = x[i] - np.median(x[i])
        z[i] = dev / max(1.4826 * np.median(np.abs(dev)), 0.1)
    return z


def farm_edges(A):
    """W[u, v] < 1 only for unreturned follows by low-degree accounts, scaled
    by the share of v's followers that look the same."""
    low = (A | A.T).sum(1) <= LOW_DEG
    weak = A & ~A.T & low[:, None]
    share = weak.sum(0) / np.maximum(A.sum(0), 1)
    W = np.where(weak, 1 - share[None, :], 1.0)
    trust = np.where(A, W, 0).sum(1) / np.maximum(A.sum(1), 1)
    return np.where(A.any(1), trust, 1.0)


def all_trust(A, rng):
    """Every entry is a trust value: higher means more genuine-looking."""
    raw, R = reciprocity(A)
    D = 1 - redundancy(A)
    Z = np.exp(-np.abs(surprise(A, rng)))
    Fm = farm_edges(A)
    return {"degree (control)": (A | A.T).sum(1).astype(float),
            "raw r": raw, "smoothed R": R, "1-d": D, "exp(-|z|)": Z,
            "farm": Fm, "T (R,d,z)": R * D * Z, "T (R,d,farm)": R * D * Fm,
            "T (all 4)": R * D * Z * Fm}


def auc(trust, bot):
    """P(random genuine node is trusted more than a random bot)."""
    r = rankdata(trust)
    ng, nb = (~bot).sum(), bot.sum()
    return (r[~bot].sum() - ng * (ng + 1) / 2) / (ng * nb)


# ----------------------------------------------------------------- main
def main():
    A0, out = load(sys.argv[1]), Path(sys.argv[2])
    n = len(A0)
    com = louvain(A0 | A0.T, np.random.default_rng(0))
    k0 = A0.sum(1)
    print(f"clean graph: {n} nodes, {A0.sum()} edges, reciprocity "
          f"{(A0 & A0.T).sum() / A0.sum():.3f}, {com.max() + 1} communities, "
          f"{(k0 == 0).sum()} nodes with no out-edges")

    rows, kap = [], []
    for kind in TYPES:
        for rate in RATES:
            for rep in range(REPS):
                rng = np.random.default_rng([TYPES.index(kind), int(rate * 100), rep])
                A, bot = inject(A0, kind, rate, com, rng)
                voter = A.any(1)        # only nodes that cast votes matter
                for name, t in all_trust(A, rng).items():
                    t, b = t[voter], bot[voter]
                    rows.append([kind, rate, rep, name, auc(t, b),
                                 t[b].mean(), t[~b].mean()])
                if rate == 0.10:
                    for kp in (0.5, 1, 2, 5):
                        R = reciprocity(A, kappa=kp)[1][voter]
                        b = bot[voter]
                        kap.append([kind, kp, auc(R, b), R[b].mean(), R[~b].mean()])

    with open(out / "signal_auc.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("type rate rep signal auc bot_trust genuine_trust".split())
        w.writerows(rows)

    names = list(dict.fromkeys(r[3] for r in rows))
    get = lambda k, p, s, c: np.array([r[c] for r in rows if r[0] == k and r[1] == p and r[3] == s])
    for p in RATES:
        print(f"\nAUC at {p:.0%} contamination, mean (sd) over {REPS} runs")
        print(f"{'':18}" + "".join(f"{k:>14}" for k in TYPES))
        for s in names:
            print(f"{s:18}" + "".join(
                f"{get(k, p, s, 4).mean():8.2f} ({get(k, p, s, 4).std(ddof=1):.2f})" for k in TYPES))
    print("\nMean trust, bots / genuine, at 10%")
    for s in names[1:]:
        print(f"{s:18}" + "".join(
            f"{get(k, .1, s, 5).mean():7.2f}/{get(k, .1, s, 6).mean():.2f}  " for k in TYPES))
    print("\nKappa sweep at 10%: AUC (bot mean R / genuine mean R)")
    for kp in (0.5, 1, 2, 5):
        line = f"kappa={kp:<6}"
        for k in TYPES:
            v = np.mean([r[2:] for r in kap if r[0] == k and r[1] == kp], axis=0)
            line += f"  {k} {v[0]:.2f} ({v[1]:.2f}/{v[2]:.2f})"
        print(line)

    print("\nClean graph: mean trust of genuine nodes by out-degree")
    clean = all_trust(A0, np.random.default_rng(0))
    print(f"{'out-degree':12}{'nodes':>6}" + "".join(f"{s:>14}" for s in names[1:]))
    for lo, hi in [(1, 2), (3, 5), (6, 10), (11, 30), (31, 100), (101, 10**6)]:
        i = (k0 >= lo) & (k0 <= hi)
        lab = f"{lo}-{hi}" if hi < 10**6 else f"{lo}+"
        print(f"{lab:12}{i.sum():6}" + "".join(f"{clean[s][i].mean():14.2f}" for s in names[1:]))


if __name__ == "__main__":
    main()

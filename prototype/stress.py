"""Do the strong signals survive slightly smarter bots? 10% contamination.
Run:  python -I stress.py <edge list>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import signals as s
import numpy as np

A0 = s.load(sys.argv[1]); n = len(A0); nb = round(.1 * n)
g, bots = np.arange(n), np.arange(n, n + nb)
pop = A0.sum(0) + 1.0; pop /= pop.sum()

def farm(A, rng, camo):
    s.add_farm(A, g, bots, None, rng)
    for b in bots: A[b, rng.choice(g, camo, replace=False, p=pop)] = True
def ring(A, rng, dens, camo):
    for r in np.array_split(bots, 4):
        A[np.ix_(r, r)] = rng.random((len(r), len(r))) < dens
        A[np.ix_(r, rng.choice(g, 5, replace=False))] = True
        for b in r:
            if camo: A[b, rng.choice(g, camo, replace=False, p=pop)] = True
    A[bots, bots] = False
def spam(A, rng, fb):
    for b in bots:
        t = rng.choice(g, rng.integers(20, 51), replace=False, p=pop)
        A[b, t] = True; A[t[rng.random(len(t)) < fb], b] = True

cases = [(f"farm +{c} camouflage follows", farm, (c,)) for c in (0, 5, 10)]
cases += [(f"ring density {d}, +{c} camouflage", ring, (d, c)) for d, c in ((.9, 0), (.3, 0), (.9, 20), (.3, 20))]
cases += [(f"spammer follow-back {f}", spam, (f,)) for f in (.05, .3, .6)]
names = ["degree (control)", "smoothed R", "1-d", "exp(-|z|)", "farm", "T (R,d,z)", "T (R,d,farm)"]
print(f"{'AUC, mean of 10 runs':34}" + "".join(f"{x:>17}" for x in names))
for lab, fn, a in cases:
    res, pure = [], []
    for rep in range(10):
        rng = np.random.default_rng([7, rep])
        A = np.zeros((n + nb, n + nb), bool); A[:n, :n] = A0
        fn(A, rng, *a); bot = np.arange(n + nb) >= n; v = A.any(1)
        t = s.all_trust(A, rng); res.append([s.auc(t[x][v], bot[v]) for x in names])
        com = s.louvain(A | A.T, rng)
        pure.append(np.mean([bot[com == com[b]].mean() for b in bots]))
    print(f"{lab:34}" + "".join(f"{x:17.2f}" for x in np.mean(res, 0)) + f"   bot share of own community {np.mean(pure):.2f}")

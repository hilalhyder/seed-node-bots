"""Convert TwiBot-22 to twibot22.py's input, and print the CONFIRM facts of results/twibot22_test_plan.md.
Run:  python -I prototype/twibot22_convert.py <TwiBot-22 folder> <out folder>
Writes to <out folder>:
  edges.txt        "u v" per line, u follows v, numeric user ids (the "u" prefix dropped); duplicates and self-links removed
  labels.txt       "id bot verified" for every labelled user
  labels_test.txt  the same, test split only (twibot22.py's load keeps only edges among listed users)
  facts.txt        the facts to record in the plan
Direction: "a,following,b" means a follows b -> (a, b). "a,followers,b" means b follows a -> (b, a).
"followers" edges are kept only where they add edges that "following" does not already have (plan, Data).
"""
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
t0 = time.time()
facts = []


def say(s=""):
    print(f"[{time.time() - t0:5.0f}s] {s}" if s else "", flush=True)
    facts.append(s)


# ---------------------------------------------------------------- labels and splits
ids, bot = [], []
for r in csv.DictReader(open(src / "label.csv", newline="")):
    assert r["id"][0] == "u" and r["label"] in ("human", "bot"), r
    ids.append(int(r["id"][1:])); bot.append(r["label"] == "bot")
ids, bot = np.array(ids, np.int64), np.array(bot)
assert len(np.unique(ids)) == len(ids)
index = {u: i for i, u in enumerate(ids.tolist())}
N = len(ids)
say(f"labelled users: {N:,}; bots {bot.sum():,} ({bot.mean():.1%}); humans {(~bot).sum():,}")

split = np.full(N, "", object)
other = Counter()
for r in csv.DictReader(open(src / "split.csv", newline="")):
    i = index.get(int(r["id"][1:])) if r["id"][0] == "u" else None
    if i is None:
        other[r["split"]] += 1
    else:
        split[i] = r["split"]
for s in sorted(set(split.tolist())):
    m = split == s
    say(f"split {s or '(none)'}: {m.sum():,} users, bots {bot[m].mean():.1%}")
if other:
    say(f"split.csv ids not in label.csv: {dict(other)}")

# ---------------------------------------------------------------- user.json: verified, following counts
say("reading user.json")
users = json.load(open(src / "user.json", encoding="utf-8"))
verified = np.zeros(N, bool)
fcount = np.full(N, -1, np.int64)
missing = 0
for u in users:
    i = index.get(int(u["id"][1:]))
    if i is None:
        missing += 1; continue
    verified[i] = bool(u.get("verified"))
    pm = u.get("public_metrics") or {}
    fcount[i] = pm.get("following_count", -1)
del users
say(f"user.json users not in label.csv: {missing:,}; labelled users without a user.json record: {(fcount < 0).sum():,}")
say(f"verified: humans {(verified & ~bot).sum():,}, bots {(verified & bot).sum():,}")

# ---------------------------------------------------------------- edge.csv, streamed
say("streaming edge.csv")
rel = Counter()
fol, fer = [], []                        # label positions, packed as a * N + b
unlab = Counter()
with open(src / "edge.csv", newline="") as f:
    assert f.readline().strip() == "source_id,relation,target_id"
    for k, line in enumerate(f):
        a, r, b = line.rstrip("\r\n").split(",", 2)
        rel[r] += 1
        if r != "following" and r != "followers":
            continue
        ia, ib = index.get(int(a[1:])), index.get(int(b[1:]))
        if ia is None or ib is None:
            unlab[r] += 1; continue
        if r == "following":
            fol.append(ia * N + ib)       # a follows b
        else:
            fer.append(ib * N + ia)       # b follows a
        if k % 20_000_000 == 0 and k:
            say(f"  {k:,} lines")
say(f"relation types ({len(rel)}): " + ", ".join(f"{r} {c:,}" for r, c in rel.most_common()))
say(f"follow edges with an unlabelled end (dropped): {dict(unlab)}")

fol, fer = np.unique(np.array(fol, np.int64)), np.unique(np.array(fer, np.int64))
both = np.intersect1d(fol, fer, assume_unique=True)
say(f"'following' edges {len(fol):,} (distinct); 'followers' edges reversed {len(fer):,} (distinct); "
    f"in both {len(both):,}; 'followers' adds {len(fer) - len(both):,}")
allf = np.union1d(fol, fer)
a, b = allf // N, allf % N
self_links = int((a == b).sum())
a, b = a[a != b], b[a != b]
say(f"follow graph: {len(a):,} edges after dedup, {self_links:,} self-links dropped")

# following-count check: out-degree from 'following' edges vs following_count in user.json
deg = np.bincount(fol // N, minlength=N)
has = (deg > 0) & (fcount >= 0)
say(f"users with 'following' edges: {has.sum():,}; out-degree <= following_count for {(deg[has] <= fcount[has]).mean():.1%}; "
    f"equal for {(deg[has] == fcount[has]).mean():.1%}; median ratio {np.median(deg[has] / np.maximum(fcount[has], 1)):.3f}")
rng = np.random.default_rng(0)
for i in rng.choice(np.flatnonzero(has), 5, replace=False):
    say(f"  user u{ids[i]}: {deg[i]} 'following' edges, following_count {fcount[i]}")

# ---------------------------------------------------------------- facts on the follow graph
touch = bot[a] | bot[b]
say(f"edges touching a bot: {touch.mean():.1%}; bot->human (bot follows human) {(bot[a] & ~bot[b]).mean():.1%}, "
    f"human->bot {(~bot[a] & bot[b]).mean():.1%}, bot->bot {(bot[a] & bot[b]).mean():.1%}")
inc = np.zeros(N, bool); inc[a] = True; inc[b] = True
say(f"users with at least one follow edge: {inc.sum():,} ({inc.mean():.1%}); bots among them {bot[inc].mean():.1%}")
A = sp.csr_matrix((np.ones(len(a), np.int8), (a, b)), shape=(N, N))
nc, lab = connected_components(A, directed=True, connection="weak")
big = np.bincount(lab).argmax()
lcc = lab == big
say(f"largest weakly connected component: {lcc.sum():,} users ({lcc.mean():.1%}), bots {bot[lcc].mean():.1%}")
hum = ~bot
nh, labh = connected_components(A[hum][:, hum], directed=True, connection="weak")
say(f"clean graph G (humans only): {hum.sum():,} nodes, {int((~touch).sum()):,} edges, "
    f"largest WCC {np.bincount(labh).max():,}")
vf = verified & hum & (deg > 0)
say(f"TrustRank verified set (verified humans who follow someone): {vf.sum():,}"
    + ("" if vf.sum() >= 100 else "  -> under 100: random 1% fallback applies"))
t = split == "test"
tt = t[a] & t[b]
say(f"test split graph: {t.sum():,} users, {int(tt.sum()):,} edges among them, bots {bot[t].mean():.1%}")

# ---------------------------------------------------------------- write
np.savetxt(out / "edges.txt", np.c_[ids[a], ids[b]], fmt="%d")
lines = np.c_[ids, bot.astype(np.int64), verified.astype(np.int64)]
np.savetxt(out / "labels.txt", lines, fmt="%d")
np.savetxt(out / "labels_test.txt", lines[t], fmt="%d")
(out / "facts.txt").write_text("\n".join(facts) + "\n", encoding="utf-8")
say(f"written to {out}")

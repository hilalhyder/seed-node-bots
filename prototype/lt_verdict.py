"""Verdicts for the Linear Threshold run, by the rules in results/lt_test_plan.md.
Run: python -I prototype/lt_verdict.py   (from the project folder, after lt.py has written results/lt_<graph>.csv)
"""
import csv
import sys
from collections import defaultdict
from statistics import mean

sys.path.insert(0, "prototype")
import lt_ref  # noqa: E402

G = lt_ref.G
DET = ["0/0", "50/1", "50/5", "80/1", "90/1", "95/1", "95/5"]


def load():
    for g in G:
        for r in csv.DictReader(open(f"results/lt_{g}.csv")):
            r["g"] = g
            r["h"] = 100 * float(r["HRL"])
            r["det"] = r["caught"] + "/" + r["wrong"]
            yield r


R = list(load())


def cells(pred):
    D = defaultdict(list)
    for r in R:
        if pred(r):
            D[(r["g"], r["source"], r["attack"], r["rate"], r["boosted"], r["det"], r["method"])].append(r["h"])
    return {k: mean(v) for k, v in D.items()}


def headline():
    def ok(r):
        if not lt_ref.realistic(r["source"], r["attack"]):
            return False
        return not (r["source"].startswith("removal") and r["det"] != "0/0")
    W = {}
    for k, v in cells(ok).items():
        m = k[-1]
        if m not in W or v > W[m][0]:
            W[m] = (v, k[:-2])
    return W


def label(v):
    return "severe" if v >= 15 else "broken" if v >= 2 else "not broken"


def removal(kind):
    if kind == "random":
        def ok(r):
            return (r["source"] == "removal" and r["attack"] != "clean") or \
                   (r["source"] == "removal_random" and r["attack"] == "ring+back@3")
    else:
        def ok(r):
            return (r["source"] == "removal_hard" and r["attack"] != "clean") or \
                   (r["source"] == "removal" and r["attack"] in ("farm", "ring", "vouch6"))
    W = defaultdict(dict)
    for k, v in cells(ok).items():
        m, d = k[-1], k[-2]
        if d not in W[m] or v > W[m][d][0]:
            W[m][d] = (v, (k[0], k[2], k[4]))
    out = {}
    for m, w in W.items():
        none, r1, r5 = w["0/0"][0], w["50/1"][0], w["50/5"][0]
        if r1 < 2 and r5 < 2:
            verdict = "WORKS TODAY"
        elif max(r1, r5) <= none / 2:
            verdict = "HELPS"
        else:
            verdict = "NOT ENOUGH"
        need = next((d for d in ("50/1", "80/1", "90/1", "95/1") if w[d][0] < 2), ">95")
        out[m] = (verdict, need, w)
    return out


if __name__ == "__main__":
    ref = lt_ref.worst(lt_ref.rows())
    wc = lt_ref.worst(lt_ref.rows(("WC",)))
    W = headline()
    print("HEADLINE: worst mean LT loss at realistic settings, no detector")
    print(f"{'method':18} {'LT':>6} {'label':10} {'IC/WC':>6} {'label':10} {'WC':>6}  LT worst cell")
    changed = []
    for m, (v, k) in sorted(W.items(), key=lambda x: -x[1][0]):
        rv = ref[m][0]
        if label(v) != label(rv):
            changed.append(m)
        print(f"{m:18} {v:6.1f} {label(v):10} {rv:6.1f} {label(rv):10} {wc[m][0]:6.1f}  {k}")
    nb = [m for m, (v, _) in W.items() if v < 2]
    verdict = "DEPENDS ON THE MODEL" if nb else "HOLDS IN PART" if changed else "HEADLINE HOLDS UNDER LT"
    print(f"\nmethods: {len(W)}; not broken: {nb}; labels changed: {changed}\nVERDICT: {verdict}\n")

    for kind in ("random", "hidden"):
        print(f"REMOVAL, {kind} misses (worst mean LT loss per detector)")
        print(f"{'method':18} " + " ".join(f"{d:>6}" for d in DET) + "  verdict      need")
        res = removal(kind)
        for m, (vd, need, w) in sorted(res.items(), key=lambda x: -x[1][2]["0/0"][0]):
            print(f"{m:18} " + " ".join(f"{w[d][0]:6.1f}" for d in DET) + f"  {vd:12} {need}   worst@50/5 {w['50/5'][1]}")
        print()

    print("Wrong removals alone (removal run, clean attack), mean LT loss")
    c = cells(lambda r: r["source"] == "removal" and r["attack"] == "clean")
    E = defaultdict(dict)
    for k, v in c.items():
        E[k[-1]][(k[0], k[5])] = v
    for m in sorted(E):
        print(f"{m:18} " + "  ".join(f"{g[:4]} 1%:{E[m][(g, '0/1')]:5.1f} 5%:{E[m][(g, '0/5')]:5.1f}" for g in G))

    print("\nClean LT reach (baselines + betweenness run, mean over reps)")
    D = defaultdict(list)
    for r in R:
        if r["attack"] == "clean" and r["source"] in ("baselines", "betweenness", "followback"):
            D[(r["method"], r["g"])].append(float(r["reach"]))
    for m in sorted({k[0] for k in D}):
        print(f"{m:18} " + "  ".join(f"{g[:4]} {mean(D[(m, g)]):8.0f}" for g in G if (m, g) in D))

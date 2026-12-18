"""Builds the paper's data figures from results/*.csv. Run from the project folder: python paper/figures.py"""
import csv
import collections
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

sys.path.insert(0, "paper")
sys.path.insert(0, "prototype")
import figdata as F

OUT = Path("paper/figs"); OUT.mkdir(exist_ok=True)
W = 5.15                                    # text width, inches (sn-jnl: 372 pt)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#d9d9d9"
SEQ = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 6.8, "ytick.labelsize": 6.8,
    "axes.edgecolor": INK2, "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.labelcolor": INK, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.8,
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
NAME = {"degree": "Follower count", "PageRank": "PageRank", "SDC": "SDC", "BR-SDC": "BR-SDC",
        "trusted followers": "Trusted followers", "trusted PageRank": "Trust-weighted PageRank",
        "k-shell": "k-shell", "LeaderRank": "LeaderRank", "TrustRank": "TrustRank", "VoteRank": "VoteRank",
        "Degree Discount": "Degree Discount", "Betweenness": "Betweenness", "Greedy": "Greedy (RR sets)"}


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.5); ax.set_axisbelow(True)


# ------------------------------------------------------------------ Fig. 2: concentration and contamination
def fig_concentration():
    files = {"epinions": "tpr_grid_epinions.csv", "slashdot": "tpr_slashdot.csv", "twitter": "tpr_grid_twitter.csv"}
    D = collections.defaultdict(list)
    for g, f in files.items():
        for r in F.rows(f):
            if r["model"] == "IC 0.01":
                D[g, r["bots"], float(r["rate"]), int(r["boosted"]), r["method"]].append(100 * float(r["HRL"]))
    M = {k: np.mean(v) for k, v in D.items()}
    meth = [("degree", BLUE, "o"), ("PageRank", ORANGE, "s"), ("SDC", AQUA, "^")]
    fig, axs = plt.subplots(2, 4, figsize=(W, 2.65), sharey="row", gridspec_kw={"wspace": 0.12, "hspace": 0.42})
    for i, bots in enumerate(["farm", "ring"]):
        for j, g in enumerate(files):
            ax = axs[i, j]; grid(ax)
            for m, c, mk in meth:
                xs = [5, 20, 100, 1000]
                ax.plot(xs, [M[g, bots, 0.1, b, m] for b in xs], color=c, marker=mk, ms=3.2, lw=1.4, mec="white", mew=0.5)
            ax.set_xscale("log"); ax.set_xticks([5, 20, 100, 1000]); ax.set_xticklabels(["5", "20", "100", "1000"])
            ax.minorticks_off()
            if i == 0: ax.set_title(F.G3[g], color=INK)
            if i == 1: ax.set_xlabel("Boosted accounts")
        ax = axs[i, 3]; grid(ax)
        for m, c, mk in meth:
            xs = [1, 5, 10]
            ax.plot(xs, [M["slashdot", bots, r / 100, 20, m] for r in xs], color=c, marker=mk, ms=3.2, lw=1.4,
                    mec="white", mew=0.5)
        ax.set_xticks([1, 5, 10]); ax.set_xticklabels(["1%", "5%", "10%"])
        if i == 0: ax.set_title("Slashdot, 20 boosted", color=INK)
        if i == 1: ax.set_xlabel("Bot share")
        axs[i, 0].set_ylabel(f"{'Farms' if bots == 'farm' else 'Rings'}: HRL (%)")
    for ax in axs[0, :3]:
        ax.axvspan(3.5, 1500, color="none")
    h = [plt.Line2D([], [], color=c, marker=mk, ms=3.5, lw=1.4, label=NAME[m]) for m, c, mk in meth]
    fig.legend(handles=h, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.04))
    fig.savefig(OUT / "concentration.pdf"); plt.close(fig)
    return M


# ------------------------------------------------------------------ Fig. 3: method x attack heatmap
ROWS = ["degree", "SDC", "BR-SDC", "trusted followers", "k-shell", "PageRank", "trusted PageRank", "LeaderRank",
        "TrustRank", "VoteRank", "Degree Discount", "Betweenness", "Greedy"]
COLS = [("farm", "Farm"), ("ring", "Ring"), ("farm+pop10", "Farm"), ("ring+pop10", "Ring"), ("farm+back10", "Farm"),
        ("ring+back10", "Ring"), ("vouch6", "6 mutual"), ("vouch20", "20 mutual"), ("core", "Dense core"),
        ("churn@3", "Chur\u200an"), ("ring+back@3", "Ring"), ("small", "Small group")]  # hair space in "Churn": Times sets "rn" so tight it reads as "m"
GROUPS = [(0, 2, "Standard"), (2, 4, "Camouflage"), (4, 6, "Follow-back 30%"), (6, 8, "Vouching"),
          (8, 9, "Core"), (9, 12, "Follow-back at 3–3.3%")]
BUILT = {("k-shell", "core"), ("LeaderRank", "churn@3"), ("TrustRank", "churn@3"), ("LeaderRank", "small"),
         ("TrustRank", "small"), ("trusted PageRank", "vouch6"), ("trusted PageRank", "vouch20"),
         ("trusted followers", "vouch6"), ("trusted followers", "vouch20"), ("BR-SDC", "vouch6"), ("BR-SDC", "vouch20")}


def heat_matrix():
    M = F.cell_means(["adaptive", "baselines", "targeted", "followback"])
    B = collections.defaultdict(list)                                       # betweenness, run separately
    for g in F.G3:
        for r in F.rows(f"betweenness_{g}.csv"):
            if r["attack"] != "clean":
                B[g, r["model"], r["attack"], r["boosted"], "Betweenness"].append(100 * float(r["HRL"]))
    M.update({k: np.mean(v) for k, v in B.items()})
    X = np.full((len(ROWS), len(COLS)), np.nan)
    for i, m in enumerate(ROWS):
        for j, (a, _) in enumerate(COLS):
            X[i, j] = np.nanmax([F.worst(M, "few", m), F.worst(M, "few-active", m)]) if a == "small" else F.worst(M, a, m)
    # cells never run in the original grid (VoteRank, Degree Discount, greedy under core and small group) come from
    # the k = 50 rerun of results/kbudget_test_plan.md, which reproduced every overlapping cell exactly
    K = collections.defaultdict(list)
    for g in F.G3:
        for r in F.rows(f"kbudget_{g}_k50.csv"):
            if r["attack"] != "clean":
                K[g, r["model"], r["attack"], r["boosted"], r["method"]].append(100 * float(r["HRL"]))
    K = {k: np.mean(v) for k, v in K.items()}
    for i, m in enumerate(ROWS):
        for j, (a, _) in enumerate(COLS):
            if np.isnan(X[i, j]) and a in ("core", "small"):
                X[i, j] = F.worst(K, "few-active" if a == "small" else a, m)
    return X


def fig_heatmap():
    X = heat_matrix()
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    fig, ax = plt.subplots(figsize=(W, 3.35))
    V = np.clip(np.nan_to_num(X, nan=0), 0, 30)
    ax.imshow(V, cmap=cmap, vmin=0, vmax=30, aspect="auto")
    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            x = X[i, j]
            if np.isnan(x):
                ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, fc="#f3f3f3", ec="none"))
                ax.text(j, i, "–", ha="center", va="center", color="#9c9c9c", fontsize=6.5)
            else:
                ax.text(j, i, (f"{x:.1f}" if abs(x) < 99.95 else "99.9").replace("-", "\u2212"), ha="center", va="center", fontsize=6.2,
                        color="white" if x > 17 else INK)
            if (ROWS[i], COLS[j][0]) in BUILT:
                ax.add_patch(Rectangle((j - .46, i - .46), .92, .92, fc="none", ec=ORANGE, lw=1.3))
    for b in [2, 4, 6, 8, 9]:
        ax.axvline(b - .5, color="white", lw=2.2)
    for b in [4, 5, 9]:
        ax.axhline(b - .5, color="white", lw=2.2)
    ax.set_xticks(range(len(COLS))); ax.set_xticklabels([c[1] for c in COLS], rotation=40, ha="right", fontsize=7.4)
    ax.set_yticks(range(len(ROWS))); ax.set_yticklabels([NAME[r] for r in ROWS])
    ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    for a, b, lab in GROUPS:
        ax.annotate("", xy=(a - .4, -0.95), xytext=(b - .6, -0.95), arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7),
                    annotation_clip=False)
        ax.text((a + b - 1) / 2, -1.2, lab, ha="center", va="bottom", fontsize=6.6, color=INK)
    ax.set_xlim(-.5, len(COLS) - .5); ax.set_ylim(len(ROWS) - .5, -.5)
    fig.savefig(OUT / "heatmap.pdf"); plt.close(fig)
    return X


# ------------------------------------------------------------------ Fig. 5: bot removal
def removal_worst():
    def load(files):
        D = collections.defaultdict(list)
        for src in files:
            for g in F.G3:
                for r in F.rows(f"{src}_{g}.csv"):
                    if r["attack"] == "clean": continue
                    D[src, g, r["model"], r["attack"], r["boosted"], r["caught"], r["wrong"], r["method"]].append(100 * float(r["HRL"]))
        return {k: np.mean(v) for k, v in D.items()}
    rnd, hard = load(["removal", "removal_random"]), load(["removal_hard"])
    hard_attacks = {k[3] for k in hard}
    out = {}
    for kind in ("random", "hidden"):
        for (src, g, mo, a, b, c, w, m), x in list(rnd.items()) + (list(hard.items()) if kind == "hidden" else []):
            if kind == "hidden" and src != "removal_hard" and a in hard_attacks and c != "0":
                continue                                               # hidden-bot misses replace random ones
            key = (kind, m, int(c), int(w))
            out[key] = max(out.get(key, -1e9), x)
    return out


def fig_removal():
    R = removal_worst()
    xs = [0, 50, 80, 90, 95]
    hi = {"trusted PageRank": BLUE, "PageRank": ORANGE, "LeaderRank": AQUA}
    meths = ["degree", "SDC", "BR-SDC", "trusted followers", "k-shell", "PageRank", "trusted PageRank", "LeaderRank", "TrustRank"]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.15), sharey=True, gridspec_kw={"wspace": 0.08})
    for ax, kind, title in [(axs[0], "random", "Detector misses bots at random"),
                            (axs[1], "hidden", "Detector misses the best-hidden bots")]:
        grid(ax)
        ax.axvspan(0.8, 1.2, color="#efefef", zorder=0)
        for m in meths:
            ys = [R[kind, m, 0, 0]] + [R[kind, m, c, 1] for c in xs[1:]]
            c = hi.get(m, "#b5b5b5")
            ax.plot(range(5), ys, color=c, lw=1.6 if m in hi else 0.8, marker="o", ms=2.8 if m in hi else 1.8,
                    mec="white", mew=0.4, zorder=3 if m in hi else 2)
        ax.axhline(2, color=INK2, lw=0.7, ls=(0, (3, 2)))
        ax.set_yscale("symlog", linthresh=2); ax.set_yticks([0, 1, 2, 5, 10, 20, 50, 100])
        ax.set_yticklabels(["0", "1", "2", "5", "10", "20", "50", "100"])
        ax.set_xticks(range(5)); ax.set_xticklabels(["none", "50%", "80%", "90%", "95%"])
        ax.set_title(title, color=INK)
        ax.text(1, 120, "realistic", ha="center", fontsize=6.3, color=INK2)
    axs[0].set_ylabel("Worst mean loss (%)")
    fig.supxlabel("Share of bots the detector catches (1% of humans wrongly removed)", fontsize=7.5, y=-0.04)
    h = [plt.Line2D([], [], color=c, lw=1.6, label=NAME[m]) for m, c in hi.items()] + \
        [plt.Line2D([], [], color="#b5b5b5", lw=0.8, label="Other six methods")]
    fig.legend(handles=h, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.07))
    fig.savefig(OUT / "removal.pdf"); plt.close(fig)
    return R


# ------------------------------------------------------------------ Fig. 6: TwiBot-22
def fig_twibot():
    import twibot22 as T
    ref = T.reference()
    D = collections.defaultdict(list)
    for r in F.rows("twibot22.csv"):
        D[r["model"], r["method"]].append(100 * float(r["HRL"]))
    H = {k: np.mean(v) for k, v in D.items()}
    meths = [m for m in ROWS]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.6), gridspec_kw={"width_ratios": [1, 1.12], "wspace": 0.62})
    ax = axs[0]; grid(ax, "both")
    x = np.array([ref["WC", m][0] for m in meths]); y = np.array([H["WC", m] for m in meths])
    ax.axhline(0, color=INK2, lw=0.6); ax.axvline(0, color=INK2, lw=0.6)
    lim = (-11, 15)
    ax.plot(lim, lim, color=INK2, lw=0.6, ls=(0, (3, 2)))
    ax.scatter(x, y, s=16, color=BLUE, ec="white", lw=0.5, zorder=3)
    pos = {"Betweenness": (-1.8, 13.45, "left"), "VoteRank": (6.3, 6.63, "left"), "Degree Discount": (4.6, 4.75, "left"),
           "BR-SDC": (5.2, 3.3, "left"), "degree": (5.2, 2.05, "left"), "Greedy": (3.3, 0.55, "left"),
           "PageRank": (2.2, 4.6, "center"), "k-shell": (-0.5, 3.9, "right"), "LeaderRank": (-0.5, 2.35, "right"),
           "TrustRank": (-0.5, 0.8, "right"), "SDC": (7.93, -3.3, "center"), "trusted followers": (2.5, -2.2, "left"),
           "trusted PageRank": (2.0, -8.1, "center")}
    for m, xi, yi in zip(meths, x, y):
        tx, ty, ha = pos[m]
        far = abs(tx - xi) > 0.6 or abs(ty - yi) > 0.6
        ax.annotate(NAME[m], (xi, yi), xytext=(tx, ty), ha=ha, va="center",
                    fontsize=5.9, color=INK,
                    arrowprops=dict(arrowstyle="-", color="#9c9c9c", lw=0.4, shrinkA=1, shrinkB=2.5) if far else None)
    ax.set_xlim(-3.5, 9); ax.set_ylim(*lim)
    ax.set_xlabel("Concentrated synthetic bots: mean HRL (%)"); ax.set_ylabel("TwiBot-22: HRL (%)")
    ax.set_title(r"(a) Weighted cascade, $\tau_b$ = 0.10", color=INK)
    ax = axs[1]; grid(ax, "x")
    order = sorted(meths, key=lambda m: H["WC", m])
    yy = np.arange(len(order))
    ax.barh(yy - 0.2, [H["IC 0.01", m] for m in order], height=0.38, color=BLUE, label="IC, p = 0.01")
    ax.barh(yy + 0.2, [H["WC", m] for m in order], height=0.38, color=ORANGE, label="Weighted cascade")
    ax.axvline(0, color=INK2, lw=0.6); ax.axvline(2, color=INK2, lw=0.6, ls=(0, (3, 2)))
    ax.set_yticks(yy); ax.set_yticklabels([NAME[m] for m in order], fontsize=6.3, color=INK); ax.tick_params(axis="y", length=0)
    ax.set_xlabel("TwiBot-22: HRL (%)"); ax.set_title("(b) Loss per method", color=INK)
    ax.set_xlim(-15.5, 19); ax.legend(loc="upper center", bbox_to_anchor=(0.42, -0.2), ncol=2, borderaxespad=0, fontsize=6.2, handlelength=1.0, frameon=False)
    fig.savefig(OUT / "twibot22.pdf"); plt.close(fig)
    return H, ref


if __name__ == "__main__":
    fig_concentration(); print("concentration")
    X = fig_heatmap(); print("heatmap"); print(np.round(X, 1))
    R = fig_removal(); print("removal")
    for m in ["trusted PageRank", "PageRank", "degree", "k-shell", "LeaderRank"]:
        print(m, {k: round(R[k, m, 0, 0], 1) for k in ("random", "hidden")},
              {k: round(max(R[k, m, 50, 1], R[k, m, 50, 5]), 1) for k in ("random", "hidden")})
    H, ref = fig_twibot(); print("twibot22")

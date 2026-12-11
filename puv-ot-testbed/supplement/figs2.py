"""Additional figures: route-transition alluvial (Table 5), layered flow graph (Table 7),
agentic architecture and session timeline of the proposed UMSF study (Section 5)."""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, PathPatch
from matplotlib.path import Path

for f in fm.findSystemFonts(["/usr/share/texmf/fonts/opentype/public/tex-gyre"]):
    if "pagella" in f.lower():
        fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": "TeX Gyre Pagella", "font.size": 9})
OUT = sys.argv[1]
INK = "#1f2a36"
COL = {"Full": "#2e7d32", "Repair": "#1b6f7a", "Hold": "#c0692b"}
ROUTES = ["Full", "Repair", "Hold"]

# ======================= Figure 3: alluvial of Table 5 =======================
T5 = {  # rows: scenario route; cols: clean route (full, repair, hold)
    "Targeted label corruption (75 pairs)": [[4, 5, 1], [22, 7, 5], [21, 4, 6]],
    "Clean-label backdoor (725 pairs)": [[144, 47, 81], [99, 35, 65], [123, 46, 85]],
}

def ribbon(ax, x0, y0a, y0b, x1, y1a, y1b, color, alpha):
    c = (x0 + x1) / 2
    verts = [(x0, y0a), (c, y0a), (c, y1a), (x1, y1a), (x1, y1b), (c, y1b), (c, y0b), (x0, y0b), (x0, y0a)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO,
             Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=color, ec="none", alpha=alpha, lw=0))

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3))
GAP = 0.035; W = 0.07
for ax, (title, M), lab in zip(axes, T5.items(), ["(a)", "(b)"]):
    M = np.array(M, float); N = M.sum()
    clean_tot = M.sum(0) / N; scen_tot = M.sum(1) / N
    def stack(tot):
        pos, y = [], 1.0
        for t in tot:
            pos.append((y - t, y)); y -= t + GAP
        return pos
    L = stack(clean_tot); R = stack(scen_tot)
    lcur = [p[1] for p in L]; rcur = [p[1] for p in R]
    # draw ribbons: ordered by clean route then scenario route
    for j in range(3):
        for i in range(3):
            h = M[i, j] / N
            if h == 0:
                continue
            y0a = lcur[j]; y0b = y0a - h; lcur[j] = y0b
            y1a = rcur[i]; y1b = y1a - h; rcur[i] = y1b
            diverted_only_s = (j == 0 and i > 0)
            switch = (j > 0 and i > 0 and i != j)
            alpha = 0.78 if diverted_only_s else (0.5 if switch else 0.22)
            ribbon(ax, W, y0a, y0b, 1 - W, y1a, y1b, COL[ROUTES[i]], alpha)
            if M[i, j] >= (6 if N < 100 else 40):
                ax.text(1 - W - 0.03, (y1a + y1b) / 2, f"{int(M[i, j])}", ha="right", va="center", fontsize=7, color=INK)
    for k, ((a, b), (c, d)) in enumerate(zip(L, R)):
        ax.add_patch(Rectangle((0, a), W, b - a, fc=COL[ROUTES[k]], ec="white", lw=0.5))
        ax.add_patch(Rectangle((1 - W, c), W, d - c, fc=COL[ROUTES[k]], ec="white", lw=0.5))
        ax.text(-0.02, (a + b) / 2, f"{ROUTES[k]}\n{int(M.sum(0)[k])}", ha="right", va="center", fontsize=8, linespacing=1.0)
        ax.text(1.02, (c + d) / 2, f"{ROUTES[k]}\n{int(M.sum(1)[k])}", ha="left", va="center", fontsize=8, linespacing=1.0)
    ax.text(W / 2, 1.06, "Clean run", ha="center", fontsize=8.5, style="italic")
    ax.text(1 - W / 2, 1.06, "Scenario run", ha="center", fontsize=8.5, style="italic")
    ax.set_title(f"{lab} {title}", fontsize=9, pad=16)
    ax.set_xlim(-0.24, 1.24); ax.set_ylim(-2 * GAP - 0.02, 1.1); ax.axis("off")
fig.text(0.5, 0.01, "Dark ribbons: clean full deployment diverted only on the scenario run.  "
         "Medium: switches between repair and hold.  Light: all other pairs.", ha="center", fontsize=7.8, color="#444")
fig.subplots_adjust(left=0.07, right=0.93, wspace=0.55, bottom=0.08, top=0.86)
fig.savefig(f"{OUT}/Figure_3.png", dpi=600)
plt.close(fig)

# =============== Figure 4: layered (neural-style) flow graph of Table 7 ===============
T7 = {0: (179, 121, 150), 1: (125, 88, 237), 2: (160, 69, 221), 3: (166, 72, 212), 4: (241, 69, 140)}
tot_route = np.array([sum(T7[s][k] for s in T7) for k in range(3)])  # 871 419 960
changed, unchanged = tot_route[0] + tot_route[1], tot_route[2]
fig, ax = plt.subplots(figsize=(7.0, 3.4))
ax.set_xlim(-0.6, 3.75); ax.set_ylim(-0.5, 5.3); ax.axis("off")
xs = [0, 1.55, 3.05]
seed_y = {s: 4.6 - s * 1.05 for s in T7}
route_y = {0: 4.1, 1: 2.5, 2: 0.9}
out_y = {"changed": 3.5, "unchanged": 0.9}
SCALE = 0.042  # line width per proposal (points)

def curve(ax, p, q, lw, color, alpha):
    (x0, y0), (x1, y1) = p, q
    c = (x0 + x1) / 2
    path = Path([(x0, y0), (c, y0), (c, y1), (x1, y1)], [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4])
    ax.add_patch(PathPatch(path, fc="none", ec=color, lw=lw, alpha=alpha, capstyle="butt"))

for s, cnt in T7.items():
    for k in range(3):
        curve(ax, (xs[0] + 0.08, seed_y[s]), (xs[1] - 0.1, route_y[k]), cnt[k] * SCALE, COL[ROUTES[k]], 0.45)
for k in range(3):
    tgt = "changed" if k < 2 else "unchanged"
    curve(ax, (xs[1] + 0.1, route_y[k]), (xs[2] - 0.32, out_y[tgt]), tot_route[k] * SCALE / 2.2, COL[ROUTES[k]], 0.55)
for s in T7:
    ax.scatter([xs[0]], [seed_y[s]], s=330, c="#e8eef5", edgecolors=INK, linewidths=0.8, zorder=3)
    ax.text(xs[0], seed_y[s], str(s), ha="center", va="center", fontsize=9, zorder=4)
    ax.text(xs[0] - 0.16, seed_y[s], "450", ha="right", va="center", fontsize=7.5, color="#555")
for k in range(3):
    ax.scatter([xs[1]], [route_y[k]], s=800, c=COL[ROUTES[k]], edgecolors=INK, linewidths=0.8, zorder=3)
    ax.text(xs[1], route_y[k] + 0.04, f"{ROUTES[k]}", ha="center", va="center", fontsize=7, color="white", fontweight="bold", zorder=4)
    ax.text(xs[1], route_y[k] - 0.6, f"{tot_route[k]} ({100 * tot_route[k] / 2250:.1f}%)", ha="center", va="center", fontsize=7.8, zorder=4)
for key, lab, n in (("changed", "Serving model\nchanged", changed), ("unchanged", "Serving model\nunchanged", unchanged)):
    ax.add_patch(FancyBboxPatch((xs[2] - 0.32, out_y[key] - 0.38), 0.95, 0.76, boxstyle="round,pad=0,rounding_size=0.08",
                                fc="#f4f5f7", ec=INK, lw=0.8, zorder=3))
    ax.text(xs[2] + 0.155, out_y[key] + 0.1, lab, ha="center", va="center", fontsize=8, zorder=4, linespacing=1.0)
    ax.text(xs[2] + 0.155, out_y[key] - 0.24, f"{n}", ha="center", va="center", fontsize=8.5, fontweight="bold", zorder=4)
for x, t in zip(xs, ["Run (seed)\n450 clean proposals each", "Final route", "Effect on serving model"]):
    ax.text(x + (0.155 if x == xs[2] else 0), 5.15, t, ha="center", va="center", fontsize=8.5, style="italic", linespacing=1.0)
ax.text(xs[2] + 0.155, 2.25, "Diverted = repair + hold = 1379\nDeployed = full + repair = 1290",
        ha="center", va="center", fontsize=7.5, color="#444", linespacing=1.15)
fig.savefig(f"{OUT}/Figure_4.png", dpi=600, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)

# ======== Figure 6: (a) agentic architecture, (b) session timeline of the UMSF design ========
fig = plt.figure(figsize=(7.2, 5.6))
ax = fig.add_axes([0.0, 0.40, 1.0, 0.60]); ax.set_xlim(0, 120); ax.set_ylim(0, 60); ax.axis("off")

def zone(x, y, w, h, title, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec="#9aa3ad", lw=0.7, ls="--"))
    ax.text(x + 1.2, y + h - 1.6, title, ha="left", va="top", fontsize=8.2, fontweight="bold", color="#3a4550")

def agent(x, y, w, h, title, sub, fc="#ffffff", ec=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.0", fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="center", fontsize=8.3, fontweight="bold")
    ax.text(x + w / 2, y + h / 2 - 1.6, sub, ha="center", va="center", fontsize=7.2, linespacing=1.1, color="#333")
    return (x, y, w, h)

def link(p, q, text=None, color=INK, ls="-", off=(0, 1.3), rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, lw=0.9, color=color, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))
    if text:
        ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, ha="center", va="center", fontsize=6.8,
                color=color, style="italic", bbox=dict(fc="white", ec="none", pad=0.4))

ax.text(1, 59, "(a)", fontsize=9, fontweight="bold", va="top")
o = agent(40, 49, 40, 9.5, "Orchestrator agent", "locks manifest, randomizes arm order,\nclones state at branch, enforces deadlines", fc="#fdf1c7")
zone(1, 2, 44, 44, "Site A: detection", "#f3f7fb")
zone(50, 2, 34, 44, "Site B: verification", "#f2f9f4")
zone(88, 2, 31, 44, "Independent evaluation", "#f6f3fb")
rp = agent(4, 29, 38, 12, "Replay agent", "replays synthetic stream, predicts\nbefore update, trains candidates")
gt = agent(4, 9, 38, 14, "Deterministic PUV-OT gate", "anchor + audit + sentinel checks;\nfull / repair / hold (hold on timeout);\nlocked rule: no agent edits thresholds or labels", fc="#eef4fb")
vf = agent(53, 29, 28, 12, "Verification agent", "answers 24 audit IDs;\nsigns each reply")
dl = agent(53, 9, 28, 14, "Delivery agent", "primary queue; optional\nalternate queue (same\nsigned record)")
au = agent(91, 29, 25, 12, "Audit agent", "reconciles logs,\nhashes, source overlap")
sc = agent(91, 9, 25, 14, "Sealed scorer", "1000 sealed cases;\nselected vs full\ncandidate loss")
link((60, 49), (25, 41.2), "manifest, seeds", rad=0.12, off=(-2, 2.5))
link((72, 49), (76, 41.2), "deadline", off=(4.8, 0.4))
link((42, 37), (53, 37), "request: 24 IDs", off=(0, 1.6))
link((53, 32), (42, 32), "signed reply", off=(0, -1.6))
link((67, 29), (67, 23), None)
link((53, 16), (42, 16), None)
ax.text(47.5, 12.2, "on time: used\nlate: expired", ha="center", va="center", fontsize=6.4, style="italic", linespacing=1.0)
link((23, 29), (23, 23), "candidate", off=(4.2, 0))
ax.plot([23, 23, 103.5], [9, 5.6, 5.6], color="#6a4fb3", lw=0.9, ls="--")
link((103.5, 5.6), (103.5, 9), None, color="#6a4fb3")
ax.text(66, 4.0, "saved model states and candidates (after run closes)", ha="center", fontsize=6.8, style="italic", color="#6a4fb3")
link((81, 35), (91, 35), "logs", color="#6a4fb3", off=(0, 1.6))

# timeline
bx = fig.add_axes([0.085, 0.085, 0.885, 0.29])
bx.text(-0.085 * 150 / 0.885, 4.6, "(b)", fontsize=9, fontweight="bold", va="top")
segs = [(0, 30, "Identity check\n(0–29)", "#e9ecef"), (30, 40, "Pre-\ninterr.", "#f4f5f7"),
        (40, 45, "", "#fbe0e0"), (45, 65, "Primary recovery\nwindow (45–64)", "#dcefe3"), (65, 150, "Persistence under intact feedback (65–149)", "#f4f5f7")]
arms = [("CT", "intact", "timely"), ("ST", "altered", "timely"), ("CL", "intact", "interrupted"), ("SL", "altered", "interrupted")]
for r, (code, fb, va) in enumerate(arms):
    y = 3 - r
    for a, b, _, c in segs:
        col = c
        if a == 40 and va == "timely":
            col = "#f4f5f7"
        bx.add_patch(Rectangle((a, y - 0.36), b - a, 0.72, fc=col, ec="white", lw=0.8))
    if fb == "altered":
        bx.add_patch(Rectangle((30, y - 0.36), 35, 0.72, fc="none", ec="#a8572a", lw=1.0, hatch="////", alpha=0.6))
    if va == "interrupted":
        bx.text(42.5, y, "hold", ha="center", va="center", fontsize=6.3, color="#8a1c1c", rotation=90, zorder=5,
                bbox=dict(fc="#fbe0e0", ec="none", pad=0.2))
    bx.text(-3, y, f"{code}", ha="right", va="center", fontsize=8.5, fontweight="bold")
phase = [(0, 30, "Identity check (0–29)"), (30, 40, "P1"), (40, 45, "P2"), (45, 65, "Recovery (45–64)"), (65, 150, "Persistence under intact feedback (65–149)")]
for (a, b, t), (_, _, _, c) in zip(phase, segs):
    bx.add_patch(Rectangle((a, 3.75), b - a, 0.6, fc=c, ec="white", lw=0.8))
    bx.text((a + b) / 2, 4.05, t, ha="center", va="center", fontsize=7, color="#8a1c1c" if t == "P2" else INK)
bx.text(-3, 4.05, "Phase", ha="right", va="center", fontsize=7.5, style="italic")
bx.set_xlim(0, 150); bx.set_ylim(-0.6, 4.5)
bx.set_yticks([]); bx.set_xticks([0, 30, 40, 45, 65, 100, 150])
bx.set_xlabel("Logical batch index (100 observations per batch)")
for s in ("top", "right", "left"):
    bx.spines[s].set_visible(False)
bx.add_patch(Rectangle((101, -0.55), 4, 0.3, fc="none", ec="#a8572a", hatch="////", lw=0.8))
bx.text(106.5, -0.4, "altered feedback (batches 30–64)", fontsize=7, va="center")
fig.savefig(f"{OUT}/Figure_6.png", dpi=600, bbox_inches="tight", pad_inches=0.04)
plt.close(fig)
print("ok")

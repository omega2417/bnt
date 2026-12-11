"""Regenerate Figures 1-3 for the MAKE manuscript (Palatino-style serif, 600 DPI).
Data are the archived aggregate counts reported in Tables 6 and 9."""
import sys
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

for f in fm.findSystemFonts(["/usr/share/texmf/fonts/opentype/public/tex-gyre"]):
    if "pagella" in f.lower():
        fm.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "TeX Gyre Pagella", "font.size": 10, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "svg.fonttype": "none",
})
OUT = sys.argv[1]
INK = "#1f2a36"; GRID = "#d9dee3"
C_REP = "#1b6f7a"; C_HOLD = "#c0692b"; C_FULL = "#2e7d32"

# ---------------- Figure 1: PUV-OT routing ----------------
fig, ax = plt.subplots(figsize=(7.2, 3.0))
ax.set_xlim(0, 124); ax.set_ylim(0, 46); ax.axis("off")

def box(x, y, w, h, text, fc, ec=INK, bold=False, fs=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                                fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=INK, fontweight="bold" if bold else "normal", linespacing=1.15)
    return (x, y, w, h)

def arrow(p, q, color=INK, lw=0.9):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=lw,
                                 color=color, shrinkA=0, shrinkB=0))

H = 9
b_in = box(0.5, 18, 15, H, "Delivered\nOT feedback", "#e8eef5")
b_c = box(20, 18, 15, H, "Candidate\n(sandboxed)", "#fdf1c7")
b_a = box(41, 33, 24, H, "Anchor competence\n(1200 records)", "#eef4fb")
b_u = box(41, 18, 24, H, "Current-batch audit\n(24 oracle labels)", "#eaf7ef")
b_s = box(41, 3, 24, H, "Sentinel bank\n(16 probes)", "#f1effa")
b_g = box(71, 18, 16, H, "Admission\ncriteria", "#f4f5f7", bold=True)
b_f = box(95, 33, 28.5, H, "Full candidate passes:\ndeploy full update", "#dcf3e1")
b_r = box(95, 18, 28.5, H, "Full fails, repair passes:\ndeploy verified repair", "#dce9fb")
b_h = box(95, 3, 28.5, H, "Both fail:\nhold current model", "#fbe0e0")

mid = lambda b: b[1] + b[3] / 2
arrow((b_in[0] + b_in[2], mid(b_in)), (b_c[0], mid(b_c)))
xo = b_c[0] + b_c[2]; xg = 38
ax.plot([xo, xg], [mid(b_c)] * 2, color=INK, lw=0.9)
ax.plot([xg, xg], [mid(b_s), mid(b_a)], color=INK, lw=0.9)
for b in (b_a, b_u, b_s):
    arrow((xg, mid(b)), (b[0], mid(b)))
xm = 68
for b in (b_a, b_u, b_s):
    ax.plot([b[0] + b[2], xm], [mid(b)] * 2, color=INK, lw=0.9)
ax.plot([xm, xm], [mid(b_s), mid(b_a)], color=INK, lw=0.9)
arrow((xm, mid(b_g)), (b_g[0], mid(b_g)))
xr = 91
ax.plot([b_g[0] + b_g[2], xr], [mid(b_g)] * 2, color=INK, lw=0.9)
ax.plot([xr, xr], [mid(b_h), mid(b_f)], color=INK, lw=0.9)
for b, c in ((b_f, C_FULL), (b_r, "#2a62c9"), (b_h, "#b23a3a")):
    arrow((xr, mid(b)), (b[0], mid(b)), color=c, lw=1.2)
ax.text(109.25, 44.5, "Exactly one route per proposal", ha="center", va="center",
        fontsize=8, style="italic", color=INK)
fig.savefig(f"{OUT}/Figure_1.png", dpi=600, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)

# ---------------- Figure 2: per-seed contrasts ----------------
tgt = [4, 10, 10, 6, 7]; bd = [23, -2, -4, 23, 54]
tgt_pp = [100 * v / 15 for v in tgt]; bd_pp = [100 * v / 145 for v in bd]
fig, ax = plt.subplots(figsize=(6.6, 2.6))
ys = list(range(5))[::-1]
ax.axvline(0, color="#5a6470", lw=0.8)
for x in range(-10, 71, 10):
    ax.axvline(x, color=GRID, lw=0.5, zorder=0)
ax.scatter(tgt_pp, [y + 0.12 for y in ys], s=38, marker="o", color="#17557a",
           label="Targeted label corruption (15 exposed positions per seed)", zorder=3)
ax.scatter(bd_pp, [y - 0.12 for y in ys], s=40, marker="D", color="#a8572a",
           label="Clean-label backdoor (145 exposed positions per seed)", zorder=3)
ax.set_yticks(ys); ax.set_yticklabels([f"Seed {i}" for i in range(5)])
ax.set_xlim(-10, 72); ax.set_ylim(-0.6, 4.6)
ax.set_xlabel("Scenario minus matched clean diversion rate (pp)")
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.22), ncol=1, frameon=False, fontsize=8.8)
fig.savefig(f"{OUT}/Figure_2.png", dpi=600, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)

# ---------------- Figure 3: repair/hold decomposition ----------------
rows = [("Targeted\n(75 pairs)", 18 / 75 * 100, 19 / 75 * 100),
        ("Clean-label\n(725 pairs)", 71 / 725 * 100, 23 / 725 * 100)]
fig, ax = plt.subplots(figsize=(6.6, 2.3))
for x in range(0, 51, 10):
    ax.axvline(x, color=GRID, lw=0.5, zorder=0)
for i, (lab, r, h) in enumerate(rows):
    y = 1 - i
    ax.barh(y, r, height=0.5, color=C_REP, label="Verified repair" if i == 0 else None, zorder=2)
    ax.barh(y, h, left=r, height=0.5, color=C_HOLD, label="Hold" if i == 0 else None, zorder=2)
    ax.text(r / 2, y, f"{r:.2f}", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
    if h > 6:
        ax.text(r + h / 2, y, f"{h:.2f}", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
    else:
        ax.annotate(f"{h:.2f}", (r + h / 2, y + 0.25), (r + h / 2, y + 0.48), ha="center",
                    va="bottom", fontsize=9, color="#8a4316", fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color="#8a4316", lw=0.8))
    ax.text(r + h + 0.8, y, f"{r + h:.2f} pp", va="center", fontsize=9.5, fontweight="bold", color=INK)
ax.set_yticks([1, 0]); ax.set_yticklabels([r[0] for r in rows])
ax.set_xlim(0, 56); ax.set_ylim(-0.5, 1.65)
ax.set_xlabel("Excess diversion over matched clean feedback (pp)")
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2, frameon=False, fontsize=9)
fig.savefig(f"{OUT}/Figure_5.png", dpi=600, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)
print("ok")

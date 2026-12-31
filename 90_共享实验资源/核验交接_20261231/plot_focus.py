from pathlib import Path as P
start='''"""Q02 图 1。默认只核对数据及构图，--save 导出 PDF。"""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--save", action="store_true")
args = parser.parse_args()
here = Path(__file__).resolve().parent
archive = here.parents[4] / "99_历史归档/评审记录/全项目Q02/理论"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42, "axes.axisbelow": True})
blue, red = "#006D77", "#B94324"
'''
end='''
if args.save:
    fig.savefig(here / "图1.pdf", bbox_inches="tight")
plt.close(fig)
print("OK", here, "rows", len(rows))
'''
code={}
code['A03']='''
with (archive / "E02/A03.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 332 and all(F(r["lower"]) == F(r["upper"]) for r in rows)
fig, axes = plt.subplots(2, 2, figsize=(8, 5), layout="constrained")
wins = 0
for ax, (c, b) in zip(axes.flat, [(5, 3), (3, 5), (7, 4), (1, 4)]):
    group = [r for r in rows if (int(r["c"]), int(r["b"])) == (c, b)]
    budget = [int(r["B"]) for r in group]
    assert budget == list(range(c+b, 91))
    gain = np.array([abs(float(r["linear_error"])) - abs(float(r["error"])) for r in group])
    wins += int((gain > 0).sum())
    ax.axhline(0, color="0.4", lw=.7)
    ax.scatter(budget, gain, c=np.where(gain > 0, blue, red), s=10)
    ax.set_title(f"(c, b) = ({c}, {b})", loc="left")
    ax.grid(axis="y", alpha=.2)
assert wins == 208
fig.supxlabel("Integer budget B")
fig.supylabel("Absolute error reduction")
'''
code['H02']='''
with (here.parent / "补充/E04/有理证书.csv").open() as f:
    rows = list(csv.DictReader(f))
groups = {}
for r in rows:
    key = tuple(F(r[k]) for k in ("ds", "mu", "eps"))
    pair = (int(r["i"]), int(r["j"]))
    groups.setdefault(key, {}).setdefault(pair, []).append((F(r["lower"]), F(r["upper"])))
assert len(rows) == 640 and len(groups) == 10
fig, ax = plt.subplots(figsize=(7, 4.8), layout="constrained")
closed = 0
labels = []
for n, (key, pairs) in enumerate(groups.items()):
    assert len(pairs) == 16 and all(len(v) == 4 for v in pairs.values())
    upper = []
    for shared in (True, False):
        bounds = [min(max(v[k] for v in values) for (i, j), values in pairs.items()
                      if not shared or i == j) for k in (0, 1)]
        closed += bounds[0] == bounds[1]
        assert 0 <= bounds[1] - bounds[0] < F(6, 10**18)
        upper.append(bounds[1])
    if key == (F(1,100), F(1,50), F(1,100)):
        assert upper[0] - upper[1] == F(1133,27600)
    labels.append(", ".join(f"{float(v):g}" for v in key))
    ax.plot(list(map(float, upper)), [n, n], color="0.65", lw=2)
    for j, name in enumerate(("Shared", "Separate")):
        ax.scatter(float(upper[j]), n, marker=("o","x")[j], color=(red,blue)[j],
                   label=name if n == 0 else None, zorder=3)
assert closed == 19
ax.set_yticks(range(10), labels)
ax.set_ylabel(r"Error limits $(\\eta, \\mu, \\epsilon)$")
ax.set_xlabel("Upper bound on optimal loss")
ax.invert_yaxis()
ax.legend(frameon=False, loc="upper right")
ax.grid(axis="x", alpha=.2)
'''
code['H03']='''
with (archive / "E01/H03.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 448
fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
rho = np.linspace(0, .25, 501)
ax.axhline(0, color="0.35", lw=.9)
for p, threshold, color in [(F(3,20), F(1550,8967), red),
                            (F(3390,26789), F(180761,924837), blue)]:
    gains = [(F(r["gain0"]), F(r["gain1"])) for r in rows if F(r["p"]) == p]
    assert len(gains) == 64
    assert max((1-threshold)*a + threshold*b for a,b in gains) == 0
    y = np.max([(1-rho)*float(a) + rho*float(b) for a,b in gains], axis=0)
    ax.plot(rho*100, y, color=color, lw=2, label=f"p = {p}")
    x = 100*float(threshold)
    ax.axvline(x, color=color, ls=":", lw=1)
    ax.scatter(x, 0, color=color)
    ax.annotate(f"{x:.2f}%", (x, 0), xytext=((-5,-15) if color == red else (5,9)),
                textcoords="offset points", ha="right" if color == red else "left", color=color)
ax.set(xlabel="Receipt duplication probability (%)", ylabel="Best verification gain")
ax.legend(frameon=False)
'''
for k,v in code.items():
 p=P('03_在研论文/重点研究')/k/'课题/复现/图片/图1.py'
 p.write_text(start+v+end)

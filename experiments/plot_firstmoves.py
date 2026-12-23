"""Draw results/figures/pie_all_firstmoves.png and results/pie_all_firstmoves.md from the CSV."""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = os.path.dirname(__file__)
RES = os.path.join(HERE, "..", "results")

rows = list(csv.DictReader(open(os.path.join(RES, "pie_all_firstmoves.csv"), encoding="utf-8")))
for r in rows:
    for k in ("sente_score", "ci95_low", "ci95_high"):
        r[k] = float(r[k])
    r["contains"] = r["ci95_low"] <= 0.5 <= r["ci95_high"]
rows.sort(key=lambda r: -r["sente_score"])

# Markdown table
L = ["# 初手30通りの実戦勝率", "",
     "将棋AI自己対戦（やねうら王＋水匠5、1手3万ノード、2〜7手目を最善−40cp以内から抽選）。先手得点の高い順。", "",
     "| 初手 | USI | 評価値(先手,cp) | 局数 | 先手の得点 [95%CI] | 5割と区別できない |",
     "|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['name']} | {r['usi']} | {r['eval_cp_sente']} | {r['games']} | "
             f"{r['sente_score']:.3f} [{r['ci95_low']:.3f}, {r['ci95_high']:.3f}] | {'○' if r['contains'] else ''} |")
near = sorted(rows, key=lambda r: abs(r["sente_score"] - 0.5))[:8]
L += ["", "5割に近い順（上位8）: " + "、".join(f"{r['name']} {r['sente_score']:.2f}" for r in near)]
open(os.path.join(RES, "pie_all_firstmoves.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

# Figure
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
fig, ax = plt.subplots(figsize=(7, 9))
ys = list(range(len(rows)))[::-1]
for y, r in zip(ys, rows):
    col = "#257de0" if r["contains"] else "#b8b8b8"
    ax.plot([r["ci95_low"], r["ci95_high"]], [y, y], color=col, linewidth=2)
    ax.plot([r["sente_score"]], [y], "o", color=col, markersize=7, markeredgecolor="white", markeredgewidth=1.5)
ax.set_yticks(ys)
ax.set_yticklabels([r["name"] for r in rows], fontsize=9)
ax.axvline(0.5, color="#666666", linestyle="--", linewidth=1)
ax.grid(axis="x", color="#e6e6e6")
ax.set_xlabel("先手の実得点と95%信頼区間（青＝5割と区別できない初手）")
ax.set_title("初手30通りの実戦勝率（将棋AI自己対戦）", fontsize=11)
fig.tight_layout()
os.makedirs(os.path.join(RES, "figures"), exist_ok=True)
fig.savefig(os.path.join(RES, "figures", "pie_all_firstmoves.png"))
print("wrote results/pie_all_firstmoves.md and results/figures/pie_all_firstmoves.png")

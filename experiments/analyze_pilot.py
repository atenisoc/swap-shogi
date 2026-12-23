"""Analyse Phase-1 pilot logs (rule v0.1) -> results/pilot_summary.md, results/pilot_metrics.json, figures.

Inputs (written by run_pilot.py): results/pilot_p21.jsonl (with --games), pilot_p15.jsonl,
pilot_p31.jsonl, pilot_A.jsonl.
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "src"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

from swapshogi.stats import mean_ci  # noqa: E402
from swapshogi.winprob import cp_to_score  # noqa: E402
from swapshogi.features import board_key  # noqa: E402

RES = os.path.join(HERE, "..", "results")
FIG = os.path.join(RES, "figures")
os.makedirs(FIG, exist_ok=True)
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break
C1, C2, C3, INK2 = "#257de0", "#f47230", "#00b894", "#666666"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "figure.dpi": 150})


def load(name):
    p = os.path.join(RES, name)
    return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []


def fmt(m):
    return f"{m[0]:.3f} [{m[1]:.3f}, {m[2]:.3f}]"


def position_metrics(recs):
    n = len(recs)
    vstar = [r["adjust"]["v_gote_best"] for r in recs]
    delta = [r["adjust"]["delta"] for r in recs]
    out = {"n": n, "unique": len({board_key(r["position"]["sfen"]) for r in recs}),
           "vstar_mean": sum(vstar) / n, "delta_mean": sum(delta) / n,
           "delta_median": sorted(delta)[n // 2],
           "adjust_is_best_rate": sum(r["adjust"]["adjust_move"] == r["adjust"]["gote_best_move"] for r in recs) / n,
           "chooser_sente_rate": sum(r["adjust"]["chooser_side"] == "sente" for r in recs) / n,
           "n_legal_mean": sum(r["adjust"]["n_legal"] for r in recs) / n,
           "openings": dict(Counter(r["position"]["opening"] for r in recs)),
           "cost_s": {k: sum(r["cost_s"].get(k, 0) for r in recs) / n for k in ("generate", "adjust", "games")}}
    for eps in (0.0, 0.02, 0.05):
        out[f"adjustable_eps{eps}"] = sum(v <= 0.5 + eps for v in vstar) / n
    for t in (0.02, 0.05):
        out[f"delta_le_{t}"] = sum(d <= t for d in delta) / n
    return out


def game_metrics(recs, A):
    g = {"A_sente": mean_ci([r["game"]["sente_score"] for r in A]) if A else None}
    for c in "BCD":
        g[f"{c}_sente"] = mean_ci([r["games"][c]["sente_score"] for r in recs])
    ch = [r["games"]["D"]["sente_score"] if r["adjust"]["chooser_side"] == "sente"
          else 1 - r["games"]["D"]["sente_score"] for r in recs]
    g["E_chooser"] = mean_ci(ch)
    sub = [r for r in recs if abs(r["adjust"]["v_gote_best"] - 0.5) <= 0.05]
    g["F_n"] = len(sub)
    g["F_sente"] = mean_ci([r["games"]["C"]["sente_score"] for r in sub]) if len(sub) > 1 else None
    return g


def fit_coef(pairs):
    best = None
    for c in range(100, 3001, 25):
        err = sum((s - 1 / (1 + math.exp(-max(min(cp, 30000), -30000) / c))) ** 2 for cp, s in pairs)
        if best is None or err < best[1]:
            best = (c, err)
    return best[0]


def main():
    r21 = [r for r in load("pilot_p21.jsonl") if "games" in r]
    sets = [("15手", load("pilot_p15.jsonl")), ("21手", r21), ("31手", load("pilot_p31.jsonl"))]
    seen, A = set(), []
    for r in load("pilot_A.jsonl"):  # identical prefixes give identical deterministic games
        k = " ".join(r["prefix"])
        if k not in seen:
            seen.add(k)
            A.append(r)
    pm = {k: position_metrics(v) for k, v in sets if v}
    gm = game_metrics(r21, A) if r21 else {}
    pairs = []
    for r in r21:
        pairs.append((r["adjust"]["cp_gote_best"], r["games"]["C"]["sente_score"]))
        if r["games"]["D"].get("same_as") != "C":
            pairs.append((r["adjust"]["cp_adjusted"], r["games"]["D"]["sente_score"]))
    coef = fit_coef(pairs) if pairs else None

    fig, ax = plt.subplots(figsize=(7, 3.6))
    bins = [i / 40 for i in range(41)]
    for (label, rs), col in zip(sets, (C1, C2, C3)):
        if rs:
            ax.hist([r["adjust"]["v_gote_best"] for r in rs], bins=bins, histtype="step", linewidth=2,
                    color=col, label=f"{label}（{len(rs)}局面）")
    ax.axvline(0.5, color=INK2, linestyle="--", linewidth=1)
    ax.set_xlabel("V*：後手が最善手を指した後の先手期待得点（評価値換算）")
    ax.set_ylabel("局面数")
    ax.set_title("後手の最善手でも先手が有利か（V*>0.5 は調整不能）", fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "vstar_hist.png"))

    L = ["# Phase 1 予備実験 結果サマリー（自動生成）", "",
         "| 指標 | " + " | ".join(pm) + " |", "|---|" + "---|" * len(pm)]
    for name, key, f in [("局面数", "n", "{}"), ("P(V*≤0.50)", "adjustable_eps0.0", "{:.0%}"),
                         ("P(V*≤0.55)", "adjustable_eps0.05", "{:.0%}"), ("δ中央値", "delta_median", "{:.3f}"),
                         ("δ≤0.05", "delta_le_0.05", "{:.0%}"), ("調整手＝最善手", "adjust_is_best_rate", "{:.0%}"),
                         ("選択者が先手", "chooser_sente_rate", "{:.0%}")]:
        L.append(f"| {name} | " + " | ".join(f.format(m[key]) for m in pm.values()) + " |")
    if gm:
        L += ["", "| 条件 | 平均得点 [95%CI] |", "|---|---|"]
        if gm["A_sente"]:
            L.append(f"| A 通常将棋（先手, n={len(A)}） | {fmt(gm['A_sente'])} |")
        for c in "BCD":
            L.append(f"| {c}（先手, n={len(r21)}） | {fmt(gm[c + '_sente'])} |")
        L.append(f"| E 選択者 | {fmt(gm['E_chooser'])} |")
        if gm["F_sente"]:
            L.append(f"| F AI互角のみ（先手, n={gm['F_n']}） | {fmt(gm['F_sente'])} |")
        L += ["", f"評価値→得点の換算係数の当てはめ: c ≈ {coef}（{len(pairs)}組）"]
    open(os.path.join(RES, "pilot_summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump({"positions": pm, "games": gm, "fitted_coef": coef},
              open(os.path.join(RES, "pilot_metrics.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()

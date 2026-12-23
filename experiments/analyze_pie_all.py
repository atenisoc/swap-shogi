"""Aggregate first-move self-play logs into results/pie_all_firstmoves.csv (+ .md), then draw the figure.

Reads every results/pie_firstmove*.jsonl or .jsonl.gz (written by run_pie_firstmove.py), removes duplicate
prefixes across files/workers, and needs results/check_first_move_pie.json for the eval column.
Usage: python experiments/analyze_pie_all.py
"""
import csv
import gzip
import json
import glob
import os
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import cshogi  # noqa: E402
from swapshogi.stats import mean_ci  # noqa: E402

RES = os.path.join(HERE, "..", "results")
KANJI_RANK = "一二三四五六七八九"
PIECE = {cshogi.PAWN: "歩", cshogi.LANCE: "香", cshogi.KNIGHT: "桂", cshogi.SILVER: "銀",
         cshogi.GOLD: "金", cshogi.BISHOP: "角", cshogi.ROOK: "飛", cshogi.KING: "玉"}
SPECIAL = {"4i5h": "▲5八金右", "6i5h": "▲5八金左"}


def jname(usi):
    if usi in SPECIAL:
        return SPECIAL[usi]
    b = cshogi.Board()
    pt = b.piece(cshogi.move_from(b.move_from_usi(usi))) & 15
    f, r = int(usi[2]), "abcdefghi".index(usi[3])
    return f"▲{f}{KANJI_RANK[r]}{PIECE[pt]}"


def main():
    evals = {m: cp for m, cp, u in json.load(open(os.path.join(RES, "check_first_move_pie.json")))}
    by, seen, dup = defaultdict(list), set(), 0
    files = sorted(glob.glob(os.path.join(RES, "pie_firstmove*.jsonl")))
    files += [f for f in sorted(glob.glob(os.path.join(RES, "pie_firstmove*.jsonl.gz")))
              if f[:-3] not in files]
    for fn in files:
        for l in (gzip.open(fn, "rt") if fn.endswith(".gz") else open(fn)):
            r = json.loads(l)
            k = " ".join(r["prefix"])
            if k in seen:
                dup += 1
                continue
            seen.add(k)
            by[r["first"]].append(r["game"]["sente_score"])
    rows = []
    for m, xs in by.items():
        mu, lo, hi = mean_ci(xs)
        rows.append([m, jname(m), evals.get(m, ""), len(xs), round(mu, 3), round(lo, 3), round(hi, 3)])
    rows.sort(key=lambda r: -r[4])
    with open(os.path.join(RES, "pie_all_firstmoves.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["usi", "name", "eval_cp_sente", "games", "sente_score", "ci95_low", "ci95_high"])
        w.writerows(rows)
    print(f"{len(rows)} first moves, {sum(r[3] for r in rows)} games, {dup} duplicates removed")
    subprocess.run([sys.executable, os.path.join(HERE, "plot_firstmoves.py")], check=True)


if __name__ == "__main__":
    main()

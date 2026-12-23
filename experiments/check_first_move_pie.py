"""Pie rule on the standard start: engine evaluation of every Sente first move.
U(m) = Sente's expected score after m (Gote to move), via cp->score (c=600, provisional).

Usage: python experiments/check_first_move_pie.py ENGINE EVALDIR [NODES=3000000]
Writes results/check_first_move_pie.json as [[usi, cp_sente, U], ...].
Note: with Threads=2 the search is not deterministic; values move by a few tens of cp between runs.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import cshogi  # noqa: E402
from swapshogi.engine import USIEngine, default_options  # noqa: E402
from swapshogi.winprob import cp_to_score  # noqa: E402
from swapshogi.generate import STARTPOS  # noqa: E402

opts = default_options(sys.argv[2])
opts["Threads"] = "2"
e = USIEngine(sys.argv[1], opts)
nodes = int(sys.argv[3]) if len(sys.argv) > 3 else 3000000
rows = []
for m in [cshogi.move_to_usi(x) for x in cshogi.Board().legal_moves]:
    r = e.search(STARTPOS, [m], nodes=nodes)
    cp_sente = -(r.best.cp if r.best else 0)
    rows.append((m, cp_sente, round(cp_to_score(cp_sente), 4)))
rows.sort(key=lambda x: -x[1])
json.dump(rows, open("results/check_first_move_pie.json", "w"), indent=1)
for m, cp, u in rows:
    print(f"{m:6s} {cp:+5d}cp  U={u:.3f}")
e.close()

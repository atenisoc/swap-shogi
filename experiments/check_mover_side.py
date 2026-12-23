"""Check of the "adjuster must be the side to move" correction (rule v0.2).

Takes the ply-20 prefix (Sente to move) of each pilot opening in results/pilot_p21.jsonl
and lets Sente adjust. Mover's expected score U(m) = 1 - P(opponent | after m).
delta = min |U - 0.5| over moves re-searched at 300k nodes.

Usage: python experiments/check_mover_side.py ENGINE EVALDIR
"""
import json
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import cshogi  # noqa: E402
from swapshogi.engine import USIEngine, default_options  # noqa: E402
from swapshogi.winprob import cp_to_score  # noqa: E402


def work(recs, q):
    try:
        e = USIEngine(sys.argv[1], default_options(sys.argv[2]))
        for r in recs:
            b = cshogi.Board()
            for m in r["position"]["moves"][:20]:
                b.push_usi(m)
            sfen = b.sfen()
            U = {}
            for m in [cshogi.move_to_usi(x) for x in b.legal_moves]:
                res = e.search(sfen, [m], nodes=30000)
                U[m] = 1 - cp_to_score(res.best.cp if res.best else 0)
            top = sorted(U, key=lambda m: abs(U[m] - 0.5))[:6]
            best = max(U, key=U.get)
            deep = {}
            for m in set(top + [best]):
                res = e.search(sfen, [m], nodes=300000)
                deep[m] = 1 - cp_to_score(res.best.cp if res.best else 0)
            adj = min(deep, key=lambda m: abs(deep[m] - 0.5))
            q.put({"seed": r["seed"], "u_best": deep[best], "u_adj": deep[adj],
                   "delta": abs(deep[adj] - 0.5), "adj_is_best": adj == best})
        e.close()
    finally:
        q.put(None)


if __name__ == "__main__":
    recs = [json.loads(l) for l in open("results/pilot_p21.jsonl")]
    q = mp.Queue()
    ps = [mp.Process(target=work, args=(recs[i::2], q)) for i in range(2)]
    [p.start() for p in ps]
    out, done = [], 0
    while done < 2:
        x = q.get()
        if x is None:
            done += 1
        else:
            out.append(x)
    json.dump(out, open("results/check_mover_side.json", "w"), indent=1)
    n = len(out)
    s = sorted(o["delta"] for o in out)
    print("n", n)
    print("adjustable P(U_best>=0.5): %.0f%%" % (100 * sum(o["u_best"] >= 0.5 for o in out) / n))
    print("delta median %.3f | <=0.02: %.0f%% | <=0.05: %.0f%%" % (
        s[n // 2], 100 * sum(d <= 0.02 for d in s) / n, 100 * sum(d <= 0.05 for d in s) / n))
    print("adjust==best: %.0f%%" % (100 * sum(o["adj_is_best"] for o in out) / n))

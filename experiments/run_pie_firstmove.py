"""Pie Shogi on the standard start: self-play after a fixed Sente first move.

Diversity: plies 2..(1+K) are sampled near-best (window 40cp, temperature 25cp);
the engine then plays both sides at a fixed node budget. Each worker skips prefixes it
already played; cross-worker duplicates are removed at analysis time, so every counted
game is a distinct sample.

Usage:
    python experiments/run_pie_firstmove.py ENGINE EVALDIR OUT.jsonl MOVE[,MOVE..] N_PER_MOVE [WORKERS] [NODES]
Example (the 7 moves of the first run, ~100 games each):
    python experiments/run_pie_firstmove.py yo eval results/pie_firstmove.jsonl \
        1g1f,4i4h,7i6h,5i6h,2g2f,7g7f,1i1h 100
"""
import json
import math
import multiprocessing as mp
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import cshogi  # noqa: E402
from swapshogi.engine import USIEngine, default_options  # noqa: E402
from swapshogi.generate import STARTPOS  # noqa: E402
from swapshogi.play import PlayConfig, play_game  # noqa: E402

K, WIN, TEMP = 6, 40, 25.0
NODES = int(sys.argv[7]) if len(sys.argv) > 7 else 30000


def sample_prefix(e, first, rng):
    moves = [first]
    for _ in range(K):
        r = e.search(STARTPOS, moves, nodes=NODES, multipv=5)
        best = r.lines[0].cp
        c = [l for l in r.lines if l.cp >= best - WIN]
        w = [math.exp((l.cp - best) / TEMP) for l in c]
        moves.append(rng.choices(c, weights=w)[0].move)
    return moves


def work(tasks, q):
    try:
        e = USIEngine(sys.argv[1], default_options(sys.argv[2]))
        both = {cshogi.BLACK: e, cshogi.WHITE: e}
        seen = set()
        for first, seed in tasks:
            rng = random.Random(seed)
            for _ in range(20):
                pre = sample_prefix(e, first, rng)
                if " ".join(pre) not in seen:
                    break
            else:
                continue
            seen.add(" ".join(pre))
            b = cshogi.Board()
            for m in pre:
                b.push_usi(m)
            g = play_game(both, b.sfen(), len(pre), PlayConfig(nodes=NODES))
            q.put({"first": first, "seed": seed, "prefix": pre, "game": g.to_dict(),
                   "engine": e.id_name, "nodes": NODES})
        e.close()
    finally:
        q.put(None)


if __name__ == "__main__":
    out, moves, n = sys.argv[3], sys.argv[4].split(","), int(sys.argv[5])
    workers = int(sys.argv[6]) if len(sys.argv) > 6 else 2
    tasks = [(m, 10000 * i + j) for i, m in enumerate(moves) for j in range(n)]
    random.Random(0).shuffle(tasks)
    q = mp.Queue()
    ps = [mp.Process(target=work, args=(tasks[w::workers], q)) for w in range(workers)]
    [p.start() for p in ps]
    done = k = 0
    with open(out, "a") as f:
        while done < workers:
            rec = q.get()
            if rec is None:
                done += 1
                continue
            f.write(json.dumps(rec) + "\n")
            f.flush()
            k += 1
            if k % 25 == 0:
                print(k, flush=True)

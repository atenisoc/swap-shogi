"""Phase-1 pilot (original rule v0.1): generate -> adjust -> self-play, one JSON line per start position.

Usage (see docs/methodology.md for the meaning of each condition):
    python experiments/run_pilot.py --engine PATH --evaldir DIR --plies 21 --n 100 \
        --seed0 1000 --workers 2 --out results/pilot_p21.jsonl --games
    python experiments/run_pilot.py ... --baseline-a 60 --seed0 5000 --out results/pilot_A.jsonl

Every seed is independent; results are appended so an interrupted run can resume.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import cshogi  # noqa: E402

from swapshogi.engine import USIEngine, default_options  # noqa: E402
from swapshogi.generate import GenConfig, generate_one  # noqa: E402
from swapshogi.adjust import AdjustConfig, adjust  # noqa: E402
from swapshogi.play import PlayConfig, play_game  # noqa: E402


def after(sfen: str, mv: str) -> str:
    b = cshogi.Board(sfen)
    b.push_usi(mv)
    return b.sfen()


def worker(args, seeds, q):
    try:
        _worker(args, seeds, q)
    finally:
        q.put(None)  # never leave the parent waiting if a worker crashes


def _worker(args, seeds, q):
    eng = USIEngine(args.engine, default_options(args.evaldir), name="w")
    both = {cshogi.BLACK: eng, cshogi.WHITE: eng}
    gcfg = GenConfig(plies=args.plies, nodes=args.gen_nodes)
    acfg = AdjustConfig(stage1_nodes=args.adj_nodes1, stage2_nodes=args.adj_nodes2)
    pcfg = PlayConfig(nodes=args.game_nodes)
    for seed in seeds:
        t0 = time.time()
        if args.baseline_a:
            # Condition A: normal shogi; only the first `a_plies` plies are sampled
            # near-best (window 30cp) to obtain distinct games.
            p = generate_one(eng, seed, GenConfig(plies=args.a_plies, nodes=args.gen_nodes,
                                                   window_cp=30, temperature_cp=20, final_nodes=10000,
                                                   require_odd=False))
            g = play_game(both, p.sfen, p.plies, pcfg)
            rec = {"cond": "A", "seed": seed, "prefix": p.moves, "game": g.to_dict()}
        else:
            p = generate_one(eng, seed, gcfg)
            t1 = time.time()
            a = adjust(eng, p.sfen, acfg)
            t2 = time.time()
            rec = {"seed": seed, "position": p.to_dict(), "adjust": a,
                   "cost_s": {"generate": round(t1 - t0, 2), "adjust": round(t2 - t1, 2)},
                   "budget": {"gen_nodes": gcfg.nodes, "gen_final_nodes": gcfg.final_nodes,
                              "adj_nodes1": acfg.stage1_nodes, "adj_nodes2": acfg.stage2_nodes,
                              "game_nodes": pcfg.nodes}}
            if args.games:
                games = {}
                games["B"] = play_game(both, p.sfen, p.plies, pcfg).to_dict()
                sC = after(p.sfen, a["gote_best_move"])
                games["C"] = play_game(both, sC, p.plies + 1, pcfg).to_dict()
                if a["adjust_move"] == a["gote_best_move"]:
                    games["D"] = dict(games["C"], same_as="C")
                else:
                    sD = after(p.sfen, a["adjust_move"])
                    games["D"] = play_game(both, sD, p.plies + 1, pcfg).to_dict()
                rec["games"] = games
                rec["cost_s"]["games"] = round(time.time() - t2, 2)
        rec["engine"] = eng.id_name
        q.put(rec)
    eng.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--evaldir", required=True)
    ap.add_argument("--plies", type=int, default=21)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed0", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", required=True)
    ap.add_argument("--games", action="store_true")
    ap.add_argument("--baseline-a", type=int, default=0, help="play N games of condition A instead")
    ap.add_argument("--a-plies", type=int, default=6)
    ap.add_argument("--gen-nodes", type=int, default=50000)
    ap.add_argument("--adj-nodes1", type=int, default=30000)
    ap.add_argument("--adj-nodes2", type=int, default=300000)
    ap.add_argument("--game-nodes", type=int, default=30000)
    args = ap.parse_args()

    n = args.baseline_a or args.n
    done = set()
    if os.path.exists(args.out):
        with open(args.out) as f:
            done = {json.loads(l)["seed"] for l in f if l.strip()}
    seeds = [s for s in range(args.seed0, args.seed0 + n) if s not in done]
    chunks = [seeds[i::args.workers] for i in range(args.workers)]
    q: mp.Queue = mp.Queue()
    procs = [mp.Process(target=worker, args=(args, c, q)) for c in chunks if c]
    for p in procs:
        p.start()
    finished = 0
    k = len(done)
    with open(args.out, "a") as f:
        while finished < len(procs):
            rec = q.get()
            if rec is None:
                finished += 1
                continue
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            k += 1
            print(f"[{k}/{n}] seed={rec['seed']}", flush=True)
    for p in procs:
        p.join()


if __name__ == "__main__":
    main()

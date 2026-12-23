"""Adjustment step (rule step 3): evaluate every legal Gote move.

Two-stage search: every legal move m is evaluated by searching T(s,m)
(Sente to move) with ``stage1_nodes``; the ``refine_k`` moves whose V is
closest to 1/2, plus Gote's best move, are re-searched with
``stage2_nodes``. The final V of a move is the deepest estimate available.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import cshogi

from .engine import USIEngine
from .winprob import cp_to_score, DEFAULT_COEF
from .theory import swap_outcome


@dataclass
class AdjustConfig:
    stage1_nodes: int = 30000
    stage2_nodes: int = 300000
    refine_k: int = 6
    coef: float = DEFAULT_COEF


@dataclass
class MoveEval:
    move: str
    cp_sente: int       # eval of T(s,m) from Sente (side to move) perspective
    v: float            # Sente expected score
    nodes: int


def evaluate_moves(engine: USIEngine, sfen: str, cfg: AdjustConfig) -> dict[str, MoveEval]:
    board = cshogi.Board(sfen)
    assert board.turn == cshogi.WHITE, "s must have Gote to move"
    moves = [cshogi.move_to_usi(m) for m in board.legal_moves]
    out: dict[str, MoveEval] = {}
    engine.new_game()
    for mv in moves:
        r = engine.search(sfen, [mv], nodes=cfg.stage1_nodes)
        cp = r.best.cp if r.best else 0
        if r.bestmove == "resign":
            cp = -100000
        if r.bestmove == "win":
            cp = 100000
        out[mv] = MoveEval(mv, cp, cp_to_score(cp, cfg.coef), cfg.stage1_nodes)
    ranked = sorted(out.values(), key=lambda e: abs(e.v - 0.5))[:cfg.refine_k]
    gote_best = min(out.values(), key=lambda e: e.v)
    for e in {x.move: x for x in ranked + [gote_best]}.values():
        r = engine.search(sfen, [e.move], nodes=cfg.stage2_nodes)
        cp = r.best.cp if r.best else e.cp_sente
        out[e.move] = MoveEval(e.move, cp, cp_to_score(cp, cfg.coef), cfg.stage2_nodes)
    return out


def adjust(engine: USIEngine, sfen: str, cfg: AdjustConfig) -> dict:
    evals = evaluate_moves(engine, sfen, cfg)
    # only moves evaluated at stage-2 depth compete for the adjusting move,
    # so that shallow noise cannot create a spurious "perfect" move
    deep = {m: e.v for m, e in evals.items() if e.nodes == cfg.stage2_nodes}
    o = swap_outcome(deep)
    allv = {m: e.v for m, e in evals.items()}
    return {
        "n_legal": len(evals),
        "adjust_move": o.adjust_move,
        "v_adjusted": o.v_after,
        "cp_adjusted": evals[o.adjust_move].cp_sente,
        "delta": o.delta,
        "chooser_side": o.chooser_side,
        "gote_best_move": o.gote_best_move,
        "v_gote_best": o.v_best_for_gote,
        "cp_gote_best": evals[o.gote_best_move].cp_sente,
        "v_min_stage1": min(allv.values()),
        "adjust_cost_cp": evals[o.adjust_move].cp_sente - evals[o.gote_best_move].cp_sente,
        "moves": {m: [e.cp_sente, round(e.v, 4), e.nodes] for m, e in evals.items()},
        "config": asdict(cfg),
    }

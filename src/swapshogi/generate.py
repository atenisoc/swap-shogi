"""Random-opening generator (rule step 1).

From the initial position, at each ply the engine's MultiPV candidates are
sampled: candidates within ``window_cp`` of the best are kept and drawn with
softmax weights exp((score-best)/temperature). Generation stops after an odd
number of plies, i.e. with Gote to move.

Nothing is silently discarded: every generated position is returned with
its filter flags so that "un-adjustable" positions can be studied.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, asdict, field

import cshogi

from .engine import USIEngine, MATE_CP
from .features import material_balance, opening_type, strategy_label, king_rank_from_home, board_key

STARTPOS = "lnsgkgsnl/1r5b1/ppppppppp/9/9/9/PPPPPPPPP/1B5R1/LNSGKGSNL b - 1"


@dataclass
class GenConfig:
    plies: int = 21
    multipv: int = 5
    nodes: int = 50000
    window_cp: int = 120
    temperature_cp: float = 60.0
    first_random_plies: int = 0  # extra uniform-legal randomness at the very start (0 = off)
    final_nodes: int = 300000    # evaluation of the final position s
    require_odd: bool = True     # False only for the condition-A baseline prefix

    def __post_init__(self):
        if self.require_odd and self.plies % 2 == 0:
            raise ValueError("plies must be odd so that Gote is to move")


@dataclass
class GeneratedPosition:
    seed: int
    plies: int
    moves: list[str]
    sfen: str                    # s, Gote to move
    eval_cp_gote: int            # engine eval of s from Gote (side-to-move) perspective
    best_move_gote: str
    material_sente_minus_gote: int
    opening: str
    sente_strategy: str
    gote_strategy: str
    king_adv_sente: int
    king_adv_gote: int
    in_check: bool
    mate_found: bool
    per_ply_loss_cp: list[int] = field(default_factory=list)  # chosen move vs best, per ply

    def to_dict(self):
        return asdict(self)


def _sample(lines, rng: random.Random, window: int, temp: float):
    best = lines[0].cp
    cands = [l for l in lines if l.cp >= best - window and abs(l.cp) < MATE_CP]
    if not cands:
        cands = [lines[0]]
    w = [math.exp((l.cp - best) / temp) for l in cands]
    r = rng.random() * sum(w)
    acc = 0.0
    for l, wi in zip(cands, w):
        acc += wi
        if r <= acc:
            return l, best - l.cp
    return cands[-1], best - cands[-1].cp


def generate_one(engine: USIEngine, seed: int, cfg: GenConfig) -> GeneratedPosition:
    rng = random.Random(seed)
    board = cshogi.Board()
    moves: list[str] = []
    losses: list[int] = []
    engine.new_game()
    for ply in range(cfg.plies):
        if ply < cfg.first_random_plies:
            mv = cshogi.move_to_usi(rng.choice(list(board.legal_moves)))
            loss = -1
        else:
            res = engine.search(STARTPOS, moves, nodes=cfg.nodes, multipv=cfg.multipv)
            if not res.lines:
                break
            line, loss = _sample(res.lines, rng, cfg.window_cp, cfg.temperature_cp)
            mv = line.move
        board.push_usi(mv)
        moves.append(mv)
        losses.append(loss)
        if board.is_game_over():
            break
    sfen = board.sfen()
    fin = engine.search(sfen, None, nodes=cfg.final_nodes, multipv=1)
    b = fin.best
    return GeneratedPosition(
        seed=seed, plies=len(moves), moves=moves, sfen=sfen,
        eval_cp_gote=b.cp if b else 0, best_move_gote=fin.bestmove,
        material_sente_minus_gote=material_balance(board),
        opening=opening_type(board),
        sente_strategy=strategy_label(board, cshogi.BLACK),
        gote_strategy=strategy_label(board, cshogi.WHITE),
        king_adv_sente=king_rank_from_home(board, cshogi.BLACK),
        king_adv_gote=king_rank_from_home(board, cshogi.WHITE),
        in_check=board.is_check(),
        mate_found=bool(b and b.mate is not None),
        per_ply_loss_cp=losses)


@dataclass
class FilterConfig:
    """Post-hoc filters. Positions are flagged, never deleted."""
    max_abs_material: int = 800
    max_abs_eval_cp: int | None = None   # None = no eval filter
    exclude_check: bool = True
    exclude_mate: bool = True


def filter_flags(p: GeneratedPosition, f: FilterConfig) -> dict[str, bool]:
    return {
        "material_ok": abs(p.material_sente_minus_gote) <= f.max_abs_material,
        "eval_ok": f.max_abs_eval_cp is None or abs(p.eval_cp_gote) <= f.max_abs_eval_cp,
        "check_ok": not (f.exclude_check and p.in_check),
        "mate_ok": not (f.exclude_mate and p.mate_found),
    }


def passes(p: GeneratedPosition, f: FilterConfig) -> bool:
    return all(filter_flags(p, f).values())


def dedupe(positions: list[GeneratedPosition]) -> list[GeneratedPosition]:
    seen = set()
    out = []
    for p in positions:
        k = board_key(p.sfen)
        if k in seen:
            continue
        seen.add(k)
        out.append(p)
    return out

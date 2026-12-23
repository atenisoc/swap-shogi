"""Engine self-play from an arbitrary position with explicit, recorded adjudication."""
from __future__ import annotations

from dataclasses import dataclass, asdict

import cshogi

from .engine import USIEngine, MATE_CP


@dataclass
class PlayConfig:
    nodes: int = 20000
    max_plies: int = 320          # counted from the true initial position
    resign_cp: int = 3000         # side to move resigns when eval <= -resign_cp ...
    resign_count: int = 2         # ... for this many consecutive own moves


@dataclass
class GameResult:
    sente_score: float            # 1 win, 0.5 draw, 0 loss (Sente's perspective)
    reason: str
    plies_played: int
    moves: list[str]

    def to_dict(self):
        return asdict(self)


def play_game(engines: dict[int, USIEngine], sfen: str, start_ply: int, cfg: PlayConfig) -> GameResult:
    """engines: {cshogi.BLACK: e1, cshogi.WHITE: e2} (may be the same object)."""
    board = cshogi.Board(sfen)
    moves: list[str] = []
    low = {cshogi.BLACK: 0, cshogi.WHITE: 0}
    for e in set(engines.values()):
        e.new_game()
    ply = start_ply
    while True:
        stm = board.turn
        if board.is_game_over():
            return GameResult(0.0 if stm == cshogi.BLACK else 1.0, "mate", len(moves), moves)
        rep = board.is_draw(16)
        if rep == cshogi.REPETITION_DRAW:
            return GameResult(0.5, "sennichite", len(moves), moves)
        if rep == cshogi.REPETITION_WIN:   # side to move wins (opponent perpetual check)
            return GameResult(1.0 if stm == cshogi.BLACK else 0.0, "perpetual_check", len(moves), moves)
        if rep == cshogi.REPETITION_LOSE:
            return GameResult(0.0 if stm == cshogi.BLACK else 1.0, "perpetual_check", len(moves), moves)
        if ply >= cfg.max_plies:
            return GameResult(0.5, "max_plies", len(moves), moves)
        r = engines[stm].search(sfen, moves, nodes=cfg.nodes)
        if r.bestmove == "resign":
            return GameResult(0.0 if stm == cshogi.BLACK else 1.0, "resign", len(moves), moves)
        if r.bestmove == "win":  # entering-king declaration
            return GameResult(1.0 if stm == cshogi.BLACK else 0.0, "declaration", len(moves), moves)
        cp = r.best.cp if r.best else 0
        low[stm] = low[stm] + 1 if cp <= -cfg.resign_cp else 0
        if low[stm] >= cfg.resign_count and abs(cp) < MATE_CP:
            return GameResult(0.0 if stm == cshogi.BLACK else 1.0, "adjudicated", len(moves), moves)
        board.push_usi(r.bestmove)
        moves.append(r.bestmove)
        ply += 1

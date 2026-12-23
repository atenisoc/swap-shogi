"""Static position features: material, rook placement (strategy label), king safety proxies."""
from __future__ import annotations

import cshogi

# Conventional piece values (cp-like units, only for filtering "extreme material loss").
VALUES = {
    cshogi.PAWN: 100, cshogi.LANCE: 300, cshogi.KNIGHT: 350, cshogi.SILVER: 500,
    cshogi.GOLD: 550, cshogi.BISHOP: 800, cshogi.ROOK: 1000,
    cshogi.PROM_PAWN: 550, cshogi.PROM_LANCE: 550, cshogi.PROM_KNIGHT: 550,
    cshogi.PROM_SILVER: 550, cshogi.PROM_BISHOP: 1000, cshogi.PROM_ROOK: 1200,
}
HAND_ORDER = [cshogi.PAWN, cshogi.LANCE, cshogi.KNIGHT, cshogi.SILVER,
              cshogi.GOLD, cshogi.BISHOP, cshogi.ROOK]


def material_balance(board: cshogi.Board) -> int:
    """Sente material minus Gote material (board + hand)."""
    s = 0
    for pc in board.pieces:
        if pc == 0:
            continue
        pt = pc & 15
        sign = 1 if pc < 16 else -1
        s += sign * VALUES.get(pt, 0)
    hb, hw = board.pieces_in_hand
    for i, pt in enumerate(HAND_ORDER):
        s += VALUES[pt] * (hb[i] - hw[i])
    return s


def sq_file_rank(sq: int) -> tuple[int, int]:
    return sq // 9 + 1, sq % 9 + 1


def rook_file(board: cshogi.Board, color: int) -> int | None:
    """File (1..9, board coordinates) of the color's unpromoted/promoted rook on board."""
    targets = {cshogi.BROOK, cshogi.BPROM_ROOK} if color == cshogi.BLACK else {cshogi.WROOK, cshogi.WPROM_ROOK}
    for sq, pc in enumerate(board.pieces):
        if pc in targets:
            return sq_file_rank(sq)[0]
    return None


def strategy_label(board: cshogi.Board, color: int) -> str:
    """Coarse label: ibisha (static rook) / furibisha (ranging rook) / no_rook.

    Sente's home rook file is 2; Gote's is 8. Ranging = rook moved to the
    centre or the other wing (Sente: file >= 5, Gote: file <= 5).
    """
    f = rook_file(board, color)
    if f is None:
        return "no_rook"
    if color == cshogi.BLACK:
        return "furibisha" if f >= 5 else "ibisha"
    return "furibisha" if f <= 5 else "ibisha"


def opening_type(board: cshogi.Board) -> str:
    a = strategy_label(board, cshogi.BLACK)
    b = strategy_label(board, cshogi.WHITE)
    if "no_rook" in (a, b):
        return "other"
    if a == "ibisha" and b == "ibisha":
        return "aiibisha"
    if a == "furibisha" and b == "furibisha":
        return "aifuribisha"
    return "taikoukei"  # static vs ranging


def king_rank_from_home(board: cshogi.Board, color: int) -> int:
    """0 = on own back rank, 8 = on opponent's back rank."""
    sq = board.king_square(color)
    _, r = sq_file_rank(sq)
    return 9 - r if color == cshogi.BLACK else r - 1


def board_key(sfen: str) -> str:
    """SFEN without the move counter (used for de-duplication)."""
    parts = sfen.split()
    return " ".join(parts[:3])

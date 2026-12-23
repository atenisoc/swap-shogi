"""Generator / self-play tests with a deterministic fake engine (no real engine needed)."""
import os
import sys
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import cshogi  # noqa: E402

from swapshogi.engine import SearchResult, PV  # noqa: E402
from swapshogi.generate import GenConfig, generate_one, dedupe  # noqa: E402
from swapshogi.play import PlayConfig, play_game  # noqa: E402


class FakeEngine:
    """Scores each legal move by a hash of (position, move): deterministic, engine-free."""
    id_name = "fake"

    def new_game(self):
        pass

    def search(self, sfen, moves=None, nodes=0, multipv=1, searchmoves=None):
        b = cshogi.Board(sfen)
        for m in moves or []:
            b.push_usi(m)
        legal = [cshogi.move_to_usi(m) for m in b.legal_moves]
        scored = sorted(((zlib.crc32((b.sfen() + m).encode()) % 400 - 200, m) for m in legal), reverse=True)
        lines = [PV(move=m, cp=c, mate=None, depth=1, nodes=1, pv=[m]) for c, m in scored[:multipv]]
        return SearchResult(bestmove=lines[0].move if lines else "resign", lines=lines)


def test_reproducible_with_seed():
    e = FakeEngine()
    a = generate_one(e, 42, GenConfig(plies=15))
    b = generate_one(e, 42, GenConfig(plies=15))
    assert a.moves == b.moves and a.sfen == b.sfen


def test_odd_plies_gote_to_move_and_legal():
    e = FakeEngine()
    for seed in range(20):
        p = generate_one(e, seed, GenConfig(plies=21))
        board = cshogi.Board()
        for m in p.moves:
            assert board.is_legal(board.move_from_usi(m))
            board.push_usi(m)
        assert board.turn == cshogi.WHITE
        assert p.plies == 21


def test_even_plies_rejected_unless_allowed():
    try:
        GenConfig(plies=20)
    except ValueError:
        pass
    else:
        raise AssertionError
    GenConfig(plies=20, require_odd=False)


def test_dedupe():
    e = FakeEngine()
    p = generate_one(e, 1, GenConfig(plies=15))
    assert len(dedupe([p, p])) == 1


def test_play_game_terminates_with_valid_result():
    e = FakeEngine()
    g = play_game({cshogi.BLACK: e, cshogi.WHITE: e}, cshogi.Board().sfen(), 0, PlayConfig(max_plies=60))
    assert g.sente_score in (0.0, 0.5, 1.0)
    assert g.plies_played <= 60

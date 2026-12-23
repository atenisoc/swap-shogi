import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import cshogi  # noqa: E402

from swapshogi.theory import (residual_gap, adjusting_move, swap_outcome,  # noqa: E402
                              gap_bound_dense, chooser_value_with_noise)
from swapshogi.winprob import cp_to_score, score_to_cp  # noqa: E402
from swapshogi.stats import wilson, mean_ci, n_for_margin  # noqa: E402
from swapshogi.features import material_balance, opening_type, board_key  # noqa: E402
from swapshogi.engine import _parse_info  # noqa: E402


def test_values_sum_to_one():
    rng = random.Random(0)
    for _ in range(1000):
        vals = {f"m{i}": rng.random() for i in range(rng.randint(1, 40))}
        o = swap_outcome(vals)
        assert abs(o.chooser_value + o.adjuster_value - 1) < 1e-12
        assert o.chooser_value >= 0.5 >= o.adjuster_value
        assert abs(o.delta - residual_gap(vals)) < 1e-12


def test_chooser_never_below_half_under_common_v():
    rng = random.Random(1)
    for _ in range(1000):
        v = rng.random()
        assert chooser_value_with_noise(v, v) >= 0.5


def test_noisy_chooser_can_lose():
    # chooser estimate on wrong side of 1/2 -> chooser gets less than 1/2
    assert chooser_value_with_noise(0.6, 0.45) == 0.4


def test_adjuster_picks_closest_and_tie_breaks_toward_gote():
    vals = {"a": 0.70, "b": 0.48, "c": 0.52, "d": 0.30}
    assert adjusting_move(vals) == "b"
    assert abs(residual_gap(vals) - 0.02) < 1e-12


def test_unadjustable_when_gote_best_still_bad():
    # Even Gote's best move leaves Sente above 1/2: delta = V* - 1/2
    vals = {"a": 0.62, "b": 0.75, "c": 0.90}
    o = swap_outcome(vals)
    assert o.adjust_move == "a" and abs(o.delta - 0.12) < 1e-12
    assert o.chooser_side == "sente"


def test_gap_bound_is_upper_bound():
    rng = random.Random(2)
    for _ in range(1000):
        vals = {f"m{i}": rng.random() for i in range(rng.randint(1, 30))}
        assert gap_bound_dense(vals) >= residual_gap(vals) - 1e-12


def test_winprob_roundtrip_and_symmetry():
    for cp in (-2000, -300, 0, 150, 999):
        assert abs(score_to_cp(cp_to_score(cp)) - cp) < 1e-6
        assert abs(cp_to_score(cp) + cp_to_score(-cp) - 1) < 1e-12
    assert cp_to_score(100000) == 1.0 and cp_to_score(-100000) == 0.0


def test_stats():
    lo, hi = wilson(50, 100)
    assert lo < 0.5 < hi
    m, lo, hi = mean_ci([1, 0, 0.5, 1, 0])
    assert lo < m < hi
    assert n_for_margin(0.05) == 385   # (1.96*0.5/0.05)^2 = 384.2


def test_features_startpos():
    b = cshogi.Board()
    assert material_balance(b) == 0
    assert opening_type(b) == "aiibisha"
    assert board_key(b.sfen()) == "lnsgkgsnl/1r5b1/ppppppppp/9/9/9/PPPPPPPPP/1B5R1/LNSGKGSNL b -"


def test_ranging_rook_label():
    b = cshogi.Board()
    b.push_usi("2h6h")  # Sente rook to the 6th file: shikenbisha
    assert opening_type(b) == "taikoukei"


def test_parse_info():
    idx, pv = _parse_info("info depth 12 seldepth 20 multipv 2 score cp -35 nodes 1000 nps 1 pv 7g7f 3c3d")
    assert idx == 2 and pv.cp == -35 and pv.move == "7g7f"
    idx, pv = _parse_info("info depth 5 score mate 3 nodes 10 pv G*5b")
    assert pv.mate == 3 and pv.cp > 50000
    idx, pv = _parse_info("info depth 5 score mate -2 nodes 10 pv 5a4b")
    assert pv.mate == -2 and pv.cp < -50000

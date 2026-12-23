"""Pure functions implementing the formal model of docs/theory.md.

Notation
--------
s        : generated position, Gote (White) to move
M(s)     : legal Gote moves
T(s, m)  : position after m (Sente to move)
V(x)     : Sente's expected score in x under a fixed player model
delta(s) = min_m |V(T(s,m)) - 1/2|      (residual role gap)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class SwapOutcome:
    adjust_move: str
    v_after: float           # V(T(s, m*))
    delta: float             # |v_after - 0.5|
    chooser_side: str        # "sente" or "gote"
    chooser_value: float     # 0.5 + delta (under common, correct V)
    adjuster_value: float    # 0.5 - delta
    v_best_for_gote: float   # V* = min_m V(T(s,m))  (Gote's best move)
    gote_best_move: str


def residual_gap(values: Mapping[str, float]) -> float:
    """delta(s) for a mapping move -> V(T(s,m))."""
    if not values:
        raise ValueError("no legal moves")
    return min(abs(v - 0.5) for v in values.values())


def adjusting_move(values: Mapping[str, float], tie_break: str = "best_for_gote") -> str:
    """argmin_m |V - 1/2|.

    Ties are broken toward the move that is better for Gote (smaller V),
    then lexicographically, so that the rule is deterministic.
    """
    d = residual_gap(values)
    eps = 1e-12
    cands = [m for m, v in values.items() if abs(abs(v - 0.5) - d) <= eps]
    if tie_break == "best_for_gote":
        cands.sort(key=lambda m: (values[m], m))
    else:
        cands.sort()
    return cands[0]


def chooser_side(v: float) -> str:
    """Side the chooser takes given V (Sente's expected score)."""
    return "sente" if v > 0.5 else ("gote" if v < 0.5 else "sente")


def swap_outcome(values: Mapping[str, float]) -> SwapOutcome:
    m = adjusting_move(values)
    v = values[m]
    d = abs(v - 0.5)
    gb = min(values, key=lambda k: (values[k], k))
    return SwapOutcome(
        adjust_move=m, v_after=v, delta=d, chooser_side=chooser_side(v),
        chooser_value=0.5 + d, adjuster_value=0.5 - d,
        v_best_for_gote=values[gb], gote_best_move=gb)


def gap_bound_dense(values: Mapping[str, float]) -> float:
    """Upper bound on delta from the largest gap around 1/2.

    If min V <= 1/2 <= max V, delta <= (gap containing 1/2) / 2.
    Otherwise delta = distance from 1/2 to the nearest endpoint.
    Always >= delta; returned for diagnostics.
    """
    vs = sorted(values.values())
    if vs[0] > 0.5:
        return vs[0] - 0.5
    if vs[-1] < 0.5:
        return 0.5 - vs[-1]
    lo = max(v for v in vs if v <= 0.5)
    hi = min(v for v in vs if v >= 0.5)
    return (hi - lo) / 2


def chooser_value_with_noise(v_true: float, v_est_chooser: float) -> float:
    """Chooser's true expected score when choosing by an estimate."""
    side = chooser_side(v_est_chooser)
    return v_true if side == "sente" else 1.0 - v_true

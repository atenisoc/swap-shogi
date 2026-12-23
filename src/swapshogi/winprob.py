"""Mapping from engine evaluations to expected scores.

IMPORTANT: the value returned here is a *model* of the expected score for a
particular player model (engine + search budget), not the game-theoretic
value of the position. The logistic coefficient must be calibrated against
actual self-play outcomes; 600 is only the conventional default used in the
YaneuraOu ecosystem. (The Phase-1 pilot fitted about 425, see docs/results.md.)
"""
from __future__ import annotations

import math

DEFAULT_COEF = 600.0


def cp_to_score(cp: float, coef: float = DEFAULT_COEF) -> float:
    """Expected score (0..1) of the side whose perspective ``cp`` is in."""
    if cp >= 50000:
        return 1.0
    if cp <= -50000:
        return 0.0
    return 1.0 / (1.0 + math.exp(-cp / coef))


def score_to_cp(p: float, coef: float = DEFAULT_COEF) -> float:
    p = min(max(p, 1e-9), 1 - 1e-9)
    return -coef * math.log(1.0 / p - 1.0)

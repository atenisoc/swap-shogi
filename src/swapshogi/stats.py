"""Statistics helpers: confidence intervals for mean scores (draws = 0.5)."""
from __future__ import annotations

import math
import random
from typing import Sequence


def wilson(k: float, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def mean_ci(xs: Sequence[float], z: float = 1.96) -> tuple[float, float, float]:
    """Mean and normal-approximation CI. Each element must be one independent sample
    (one distinct start position), never a deterministic repetition."""
    n = len(xs)
    if n == 0:
        return (float("nan"),) * 3
    m = sum(xs) / n
    if n == 1:
        return (m, float("nan"), float("nan"))
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    h = z * sd / math.sqrt(n)
    return (m, m - h, m + h)


def bootstrap_ci(xs: Sequence[float], stat=lambda v: sum(v) / len(v), b: int = 2000,
                 seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(xs)
    vals = sorted(stat([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(b))
    return vals[int(alpha / 2 * b)], vals[int((1 - alpha / 2) * b) - 1]


def n_for_margin(margin: float, sd: float = 0.5, z: float = 1.96) -> int:
    """Games needed so that the CI half-width of a mean score is <= margin."""
    return math.ceil((z * sd / margin) ** 2)

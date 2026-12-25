from collections.abc import Sequence
from itertools import combinations
from math import dist

from pool_coach.billiard.ball import BilliardBall


def contact_points(balls: Sequence[BilliardBall]) -> list[tuple[float, float]]:
    """Estimate contact midpoints for touching or overlapping ball pairs."""
    return [
        ((a.x + b.x) / 2, (a.y + b.y) / 2)
        for a, b in combinations(balls, 2)
        if dist((a.x, a.y), (b.x, b.y)) <= a.get_radius() + b.get_radius()
    ]

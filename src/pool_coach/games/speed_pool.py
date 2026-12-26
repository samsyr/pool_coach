import math
import time
from collections.abc import Sequence

from pool_coach.billiard.ball import BilliardBall
from pool_coach.settings import BALL_DIAMETER, MIN_BALL_COUNT_IN_RACK


def unracked_count(balls: Sequence[BilliardBall]) -> int:
    """Allow a lone cue ball outside the rack before the break."""
    return sum(
        sum(math.hypot(a.x - b.x, a.y - b.y) > 7.5 * BALL_DIAMETER for b in balls) >= 2
        for a in balls
    )


class SpeedPool:
    def __init__(self) -> None:
        self.rack_time = 0.0
        self.is_game_on = False
        self.rack_has_been_ready = False
        self.rack_start_time = 0.0

    def run_frame(
        self, balls: Sequence[BilliardBall], average: float, timestamp: float | None = None
    ) -> str:
        dispersed = unracked_count(balls)
        if balls and dispersed <= 1 and average >= MIN_BALL_COUNT_IN_RACK:
            self.rack_has_been_ready = True
            self.is_game_on = False
            self.rack_time = 0.0
            return f"RACK OF {math.ceil(average - 1)} BALLS IS READY!"
        if self.is_game_on:
            self.rack_time = (
                timestamp if timestamp is not None else time.perf_counter()
            ) - self.rack_start_time
            if average <= 1.05:
                self.is_game_on = False
                self.rack_has_been_ready = False
        elif self.rack_has_been_ready and dispersed > 2:
            self.is_game_on = True
            self.rack_start_time = timestamp if timestamp is not None else time.perf_counter()
        return f"RACK TIME: {self.rack_time:.2f} seconds"

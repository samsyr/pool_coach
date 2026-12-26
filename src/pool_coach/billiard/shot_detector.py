from collections.abc import Sequence

from pool_coach.billiard.ball import BilliardBall
from pool_coach.settings import BALL_MOVEMENT_THRESHOLD, SHOT_SETTLE_SECONDS


class ShotDetector:
    """Keep completion visible until the next movement."""

    def __init__(self, settle_seconds: float = SHOT_SETTLE_SECONDS) -> None:
        if settle_seconds <= 0:
            raise ValueError("settle_seconds must be positive")
        self.settle_seconds = settle_seconds
        self.completed = False
        self._moving = False
        self._still_seconds = 0

    def update(self, balls: Sequence[BilliardBall], elapsed: float) -> bool:
        if any(ball.speed >= BALL_MOVEMENT_THRESHOLD for ball in balls):
            self.completed = False
            self._moving = True
            self._still_seconds = 0
        elif self._moving:
            # Missing detections cannot confirm that the table has settled.
            self._still_seconds = self._still_seconds + elapsed if balls else 0
            if self._still_seconds + 1e-9 >= self.settle_seconds:
                self.completed = True
                self._moving = False
        return self.completed

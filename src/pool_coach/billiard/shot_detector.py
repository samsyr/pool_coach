from collections.abc import Sequence

from pool_coach.billiard.ball import BilliardBall
from pool_coach.settings import BALL_MOVEMENT_THRESHOLD, SHOT_SETTLE_MIN_FRAMES


class ShotDetector:
    """Keep completion visible until the next movement."""

    def __init__(self, settle_frames: int = SHOT_SETTLE_MIN_FRAMES) -> None:
        if settle_frames < 1:
            raise ValueError("settle_frames must be positive")
        self.settle_frames = settle_frames
        self.completed = False
        self._moving = False
        self._still_frames = 0

    def update(self, balls: Sequence[BilliardBall]) -> bool:
        if any(ball.speed >= BALL_MOVEMENT_THRESHOLD for ball in balls):
            self.completed = False
            self._moving = True
            self._still_frames = 0
        elif self._moving:
            # Missing detections cannot confirm that the table has settled.
            self._still_frames = self._still_frames + 1 if balls else 0
            if self._still_frames >= self.settle_frames:
                self.completed = True
                self._moving = False
        return self.completed

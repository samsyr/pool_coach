from __future__ import annotations

import math
from collections.abc import Sequence


class BilliardBall:
    def __init__(
        self,
        ball_id: int,
        xmin: float,
        ymin: float,
        xmax: float,
        ymax: float,
        detection_confidence: float,
    ) -> None:
        self.detection_confidence = detection_confidence
        self.diameter: float = math.dist((xmin, ymin), (xmax, ymax))
        self.xmin: float = xmin
        self.ymin: float = ymin
        self.xmax: float = xmax
        self.ymax: float = ymax
        self.x: float = (xmin + xmax) / 2.0
        self.y: float = (ymin + ymax) / 2.0
        self.id = ball_id
        self.velocity_x: float = 0.0
        self.velocity_y: float = 0.0
        self.speed = 0.0

    def has_neighbour_ball(self, balls: Sequence[BilliardBall]) -> bool:
        max_diameter = max(b.diameter for b in balls) if balls else 0.0
        for ball in balls:
            distance = math.sqrt((self.x - ball.x) ** 2 + (self.y - ball.y) ** 2)
            if 2.5 * max_diameter > distance > 0.0:
                return True
        return False

    def get_diameter(self) -> float:
        return self.diameter

    def get_radius(self) -> float:
        return (abs(self.xmax - self.xmin) + abs(self.ymax - self.ymin)) / 4.0

    def is_moving(self, previous_ball: BilliardBall) -> bool:
        distance = math.sqrt((self.x - previous_ball.x) ** 2 + (self.y - previous_ball.y) ** 2)
        return distance > 0.1  # Threshold for detecting movement

    def to_record(self) -> dict[str, int | float]:
        return {
            "id": self.id,
            "x": self.x,
            "y": self.y,
            "xmin": self.xmin,
            "ymin": self.ymin,
            "xmax": self.xmax,
            "ymax": self.ymax,
            "detection_confidence": self.detection_confidence,
            "speed": self.speed,
        }

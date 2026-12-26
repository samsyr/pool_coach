from __future__ import annotations

import math
from collections import deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from numpy import ndarray
    from ultralytics import YOLO

from pool_coach import settings
from pool_coach.billiard.ball import BilliardBall


class BilliardInference:
    def __init__(
        self,
        yolo_model: YOLO,
        detection_threshold: float = settings.DETECTION_THRESHOLD,
        track_options: dict | None = None,
    ) -> None:
        self.yolo_model = yolo_model
        self.track_options = track_options or {}
        self.detections = []
        self.detection_threshold = detection_threshold
        self.last_ball_counts = deque()
        self.previous_time = None
        self.ball_count_average = 0.0
        self.balls: list[BilliardBall] = []

    def detect_balls_in_frame(self, frame: ndarray, timestamp: float) -> None:
        elapsed = timestamp - self.previous_time if self.previous_time is not None else 0
        self.previous_time = timestamp
        results = self.yolo_model.track(
            source=frame,
            persist=True,
            tracker=str(settings.TRACKER_PATH),
            conf=self.detection_threshold,
            iou=settings.IOU,
            verbose=settings.VERBOSE,
            **self.track_options,
        )
        self.detections = results[0].boxes
        previous = {ball.id: ball for ball in self.balls if ball.id}
        self.balls.clear()
        for box in self.detections:
            confidence = float(box.conf.item())
            if confidence < self.detection_threshold:
                continue
            track_id = int(box.id.item()) if box.id is not None else 0
            xmin, ymin, xmax, ymax = box.xyxy[0].tolist()
            ball = BilliardBall(track_id, xmin, ymin, xmax, ymax, confidence)
            if elapsed > 0 and (old := previous.get(track_id)):
                ball.velocity_x = abs(ball.x - old.x) / elapsed
                ball.velocity_y = abs(ball.y - old.y) / elapsed
                ball.speed = math.hypot(ball.velocity_x, ball.velocity_y)
            self.balls.append(ball)
        counts = self.last_ball_counts
        counts.append((timestamp, len(self.balls)))
        while timestamp - counts[0][0] >= 1.25:
            counts.popleft()
        self.ball_count_average = sum(count for _, count in counts) / len(counts)

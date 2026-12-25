from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from numpy import ndarray
    from ultralytics import YOLO

from pool_coach import settings
from pool_coach.billiard.ball import BilliardBall
from pool_coach.settings import INIT_FPS
from pool_coach.utils.last_values import LastValues


class BilliardInference:
    def __init__(
        self,
        yolo_model: YOLO,
        detection_threshold: float = settings.DETECTION_THRESHOLD,
    ) -> None:
        self.yolo_model = yolo_model
        self.detections = []
        self.detection_threshold = detection_threshold
        self.last_ball_counts = LastValues(window_size=int(settings.INIT_FPS * 1.25))
        self.ball_count_average = 0.0
        self.balls: list[BilliardBall] = []

    def detect_balls_in_frame(self, frame: ndarray) -> None:
        results = self.yolo_model.track(
            source=frame,
            persist=True,
            tracker=str(settings.TRACKER_PATH),
            conf=self.detection_threshold,
            iou=settings.IOU,
            verbose=settings.VERBOSE,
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
            if old := previous.get(track_id):
                # Preserve the movement scale used by the shot threshold.
                ball.velocity_x = abs(ball.x - old.x) / INIT_FPS
                ball.velocity_y = abs(ball.y - old.y) / INIT_FPS
                ball.speed = math.hypot(ball.velocity_x, ball.velocity_y)
            self.balls.append(ball)
        self.ball_count_average = self.last_ball_counts.update(len(self.balls))

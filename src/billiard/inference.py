import math
from typing import List

from billiard.ball import BilliardBall
from conf import constants
from conf.constants import BALL_DIAMETER, INIT_FPS
from utils.last_values import LastValues


def balls_distance(ball1, ball2):
    return math.dist((ball1.x, ball1.y), (ball2.x, ball2.y))

class BilliardInference:

    def __init__(self, yolo_model, detection_threshold=constants.DETECTION_THRESHOLD,
                 min_ball_count_in_rack=constants.MIN_BALL_COUNT_IN_RACK):
        self.yolo_model = yolo_model
        self.detections = []
        self.min_ball_count_in_rack = min_ball_count_in_rack
        self.detection_threshold = detection_threshold
        self.last_ball_counts = LastValues(window_size=int(constants.INIT_FPS * 1.25))
        self.ball_count_average = 0.0
        self.balls: List[BilliardBall] = []

    def detect_balls_in_frame(self, frame):
        results = self.yolo_model.track(
            source=frame,
            persist=True,
            tracker="./bytetrack.yaml",
            conf=constants.DETECTION_THRESHOLD,
            iou=constants.IOU,
            verbose=constants.VERBOSE
        )
        self.detections = results[0].boxes
        previous_frame_balls = self.balls.copy()
        self.balls.clear()
        for i in range(len(self.detections)):
            if self.detections[i].conf >= self.detection_threshold:
                track_id = self.detections[i].id
                if track_id is not None and len(track_id) > 0:
                    track_id = int(track_id[0])
                else:
                    track_id = 0
                xyxy_tensor = self.detections[i].xyxy.cpu()  # Detections in Tensor format in CPU memory
                xyxy = xyxy_tensor.numpy().squeeze()  # Convert tensors to a Numpy array
                xmin, ymin, xmax, ymax = xyxy.astype(float)  # Extract individual coordinates and convert to int
                detection_confidence = self.detections[i].conf.item()  # Get detection confidence
                billiard_ball = BilliardBall(track_id, xmin, ymin, xmax, ymax, detection_confidence)
                for previous_frame_ball in previous_frame_balls:
                    if previous_frame_ball.id == track_id:
                        billiard_ball.velocity_x = abs(billiard_ball.x - previous_frame_ball.x) / INIT_FPS
                        billiard_ball.velocity_y = abs(billiard_ball.y - previous_frame_ball.y) / INIT_FPS
                        billiard_ball.speed = math.sqrt(billiard_ball.velocity_x**2 + billiard_ball.velocity_y**2)
                self.balls.append(billiard_ball)
        self.ball_count_average = self.last_ball_counts.update(len(self.balls))

    def get_unracked_ball_count(self):
        unracked_balls = 0
        for ball1 in self.balls:
            distant_ball_count = 0
            for ball2 in self.balls:
                distance = balls_distance(ball1, ball2)
                if distance > 7.5 * BALL_DIAMETER:
                    distant_ball_count += 1
                if distant_ball_count >= 2:
                    unracked_balls += 1
                    break
        return unracked_balls

    def is_rack_ready(self):
        unracked_ball_count = self.get_unracked_ball_count()
        return unracked_ball_count <= 1.5 and self.ball_count_average >= self.min_ball_count_in_rack

    def get_recent_ball_count_average(self):
        return self.last_ball_counts.get_average()

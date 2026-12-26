import logging
import os
import time
from collections import deque

import cv2
import numpy as np

from pool_coach.settings import (
    BALL_HIGHLIGHT_RECT_ALPHA,
    BALL_HIGHLIGHTED_COLOR,
    BALL_TAIL_BUFFER_SIZE,
    BALL_TAIL_LINE_ALPHA,
    LIGHT_BLUE_COLOR,
    SHOT_COMPLETED_BAR_ALPHA,
    SHOT_COMPLETED_BAR_HEIGHT,
    SHOT_COMPLETED_BAR_PAD_X,
    SHOT_COMPLETED_BAR_TOP,
    SHOT_COMPLETED_TEXT,
    SHOT_ENDED_FLASH_FRAMES,
    WHITE_COLOR,
)
from pool_coach.utils.last_values import LastValues
from pool_coach.vision.inference import BilliardInference

logger = logging.getLogger(__name__)


class BilliardUI:
    def __init__(
        self, vision_inference: BilliardInference, video_capture: cv2.VideoCapture
    ) -> None:
        self.vision_inference = vision_inference
        self.video_capture = video_capture
        self.fps_avg = LastValues(window_size=200)
        self.t_start = 0
        self.fps = int(
            video_capture.get(cv2.CAP_PROP_FPS) if video_capture.get(cv2.CAP_PROP_FPS) > 0 else 30
        )
        self.frame_duration = 1.0 / self.fps
        self.frame_sleep_time = 1
        self.frame = None
        self.display_size = None
        if size := os.getenv("POOL_COACH_DISPLAY_SIZE"):
            width, height = map(int, size.split("x"))
            if width <= 0 or height <= 0:
                raise ValueError("Display dimensions must be positive")
            self.display_size = (width, height)
        self.tracking_history = {}
        self.shot_completed = False
        self._turn_ended_flash = 0

    def begin_frame(self, frame: np.ndarray) -> None:
        self.frame = frame
        self.t_start = time.perf_counter()

    def render(self, game_text: str, completed: bool) -> bool:
        if completed and not self.shot_completed:
            self._turn_ended_flash = SHOT_ENDED_FLASH_FRAMES
        self.shot_completed = completed
        self.highlight_detected_balls()
        self.draw_ball_tails()
        self.draw_info_texts(game_text)
        self.draw_shot_completed()
        self._turn_ended_flash = max(0, self._turn_ended_flash - 1)
        self.show_frame()
        return self.wait_and_react_keyboard_input()

    def draw_shot_completed(self) -> None:
        if self._turn_ended_flash <= 0:
            return
        h, w = self.frame.shape[:2]
        cv2.rectangle(self.frame, (2, 2), (w - 3, h - 3), (0, 200, 255), 8)

    def show_frame(self) -> None:
        frame = cv2.resize(self.frame, self.display_size) if self.display_size else self.frame
        cv2.imshow("Billiard Coach", frame)
        # Calculate FPS for this frame and update the FPS average
        t_stop = time.perf_counter()
        frame_rate_calc = float(1 / (t_stop - self.t_start))
        self.fps_avg.update(frame_rate_calc)
        elapsed_time = time.perf_counter() - self.t_start
        self.frame_sleep_time = int(max(1.0, (self.frame_duration - elapsed_time) * 1000.0))

    def wait_and_react_keyboard_input(self) -> bool:
        key = cv2.waitKey(self.frame_sleep_time)

        if key == ord("q") or key == ord("Q"):
            return False

        if key == ord("+"):
            self.fps += 1
            self.frame_duration = 1.0 / self.fps
            logger.info("FPS increased to %d", self.fps)

        if key == ord("-"):
            self.fps = max(self.fps - 1, 1)
            self.frame_duration = 1.0 / self.fps
            logger.info("FPS decreased to %d", self.fps)

        return True

    def highlight_detected_balls(self) -> None:

        if self.vision_inference.balls:
            overlay = self.frame.copy()
            for ball in self.vision_inference.balls:
                cv2.rectangle(
                    overlay,
                    (int(ball.xmin - 2), int(ball.ymin - 2)),
                    (int(ball.xmax + 2), int(ball.ymax + 2)),
                    BALL_HIGHLIGHTED_COLOR,
                    7,
                )
            self.frame[:] = cv2.addWeighted(
                overlay,
                BALL_HIGHLIGHT_RECT_ALPHA,
                self.frame,
                1.0 - BALL_HIGHLIGHT_RECT_ALPHA,
                0,
            )

    def draw_ball_tails(self) -> None:
        overlay = self.frame.copy()
        for ball in self.vision_inference.balls:
            track_id = ball.id
            if track_id not in self.tracking_history:
                self.tracking_history[track_id] = deque(maxlen=BALL_TAIL_BUFFER_SIZE)
            self.tracking_history[track_id].append((ball.x, ball.y))
            hist = self.tracking_history[track_id]
            if len(hist) > 1:
                cv2.polylines(
                    overlay,
                    [np.array(hist, dtype=np.int32)],
                    isClosed=False,
                    color=(15, 15, 15),
                    thickness=2,
                )
        self.frame[:] = cv2.addWeighted(
            overlay, BALL_TAIL_LINE_ALPHA, self.frame, 1.0 - BALL_TAIL_LINE_ALPHA, 0
        )

    def draw_info_texts(self, game_text: str) -> None:
        avg_ball_count = self.vision_inference.last_ball_counts.get_average()
        general_info_text = f"Balls detected={avg_ball_count:0.1f}, FPS={self.fps} (MAX FPS {int(self.fps_avg.get_average())})"
        cv2.putText(
            self.frame,
            general_info_text,
            (40, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            LIGHT_BLUE_COLOR,
            2,
        )
        cv2.putText(self.frame, game_text, (40, 75), cv2.FONT_HERSHEY_SIMPLEX, 1.25, WHITE_COLOR, 4)
        if self.shot_completed:
            h, w = self.frame.shape[:2]
            bh = SHOT_COMPLETED_BAR_HEIGHT
            y0 = min(SHOT_COMPLETED_BAR_TOP, max(0, h - bh))
            y1 = min(h, y0 + bh)
            px = SHOT_COMPLETED_BAR_PAD_X
            roi = self.frame[y0:y1, px : w - px]
            tint = np.full_like(roi, (0, 140, 0))
            self.frame[y0:y1, px : w - px] = cv2.addWeighted(
                tint, SHOT_COMPLETED_BAR_ALPHA, roi, 1.0 - SHOT_COMPLETED_BAR_ALPHA, 0
            )
            font, scale, thick = cv2.FONT_HERSHEY_SIMPLEX, 0.95, 2
            (tw, th), bl = cv2.getTextSize(SHOT_COMPLETED_TEXT, font, scale, thick)
            tx = (w - tw) // 2
            ty = (y0 + y1 + th - bl) // 2
            cv2.putText(
                self.frame,
                SHOT_COMPLETED_TEXT,
                (tx, ty),
                font,
                scale,
                (255, 255, 255),
                thick,
                cv2.LINE_AA,
            )

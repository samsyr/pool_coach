import logging
import os
import time
from collections import deque

import cv2
import numpy as np

from pool_coach.billiard.ball import BilliardBall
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

logger = logging.getLogger(__name__)


class BilliardUI:
    def __init__(self, video_capture: cv2.VideoCapture) -> None:
        self.balls = ()
        self.video_capture = video_capture
        self.starts = deque(maxlen=201)
        self.fps = video_capture.get(cv2.CAP_PROP_FPS)
        if not self.fps > 0:
            self.fps = 30.0
        self.paced = os.getenv("POOL_COACH_UNPACED") != "1"
        self.key_method = os.getenv("POOL_COACH_KEY_METHOD", "waitKey")
        if self.key_method not in ("waitKey", "pollKey"):
            raise ValueError("Expected waitKey or pollKey")
        self.frame_sleep_time = 1 if self.key_method == "waitKey" else 0
        self.deadline = None
        self.timings = dict.fromkeys(
            ("highlight", "tails", "resize", "imshow", self.key_method, "sleep"), 0.0
        )
        self.frame = None
        self.display_size = None
        if size := os.getenv("POOL_COACH_DISPLAY_SIZE", "960x540"):
            width, height = map(int, size.split("x"))
            if width <= 0 or height <= 0:
                raise ValueError("Display dimensions must be positive")
            self.display_size = (width, height)
        self.tracking_history = {}
        self.last_seen = {}
        self.frame_number = 0
        self.display_buffer = None
        self.mask = None
        self.sx = self.sy = 1.0
        self.shot_completed = False
        self._turn_ended_flash = 0

    def begin_frame(
        self, frame: np.ndarray, read_start: float, *, pace_display: bool = True
    ) -> None:
        self.frame = frame
        self.starts.append(read_start)
        if self.paced and pace_display:
            if self.deadline is None:
                self.deadline = read_start
            self.deadline += 1 / self.fps

    @property
    def actual_fps(self) -> float:
        elapsed = self.starts[-1] - self.starts[0] if self.starts else 0
        return (len(self.starts) - 1) / elapsed if elapsed else 0.0

    def log_timings(self, count: int) -> None:
        logger.info(
            "Requested frame_sleep_time=%d ms, mean ms/frame %s",
            self.frame_sleep_time,
            {k: round(v * 1000 / count, 3) for k, v in self.timings.items()},
        )

    def render(
        self, game_text: str, completed: bool, balls: tuple[BilliardBall, ...], average: float
    ) -> bool:
        self.balls = balls
        if completed and not self.shot_completed:
            self._turn_ended_flash = SHOT_ENDED_FLASH_FRAMES
        self.shot_completed = completed
        start = time.perf_counter()
        h, w = self.frame.shape[:2]
        if self.display_size and self.display_size != (w, h):
            self.display_buffer = cv2.resize(self.frame, self.display_size, dst=self.display_buffer)
            self.frame = self.display_buffer
        height, width = self.frame.shape[:2]
        self.sx, self.sy = width / w, height / h
        if self.mask is None or self.mask.shape != (height, width):
            self.mask = np.zeros((height, width), dtype=np.uint8)
            self.tracking_history.clear()
            self.last_seen.clear()
        resized = time.perf_counter()
        self.timings["resize"] += resized - start
        self.highlight_detected_balls()
        highlighted = time.perf_counter()
        self.timings["highlight"] += highlighted - resized
        self.draw_ball_tails()
        self.timings["tails"] += time.perf_counter() - highlighted
        self.draw_info_texts(game_text, average)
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
        shown = time.perf_counter()
        cv2.imshow("Billiard Coach", self.frame)
        self.timings["imshow"] += time.perf_counter() - shown

    def wait_and_react_keyboard_input(self) -> bool:
        start = time.perf_counter()
        key = cv2.waitKey(self.frame_sleep_time) if self.frame_sleep_time else cv2.pollKey()
        now = time.perf_counter()
        self.timings[self.key_method] += now - start
        if key in (ord("q"), ord("Q")):
            return False
        if key in (ord("+"), ord("-")):
            self.fps = max(1, self.fps + (1 if key == ord("+") else -1))
            logger.info("Target FPS %.2f", self.fps)
        if self.deadline is not None:
            remaining = self.deadline - now
            if remaining > 0:
                time.sleep(remaining)
                self.timings["sleep"] += time.perf_counter() - now
            elif remaining < -1 / self.fps:
                # Avoid catch-up bursts after model startup or a long stall.
                self.deadline = now
        return True

    def _blend(self, regions, color, alpha):
        # Clear each processed mask region so overlaps get tinted only once.
        h, w = self.mask.shape
        for x, y, width, height in regions:
            x0, y0 = max(0, x), max(0, y)
            x1, y1 = min(w, x + width), min(h, y + height)
            if x0 >= x1 or y0 >= y1:
                continue
            roi = self.frame[y0:y1, x0:x1]
            mask = self.mask[y0:y1, x0:x1]
            tint = np.full_like(roi, color)
            cv2.addWeighted(tint, alpha, roi, 1 - alpha, 0, dst=tint)
            cv2.copyTo(tint, mask, roi)
            mask.fill(0)

    def highlight_detected_balls(self) -> None:
        regions = []
        thickness = max(1, round(7 * self.sy))
        for ball in self.balls:
            x = round((ball.xmin - 2) * self.sx)
            y = round((ball.ymin - 2) * self.sy)
            right = round((ball.xmax + 2) * self.sx)
            bottom = round((ball.ymax + 2) * self.sy)
            cv2.rectangle(self.mask, (x, y), (right, bottom), 255, thickness)
            pad = thickness + 1
            regions.append((x - pad, y - pad, right - x + 2 * pad, bottom - y + 2 * pad))
        self._blend(regions, BALL_HIGHLIGHTED_COLOR, BALL_HIGHLIGHT_RECT_ALPHA)

    def draw_ball_tails(self) -> None:
        self.frame_number += 1
        regions = []
        thickness = max(1, round(2 * self.sy))
        for ball in self.balls:
            if not ball.id:
                continue
            self.last_seen[ball.id] = self.frame_number
            hist = self.tracking_history.setdefault(ball.id, deque(maxlen=BALL_TAIL_BUFFER_SIZE))
            hist.append((round(ball.x * self.sx), round(ball.y * self.sy)))
            if len(hist) > 1:
                points = np.asarray(hist, dtype=np.int32)
                cv2.polylines(self.mask, [points], False, 255, thickness)
                x, y, w, h = cv2.boundingRect(points)
                regions.append((x - thickness, y - thickness, w + 2 * thickness, h + 2 * thickness))
        self._blend(regions, (15, 15, 15), BALL_TAIL_LINE_ALPHA)
        for track_id, seen in list(self.last_seen.items()):
            if self.frame_number - seen >= BALL_TAIL_BUFFER_SIZE:
                del self.tracking_history[track_id], self.last_seen[track_id]

    def draw_info_texts(self, game_text: str, avg_ball_count: float) -> None:
        general_info_text = f"Balls detected={avg_ball_count:0.1f}, FPS={self.actual_fps:.1f}"
        if self.paced:
            general_info_text += f" (target {self.fps:.1f})"
        font = cv2.FONT_HERSHEY_SIMPLEX
        for text, pos, scale, color, thickness in (
            (general_info_text, (40, 30), 0.9, LIGHT_BLUE_COLOR, 2),
            (game_text, (40, 75), 1.25, WHITE_COLOR, 4),
        ):
            cv2.putText(self.frame, text, pos, font, scale, (0, 0, 0), thickness + 3)
            cv2.putText(self.frame, text, pos, font, scale, color, thickness)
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

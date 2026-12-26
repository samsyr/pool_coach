import logging
import os
import time
from collections import deque

import cv2
import numpy as np

from pool_coach.billiard.ball import BilliardBall
from pool_coach.settings import (
    LIGHT_BLUE_COLOR,
    SHOT_COMPLETED_BAR_ALPHA,
    SHOT_COMPLETED_BAR_HEIGHT,
    SHOT_COMPLETED_BAR_PAD_X,
    SHOT_COMPLETED_BAR_TOP,
    SHOT_COMPLETED_TEXT,
    SHOT_ENDED_FLASH_SECONDS,
    WHITE_COLOR,
)
from pool_coach.timing import PlaybackClock
from pool_coach.ui.demo import suppress_green_paths
from pool_coach.ui.trails import BallTrails

logger = logging.getLogger(__name__)

WINDOW = "Billiard Coach"
# Render at window size up to this limit. Qt scales larger windows.
MAX_RENDER_SIZE = (1280, 720)


class BilliardUI:
    def __init__(self, video_capture: cv2.VideoCapture) -> None:
        self.balls = ()
        self.video_capture = video_capture
        self.starts = deque(maxlen=201)
        self.playback = PlaybackClock(video_capture.get(cv2.CAP_PROP_FPS))
        self.fps = self.playback.source_fps
        self.paced = os.getenv("POOL_COACH_UNPACED") != "1"
        self.key_method = os.getenv("POOL_COACH_KEY_METHOD", "waitKey")
        if self.key_method not in ("waitKey", "pollKey"):
            raise ValueError("Expected waitKey or pollKey")
        self.frame_sleep_time = 1 if self.key_method == "waitKey" else 0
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
        self.window_open = False
        self.max_render_size = tuple(map(max, self.display_size or (0, 0), MAX_RENDER_SIZE))
        self.clean_demo = False
        self.show_details = True
        self.trails = BallTrails()
        self.frame_time = 0.0
        self.display_buffer = None
        self.geometry = None
        self.sx = self.sy = 1.0
        self.shot_completed = False
        self._turn_ended_flash = 0

    def begin_frame(
        self, frame: np.ndarray, read_start: float, timestamp: float | None = None
    ) -> None:
        self.frame_time = read_start if timestamp is None else timestamp
        self.frame = frame
        self.starts.append(read_start)

    def wait_for_frame(self, timestamp: float, stop=None) -> bool:
        """Wait for presentation time. Return True if playback was cancelled."""
        if not self.paced:
            return False
        now = time.perf_counter()
        delay = self.playback.delay(timestamp, now, self.fps)
        if delay > 0:
            if stop is not None:
                return stop.wait(delay)
            time.sleep(delay)
            self.timings["sleep"] += time.perf_counter() - now
        return False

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
            self._turn_ended_flash = time.perf_counter() + SHOT_ENDED_FLASH_SECONDS
        self.shot_completed = completed
        start = time.perf_counter()
        h, w = self.frame.shape[:2]
        if self.display_size and self.display_size != (w, h):
            self.display_buffer = cv2.resize(self.frame, self.display_size, dst=self.display_buffer)
            self.frame = self.display_buffer
        elif self.clean_demo:
            self.frame = self.frame.copy()
        height, width = self.frame.shape[:2]
        self.sx, self.sy = width / w, height / h
        if self.geometry != (w, h, width, height):
            if self.geometry and self.geometry[:2] == (w, h):
                self.trails.rescale(width / self.geometry[2], height / self.geometry[3])
            else:
                self.trails.clear()
            self.geometry = (w, h, width, height)
        resized = time.perf_counter()
        self.timings["resize"] += resized - start
        if self.clean_demo:
            suppress_green_paths(self.frame)
        self.draw_ball_tails()
        trailed = time.perf_counter()
        self.timings["tails"] += trailed - resized
        if self.show_details:
            self.highlight_detected_balls()
            self.timings["highlight"] += time.perf_counter() - trailed
            self.draw_info_texts(game_text, average)
            self.draw_shot_completed()
        self.show_frame()
        return self.wait_and_react_keyboard_input() and self.follow_window_size(w, h)

    def draw_shot_completed(self) -> None:
        if self._turn_ended_flash <= time.perf_counter():
            return
        h, w = self.frame.shape[:2]
        cv2.rectangle(self.frame, (2, 2), (w - 3, h - 3), (0, 200, 255), 8)

    def show_frame(self) -> None:
        shown = time.perf_counter()
        if not self.window_open:
            cv2.namedWindow(
                WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO | cv2.WINDOW_GUI_NORMAL
            )
            cv2.resizeWindow(WINDOW, self.frame.shape[1], self.frame.shape[0])
            self.window_open = True
        cv2.imshow(WINDOW, self.frame)
        self.timings["imshow"] += time.perf_counter() - shown

    def follow_window_size(self, source_width: int, source_height: int) -> bool:
        """Match rendering to the window. Return False if the window was closed."""
        if not self.window_open:
            return True
        try:
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                return False
            _, _, width, height = cv2.getWindowImageRect(WINDOW)
        except cv2.error:  # Qt raises once its last window is gone.
            return False
        if self.display_size and width > 0 and height > 0:
            width = min(width, self.max_render_size[0])
            height = min(height, self.max_render_size[1])
            scale = min(width / source_width, height / source_height)
            self.display_size = (
                max(160, round(source_width * scale)),
                max(90, round(source_height * scale)),
            )
        return True

    def wait_and_react_keyboard_input(self) -> bool:
        start = time.perf_counter()
        key = cv2.waitKey(self.frame_sleep_time) if self.frame_sleep_time else cv2.pollKey()
        now = time.perf_counter()
        self.timings[self.key_method] += now - start
        if key in (ord("q"), ord("Q")):
            return False
        if key in (ord("h"), ord("H")):
            self.show_details = not self.show_details
        if key in (ord("+"), ord("-")):
            self.fps = max(1, self.fps + (1 if key == ord("+") else -1))
            logger.info("Target FPS %.2f", self.fps)
        return True

    def highlight_detected_balls(self) -> None:
        for ball in self.balls:
            x, y = round(ball.x * self.sx), round(ball.y * self.sy)
            radius = (
                round(max((ball.xmax - ball.xmin) * self.sx, (ball.ymax - ball.ymin) * self.sy) / 2)
                + 3
            )
            x0, y0 = max(0, x - radius - 3), max(0, y - radius - 3)
            roi = self.frame[y0 : y + radius + 4, x0 : x + radius + 4]
            if not roi.size:
                continue
            center = (x - x0, y - y0)
            overlay = roi.copy()
            for angle in (24, 204):
                for color, thickness in (((66, 46, 22), 2), ((255, 250, 205), 1)):
                    cv2.ellipse(
                        overlay,
                        center,
                        (radius, radius),
                        0,
                        angle,
                        angle + 132,
                        color,
                        thickness,
                        cv2.LINE_AA,
                    )
            opacity = 0.48 if ball.id in self.trails.moving else 0.16
            cv2.addWeighted(overlay, opacity, roi, 1 - opacity, 0, dst=roi)

    def draw_ball_tails(self) -> None:
        self.trails.draw(self.frame, self.balls, self.sx, self.sy, self.frame_time)

    def draw_info_texts(self, game_text: str, avg_ball_count: float) -> None:
        general_info_text = f"Balls detected={avg_ball_count:0.1f}, FPS={self.actual_fps:.1f}"
        if self.paced:
            general_info_text += f" (target {self.fps:.1f})"
        font = cv2.FONT_HERSHEY_SIMPLEX
        ui_scale = self.frame.shape[1] / 960
        for text, pos, scale, color, thickness in (
            (general_info_text, (40, 30), 0.9, LIGHT_BLUE_COLOR, 2),
            (game_text, (40, 75), 1.25, WHITE_COLOR, 4),
        ):
            pos = (round(pos[0] * ui_scale), round(pos[1] * ui_scale))
            scale *= ui_scale
            thickness = max(1, round(thickness * ui_scale))
            outline = thickness + max(2, round(3 * ui_scale))
            cv2.putText(self.frame, text, pos, font, scale, (0, 0, 0), outline, cv2.LINE_AA)
            cv2.putText(self.frame, text, pos, font, scale, color, thickness, cv2.LINE_AA)
        if self.shot_completed:
            h, w = self.frame.shape[:2]
            bh = max(1, round(SHOT_COMPLETED_BAR_HEIGHT * ui_scale))
            y0 = min(round(SHOT_COMPLETED_BAR_TOP * ui_scale), max(0, h - bh))
            y1 = min(h, y0 + bh)
            px = SHOT_COMPLETED_BAR_PAD_X
            roi = self.frame[y0:y1, px : w - px]
            tint = np.full_like(roi, (0, 140, 0))
            self.frame[y0:y1, px : w - px] = cv2.addWeighted(
                tint, SHOT_COMPLETED_BAR_ALPHA, roi, 1.0 - SHOT_COMPLETED_BAR_ALPHA, 0
            )
            scale, thick = 0.95 * ui_scale, max(1, round(2 * ui_scale))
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

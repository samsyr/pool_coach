"""Draw the observed area in camera coordinates, without assuming cushion locations."""

import colorsys
import math
from bisect import bisect_right
from functools import lru_cache

import cv2
import numpy as np

from pool_coach.recording.shot_reader import ShotFrame
from pool_coach.settings import BALL_TAIL_SECONDS
from pool_coach.ui.trails import BallTrails
from pool_coach.visualization.shot_analysis import ShotAnalysis

WIDTH, HEIGHT = 1080, 660
MARGIN = 32


def _color(track_id: int):
    hue = track_id * 0.618034 % 1
    return np.array(colorsys.hsv_to_rgb(hue, 0.82, 1)[::-1]) * 255


@lru_cache(maxsize=256)
def _sprite(track_id: int, radius: int):
    """Shaded ball and contact shadow with a transparent edge, in BGR order."""
    color = _color(track_id)
    size = radius + radius // 2 + 2
    y, x = np.mgrid[-size : size + 1, -size : size + 1] / radius
    distance = np.hypot(x, y)
    z = np.sqrt(np.maximum(0, 1 - distance**2))
    light = np.clip(0.47 + 0.58 * z - 0.23 * x - 0.32 * y, 0.25, 1)
    shine = np.exp(-((x + 0.32) ** 2 + (y + 0.42) ** 2) * 38)
    surface = color * light[..., None] + (210 * shine[..., None])
    opacity = np.clip((1 - distance) * radius + 0.5, 0, 1)
    shadow = np.clip(1.48 - np.hypot(x - 0.09, y - 0.16), 0, 1)
    background = (1 - opacity) * (1 - shadow)
    foreground = surface.clip(0, 255) * opacity[..., None]
    return foreground.astype(np.float32), background[..., None].astype(np.float32)


class TableRenderer:
    def __init__(self, frames: list[ShotFrame]):
        self.frames = frames
        self.analysis = ShotAnalysis(frames)
        self.times = [frame.seconds for frame in frames]
        self.trails = BallTrails()
        self.index = -1
        # Fit once for the whole replay, including the radius of clipped detections.
        balls = [ball for frame in frames for ball in frame.balls]
        left = min(b.x - b.get_radius() for b in balls)
        right = max(b.x + b.get_radius() for b in balls)
        top = min(b.y - b.get_radius() for b in balls)
        bottom = max(b.y + b.get_radius() for b in balls)
        self.scale = min(
            (WIDTH - 2 * MARGIN) / (right - left),
            (HEIGHT - 2 * MARGIN) / (bottom - top),
            48 / max(b.get_radius() for b in balls),
        )
        self.offset = (
            (WIDTH - self.scale * (right + left)) / 2,
            (HEIGHT - self.scale * (bottom + top)) / 2,
        )
        y, x = np.ogrid[-1 : 1 : HEIGHT * 1j, -1 : 1 : WIDTH * 1j]
        self.cloth = ((1 - 0.13 * (x * x + y * y))[..., None] * [90, 119, 18]).astype(np.uint8)
        self.paths_image = None

    def circle(self, ball):
        x = round(ball.x * self.scale + self.offset[0])
        y = round(ball.y * self.scale + self.offset[1])
        return x, y, max(3, round(ball.get_radius() * self.scale))

    def ball_at(self, index: int, x: int, y: int) -> int | None:
        for ball in reversed(self.frames[index].balls):
            cx, cy, radius = self.circle(ball)
            if ball.id and math.hypot(x - cx, y - cy) <= radius + 3:
                return ball.id
        return None

    def _draw_track(self, image, track, color, thickness):
        for path in self.analysis.paths[track]:
            if len(path) < 2:
                continue
            points = np.rint(np.asarray(path) * self.scale + self.offset).astype(np.int32)
            cv2.polylines(image, [points], False, color, thickness, cv2.LINE_AA)

    def _all_paths(self, selected):
        if self.paths_image is None:
            self.paths_image = self.cloth.copy()
            for track in self.analysis.paths:
                color = tuple(_color(track) * 0.7 + 74)
                self._draw_track(self.paths_image, track, color, 2)
        image = self.paths_image.copy()
        if selected is not None:
            self._draw_track(image, selected, (255, 255, 255), 3)
        return image

    def render(self, index: int, *, selected=None, all_paths=False, trails=True) -> np.ndarray:
        frame = self.frames[index]
        # A long seek only needs the visible trail history.
        start = bisect_right(self.times, frame.seconds - BALL_TAIL_SECONDS)
        if index < self.index or self.index < start - 1:
            self.trails.clear()
            self.index = start - 1
        # Feed every sample to the trails at its original time, even at 4x.
        while self.index < index:
            self.index += 1
            sample = self.frames[self.index]
            self.trails.update(sample.balls, self.scale, self.scale, sample.seconds, self.offset)

        image = self._all_paths(selected) if all_paths else self.cloth.copy()
        if trails and not all_paths:
            self.trails.paint(image, frame.seconds)
        for ball in frame.balls:
            x, y, radius = self.circle(ball)
            sprite, background = _sprite(ball.id, radius)
            half = len(sprite) // 2
            roi = image[y - half : y + half + 1, x - half : x + half + 1]
            roi[:] = sprite + roi * background
            if ball.id == selected:
                cv2.circle(image, (x, y), radius + 5, (255, 255, 255), 2, cv2.LINE_AA)
        return image

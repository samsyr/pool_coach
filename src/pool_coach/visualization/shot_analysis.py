"""Measured motion in source pixels, independent of display scale and playback rate."""

import math
from collections import defaultdict
from dataclasses import dataclass

from pool_coach.recording.shot_reader import ShotFrame
from pool_coach.ui.trails import MAX_GAP


@dataclass(frozen=True)
class Motion:
    speed: float | None
    distance: float


class ShotAnalysis:
    def __init__(self, frames: list[ShotFrame]):
        self.samples: list[dict[int, Motion]] = []
        self.paths: dict[int, list[list[tuple[float, float]]]] = defaultdict(list)
        self.totals: dict[int, float] = defaultdict(float)
        previous = {}
        for index, frame in enumerate(frames):
            dt = frame.seconds - frames[index - 1].seconds if index else 0
            samples = {}
            for ball in frame.balls:
                track = ball.id
                if not track:
                    continue
                point = (ball.x, ball.y)
                speed = None
                # Older recordings store a motion score instead of px/s. Derive
                # both metrics from consecutive detections on the same clock.
                if track in previous and 0 < dt <= MAX_GAP:
                    step = math.dist(previous[track], point)
                    if step <= 10 * ball.get_radius():
                        speed = step / dt
                        self.totals[track] += step
                if speed is None:
                    self.paths[track].append([])
                self.paths[track][-1].append(point)
                samples[track] = Motion(speed, self.totals[track])
            self.samples.append(samples)
            previous = {b.id: (b.x, b.y) for b in frame.balls if b.id}

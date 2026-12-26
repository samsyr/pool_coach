"""Source time for analysis and wall-clock deadlines for video presentation."""

import math


def source_fps(value: float) -> float:
    return value if math.isfinite(value) and value > 0 else 30.0


class VideoClock:
    """Use decoder timestamps in seconds, advancing by one nominal frame if missing."""

    def __init__(self, fps: float):
        self.period = 1 / source_fps(fps)
        self.position = None

    def advance(self, milliseconds: float) -> float:
        seconds = milliseconds / 1000
        if (
            not math.isfinite(seconds)
            or seconds < 0
            or (self.position is not None and seconds <= self.position)
        ):
            seconds = 0.0 if self.position is None else self.position + self.period
        self.position = seconds
        return seconds


class PlaybackClock:
    def __init__(self, fps: float):
        self.source_fps = source_fps(fps)
        self.previous = None
        self.deadline = 0.0

    def is_due(self, position: float, now: float, target_fps: float) -> bool:
        """Check a candidate frame without advancing the playback clock."""
        return self.previous is not None and (
            self.deadline + (position - self.previous) * self.source_fps / target_fps <= now
        )

    def delay(self, position: float, now: float, target_fps: float) -> float:
        # Anchor after the first inference so model startup creates no backlog.
        if self.previous is None:
            self.deadline = now
        else:
            self.deadline += (position - self.previous) * self.source_fps / target_fps
        self.previous = position
        return max(0.0, self.deadline - now)

"""Playback state independent of the window and wall clock."""

from bisect import bisect_right

from pool_coach.recording.shot_reader import ShotFrame

SPEEDS = (0.1, 0.25, 0.5, 1, 2, 4)


class ShotPlayer:
    def __init__(self, frames: list[ShotFrame]):
        self.frames = frames
        self.times = [frame.seconds for frame in frames]
        self.duration = frames[-1].seconds
        self.speed = 1
        self.restart()

    def restart(self):
        self.index = 0
        self.position = 0.0
        self.playing = True

    def advance(self, elapsed: float):
        if not self.playing:
            return
        self.position = min(self.duration, self.position + elapsed * self.speed)
        self.index = bisect_right(self.times, self.position) - 1
        if self.position >= self.duration:
            self.playing = False

    def seek(self, seconds: float):
        self.playing = False
        self.position = max(0, min(seconds, self.duration))
        self.index = bisect_right(self.times, self.position) - 1

    def step(self, direction: int):
        # Step by index so even frames with identical timestamps are reachable.
        self.playing = False
        self.index = min(len(self.frames) - 1, max(0, self.index + direction))
        self.position = self.times[self.index]

    def handle_key(self, key: str):
        if key in ("left", ","):
            self.step(-1)
        elif key in ("right", "."):
            self.step(1)
        elif key == "r" or (key == " " and self.position >= self.duration):
            self.restart()
        elif key == " ":
            self.playing = not self.playing
        elif key in ("+", "=", "-"):
            change = -1 if key == "-" else 1
            index = max(0, min(len(SPEEDS) - 1, SPEEDS.index(self.speed) + change))
            self.speed = SPEEDS[index]

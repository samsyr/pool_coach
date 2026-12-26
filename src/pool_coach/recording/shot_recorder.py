import json
import logging
import time
from collections.abc import Sequence
from pathlib import Path

from pool_coach.billiard.ball import BilliardBall

logger = logging.getLogger(__name__)


class ShotRecorder:
    """Save one JSON file per transition to a settled table during a game."""

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self._game: Path | None = None
        self._frames: list[dict] = []
        self._completed = False
        self._last_end: float | None = None
        self._index = 0

    def _start_game(self) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        number = 1
        while True:
            path = self.output_dir / f"game_{number:04d}"
            try:
                path.mkdir()
                return path
            except FileExistsError:
                number += 1

    def on_frame(
        self,
        balls: Sequence[BilliardBall],
        active: bool,
        completed: bool,
        *,
        source_ms: float | None = None,
    ) -> None:
        if not active:
            self._game = None
            self._frames.clear()
            return
        if self._game is None:
            self._game = self._start_game()
            self._last_end = None
            self._index = 0
            self._completed = completed

        now = time.perf_counter()
        self._frames.append({"t_perf": now, "balls": [ball.to_record() for ball in balls]})
        if source_ms is not None:
            self._frames[-1]["source_ms"] = source_ms
        if completed and not self._completed:
            end = now if source_ms is None else source_ms / 1000
            self._index += 1
            wall = time.time()
            path = self._game / f"shot_{self._index:04d}_{int(wall)}.json"
            payload = {
                "shot_index": self._index,
                "speed_unit": "px/s",
                "interval_since_previous_shot_completed_sec": None
                if self._last_end is None
                else end - self._last_end,
                "wall_time_unix": wall,
                "frame_count": len(self._frames),
                "frames": self._frames,
            }
            with path.open("x", encoding="utf-8") as file:
                json.dump(payload, file, separators=(",", ":"))
            logger.info("Saved %s", path)
            self._last_end = end
            self._frames.clear()
        self._completed = completed

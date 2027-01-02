"""Load a single ShotRecorder file, including recordings predating source_ms."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

from pool_coach.billiard.ball import BilliardBall


@dataclass(frozen=True)
class ShotFrame:
    seconds: float
    balls: tuple[BilliardBall, ...]


def _number(value) -> float:
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Expected a finite number, got {value!r}")
    return float(value)


def _ball(record: dict) -> BilliardBall:
    ball = BilliardBall(
        int(record["id"]),
        *(_number(record[k]) for k in ("xmin", "ymin", "xmax", "ymax")),
        _number(record.get("detection_confidence", 1)),
    )
    if ball.xmax <= ball.xmin or ball.ymax <= ball.ymin:
        raise ValueError("Invalid ball bounds")
    ball.x = _number(record.get("x", ball.x))
    ball.y = _number(record.get("y", ball.y))
    ball.speed = _number(record.get("speed", 0))
    return ball


def read_shot(path: Path) -> list[ShotFrame]:
    frames = json.loads(path.read_text(encoding="utf-8"))["frames"]
    if not isinstance(frames, list) or not frames:
        raise ValueError("Expected a non-empty list of frames")
    # Keep one clock for the entire shot. Performance time and video time
    # have different origins and may run at different rates.
    video = all("source_ms" in f and f["source_ms"] is not None for f in frames)
    key, divisor = ("source_ms", 1000) if video else ("t_perf", 1)
    start = _number(frames[0][key])
    result = []
    for frame in frames:
        seconds = (_number(frame[key]) - start) / divisor
        if result and seconds < result[-1].seconds:
            raise ValueError(f"Non-monotonic {key} at frame {len(result) + 1}")
        result.append(ShotFrame(seconds, tuple(_ball(b) for b in frame["balls"])))
    if not any(frame.balls for frame in result):
        raise ValueError("No balls in this recording")
    return result


def shot_files(path: Path) -> tuple[list[Path], int]:
    """Open a game from its first recording or from a specific shot in that game."""
    directory = path.is_dir()
    if not directory and not path.match("shot_*.json"):
        return [path], 0
    folder = path if directory else path.parent
    files = sorted(folder.glob("shot_*.json"))
    if not files:
        raise ValueError(f"No shot_*.json recordings in {folder}")
    return files, 0 if directory else files.index(path)

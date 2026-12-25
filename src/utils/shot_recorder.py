import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import os


def _ball_dict(ball) -> Dict[str, Any]:
    return {
        "id": int(ball.id),
        "x": float(ball.x),
        "y": float(ball.y),
        "xmin": float(ball.xmin),
        "ymin": float(ball.ymin),
        "xmax": float(ball.xmax),
        "ymax": float(ball.ymax),
        "detection_confidence": float(ball.detection_confidence),
        "speed": float(ball.speed),
    }


class ShotRecorder:
    """
    While speed_pool.is_game_on, buffers every frame's ball detections.
    On the first frame where shot_completed becomes True (balls settled), writes
    one JSON file for the preceding interval and records interval_since_previous_shot_sec.
    """

    def __init__(self, output_dir: str, speed_pool) -> None:
        self._game_number:int = 1
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._speed_pool = speed_pool
        self._shot_index = 0
        self._frames: List[Dict[str, Any]] = []
        self._prev_shot_completed = False
        self._last_shot_completed_perf: Optional[float] = None
        self._is_game_on = False


    def on_frame(self, vision_inference, shot_completed: bool) -> None:
        if self._speed_pool.is_game_on and not self._is_game_on:
            self._is_game_on = True
            self._frames.clear()
            self._prev_shot_completed = False
        self._frames.append(
            {
                "t_perf": time.perf_counter(),
                "balls": [_ball_dict(b) for b in vision_inference.balls],
            }
        )
        if shot_completed and not self._prev_shot_completed:
            self._finalize_shot()
            self._game_number += 1

        self._prev_shot_completed = shot_completed
        if not self._speed_pool.is_game_on:
            self._is_game_on = False


    def _finalize_shot(self) -> None:
        if self._frames:
            now = time.perf_counter()
            interval: Optional[float] = None
            if self._last_shot_completed_perf is not None:
                interval = now - self._last_shot_completed_perf

            self._shot_index += 1
            self._last_shot_completed_perf = now

            wall = time.time()
            game_path = f"{self.output_dir}/game_{self._game_number:04d}"
            
            try:
                os.mkdir(game_path)
            except:
                print(f"Directory '{game_path}' created successfully.")
            shot_file_path = f"{game_path}/shot_{self._shot_index:04d}_{int(wall)}.json"
            payload = {
                "shot_index": self._shot_index,
                "interval_since_previous_shot_completed_sec": interval,
                "wall_time_unix": wall,
                "frame_count": len(self._frames),
                "frames": self._frames,
            }
            with open(shot_file_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, separators=(",", ":"))

            self._frames.clear()

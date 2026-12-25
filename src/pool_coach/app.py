import argparse
import logging
import os

from pool_coach import settings
from pool_coach.billiard.shot_detector import ShotDetector
from pool_coach.games.speed_pool import SpeedPool
from pool_coach.recording.shot_recorder import ShotRecorder
from pool_coach.vision.inference import BilliardInference

logger = logging.getLogger(__name__)


def run(source: str | int, headless: bool = False, max_frames: int | None = None) -> None:
    os.environ.setdefault("OPENCV_FFMPEG_READ_ATTEMPTS", "100000")
    import cv2
    from ultralytics import YOLO

    from pool_coach.ui.billiard_ui import BilliardUI

    for path in (settings.MODEL_PATH, settings.TRACKER_PATH):
        if not path.is_file():
            raise FileNotFoundError(f"Missing application file: {path}")

    capture = cv2.VideoCapture(source)
    count = 0
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Cannot open video source: {source}")
        vision = BilliardInference(YOLO(str(settings.MODEL_PATH), task="detect"))
        ui = None if headless else BilliardUI(vision, capture)
        game = SpeedPool()
        detector = ShotDetector()
        recorder = ShotRecorder(settings.SHOT_RECORDINGS_DIR)
        logger.info("Reading %s", source)
        while max_frames is None or count < max_frames:
            ok, frame = capture.read()
            if not ok:
                if not count or isinstance(source, int):
                    raise RuntimeError(f"Cannot read frame from {source}")
                break
            if ui:
                ui.begin_frame(frame)
            vision.detect_balls_in_frame(frame)
            count += 1
            text = game.run_frame(vision.balls, vision.ball_count_average)
            completed = detector.update(vision.balls)
            recorder.on_frame(vision.balls, game.is_game_on, completed)
            if ui and not ui.render(text, completed):
                break
        logger.info("Processed %d frames", count)
    finally:
        capture.release()
        if not headless:
            cv2.destroyAllWindows()


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pool-coach", description="Track billiard balls and record Speed Pool shots."
    )
    parser.add_argument(
        "--source", default=settings.VIDEO_SOURCE, help="Video path or camera index"
    )
    parser.add_argument("--headless", action="store_true", help="Run without an OpenCV window")
    parser.add_argument("--max-frames", type=int, help="Stop after this many frames")
    args = parser.parse_args()
    if args.max_frames is not None and args.max_frames < 1:
        parser.error("--max-frames must be positive")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        run(
            int(args.source) if str(args.source).isdigit() else args.source,
            args.headless,
            args.max_frames,
        )
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        logger.error("%s", error)
        return 1
    return 0

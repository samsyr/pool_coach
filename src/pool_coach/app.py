import argparse
import logging
import os
import time
from pathlib import Path

from pool_coach import settings
from pool_coach.billiard.shot_detector import ShotDetector
from pool_coach.games.speed_pool import SpeedPool
from pool_coach.pipeline import run_pipeline
from pool_coach.recording.shot_recorder import ShotRecorder
from pool_coach.timing import VideoClock
from pool_coach.vision.backend import BACKENDS, load_detector
from pool_coach.vision.inference import BilliardInference

logger = logging.getLogger(__name__)


def run(
    source: str | int,
    headless: bool = False,
    max_frames: int | None = None,
    pipeline: bool | None = None,
    backend: str = "pytorch",
    imgsz: int | None = None,
) -> None:
    if pipeline is None:
        pipeline = isinstance(source, str) and not headless
    if pipeline and (headless or isinstance(source, int)):
        raise ValueError("--pipeline requires a video file and a window")

    os.environ.setdefault("OPENCV_FFMPEG_READ_ATTEMPTS", "100000")
    import cv2
    from ultralytics import YOLO

    from pool_coach.ui.billiard_ui import BilliardUI

    if threads := os.getenv("POOL_COACH_THREADS"):
        cv2.setNumThreads(int(threads))
    logger.info("OpenCV threads: %d", cv2.getNumThreads())

    for path in (settings.MODEL_PATH, settings.TRACKER_PATH):
        if not path.is_file():
            raise FileNotFoundError(f"Missing application file: {path}")

    capture = cv2.VideoCapture(source)
    count = 0
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Cannot open video source: {source}")
        frame_size = (
            capture.get(cv2.CAP_PROP_FRAME_WIDTH),
            capture.get(cv2.CAP_PROP_FRAME_HEIGHT),
        )
        model, track_options = load_detector(YOLO, backend, imgsz, frame_size)
        vision = BilliardInference(model, track_options=track_options)
        ui = None if headless else BilliardUI(capture)
        if ui:
            ui.clean_demo = isinstance(source, str) and Path(source).resolve() == settings.DEMO_PATH
            ui.paced = ui.paced and isinstance(source, str)
        game = SpeedPool()
        detector = ShotDetector()
        recorder = ShotRecorder(settings.SHOT_RECORDINGS_DIR)
        logger.info("Reading %s", source)

        video = VideoClock(capture.get(cv2.CAP_PROP_FPS)) if isinstance(source, str) else None
        previous_time = None

        def read():
            started = time.perf_counter()
            ok, frame = capture.read()
            timestamp = time.perf_counter()
            if ok and video:
                timestamp = video.advance(capture.get(cv2.CAP_PROP_POS_MSEC))
            return started, ok, frame, timestamp

        def analyze(frame, timestamp):
            nonlocal previous_time
            elapsed = timestamp - previous_time if previous_time is not None else 0.0
            previous_time = timestamp
            vision.detect_balls_in_frame(frame, timestamp)
            text = game.run_frame(vision.balls, vision.ball_count_average, timestamp)
            completed = detector.update(vision.balls, elapsed)
            recorder.on_frame(
                vision.balls,
                game.is_game_on,
                completed,
                source_ms=timestamp * 1000 if video else None,
            )
            # Inference clears the list on its next call, but creates new ball objects.
            return text, completed, tuple(vision.balls), vision.ball_count_average

        if pipeline:
            run_pipeline(read, analyze, ui, max_frames)
            return

        while max_frames is None or count < max_frames:
            read_start, ok, frame, timestamp = read()
            if count == 0:
                first_start = read_start
            if not ok:
                if not count or isinstance(source, int):
                    raise RuntimeError(f"Cannot read frame from {source}")
                break
            result = analyze(frame, timestamp)
            if ui:
                ui.begin_frame(frame, read_start, timestamp)
                ui.wait_for_frame(timestamp)
            count += 1
            if ui and not ui.render(*result):
                break
        if count:
            elapsed = (read_start if not ok else time.perf_counter()) - first_start
            logger.info("Processed %d frames at %.2f FPS", count, count / elapsed)
            if ui:
                ui.log_timings(count)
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
    parser.add_argument("--max-frames", type=int, help="Stop after this many source frames")
    parser.add_argument(
        "--pipeline",
        action=argparse.BooleanOptionalAction,
        help="Overlap analysis and display (default for windowed video files). "
        "Late frames may be skipped. Use --no-pipeline to analyze and display every frame.",
    )
    parser.add_argument(
        "--backend",
        choices=BACKENDS,
        default=os.getenv("POOL_COACH_BACKEND") or "pytorch",
        help="Detector runtime. vulkan uses a GPU without CUDA, such as an AMD Radeon.",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=os.getenv("POOL_COACH_IMGSZ") or None,
        help="Detector input size in pixels on the long side (default 960). "
        "Smaller is faster but misses more balls.",
    )
    args = parser.parse_args()
    if args.imgsz is not None and args.imgsz < 32:
        parser.error("--imgsz must be at least 32")
    if args.max_frames is not None and args.max_frames < 1:
        parser.error("--max-frames must be positive")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        run(
            int(args.source) if str(args.source).isdigit() else args.source,
            args.headless,
            args.max_frames,
            args.pipeline,
            args.backend,
            args.imgsz,
        )
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        logger.error("%s", error)
        return 1
    return 0

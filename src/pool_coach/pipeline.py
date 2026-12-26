"""Ordered file analysis with one prefetched frame and one pending display frame."""

import logging
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from threading import Condition, Event

logger = logging.getLogger(__name__)


class _Rate:
    """Measure completed intervals after ten warm-up frames without keeping a trace."""

    def __init__(self):
        self.count = 0
        self.start = self.end = 0.0

    def tick(self):
        self.count += 1
        self.end = time.perf_counter()
        if self.count == 10:
            self.start = self.end

    @property
    def fps(self):
        return (self.count - 10) / (self.end - self.start) if self.count > 10 else 0.0


def run_pipeline(capture, analyze, ui, max_frames):
    import cv2

    ready = Condition()
    pending = deque(maxlen=1)
    stop = Event()
    finished = False
    analysis_rate = _Rate()
    display_rate = _Rate()

    def read():
        started = time.perf_counter()
        ok, image = capture.read()
        return started, ok, image, capture.get(cv2.CAP_PROP_POS_MSEC) if ok else None

    def produce():
        nonlocal finished
        count = 0
        try:
            with ThreadPoolExecutor(max_workers=1) as reader:
                future = reader.submit(read)
                deadline = first = time.perf_counter()
                while not stop.is_set():
                    started, ok, image, timestamp = future.result()
                    if not ok:
                        if not count:
                            raise RuntimeError("Cannot read first video frame")
                        break
                    last = max_frames is not None and count + 1 >= max_frames
                    if not last:
                        future = reader.submit(read)
                    result = analyze(image, timestamp)
                    count += 1
                    analysis_rate.tick()
                    with ready:
                        pending.append((started, image, result))
                        ready.notify()
                    if last:
                        break
                    if ui.paced:
                        period = 1 / ui.fps
                        deadline += period
                        now = time.perf_counter()
                        if now - deadline > period:
                            deadline = now
                        elif deadline > now:
                            stop.wait(deadline - now)
                return count, time.perf_counter() - first
        finally:
            with ready:
                finished = True
                ready.notify()

    displayed = 0
    age = 0.0
    first_display = None
    with ThreadPoolExecutor(max_workers=1) as worker:
        task = worker.submit(produce)
        try:
            while True:
                with ready:
                    ready.wait_for(lambda: pending or finished)
                    if not pending:
                        break
                    started, frame, result = pending.pop()
                now = time.perf_counter()
                if first_display is None:
                    first_display = now
                ui.begin_frame(frame, now, pace_display=False)
                displayed += 1
                running = ui.render(*result)
                display_rate.tick()
                age += display_rate.end - started
                if not running:
                    break
        finally:
            stop.set()
        count, elapsed = task.result()
    if displayed:
        logger.info(
            "Analysis %d frames %.2f FPS, display %d frames %.2f FPS, skipped %d, "
            "mean read-to-window-events age %.2f ms",
            count,
            count / elapsed,
            displayed,
            displayed / (time.perf_counter() - first_display),
            count - displayed,
            1000 * age / displayed,
        )
        if displayed > 10:
            logger.info(
                "After warm-up: analysis %.2f FPS, display %.2f FPS",
                analysis_rate.fps,
                display_rate.fps,
            )
        ui.log_timings(displayed)

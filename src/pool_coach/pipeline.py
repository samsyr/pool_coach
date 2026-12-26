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


def run_pipeline(read, analyze, ui, max_frames):
    ready = Condition()
    pending = deque(maxlen=1)
    stop = Event()
    finished = False
    analysis_rate = _Rate()
    display_rate = _Rate()

    def produce():
        nonlocal finished
        count = 0
        skipped = 0
        try:
            with ThreadPoolExecutor(max_workers=1) as reader:
                future = reader.submit(read)
                first = time.perf_counter()
                while not stop.is_set():
                    started, ok, image, timestamp = future.result()
                    if not ok:
                        if not count:
                            raise RuntimeError("Cannot read first video frame")
                        break
                    last = max_frames is not None and count + skipped + 1 >= max_frames
                    if not last:
                        future = reader.submit(read)

                    # Freeze the catch-up target so even a slow decoder makes progress.
                    # Drop a frame only if its successor is also due for presentation.
                    now = time.perf_counter()
                    while (
                        not last
                        and ui.paced
                        and count
                        and ui.playback.is_due(timestamp, now, ui.fps)
                        and not stop.is_set()
                    ):
                        candidate = future.result()
                        if not candidate[1]:
                            last = True
                            break
                        if not ui.playback.is_due(candidate[3], now, ui.fps):
                            break
                        started, ok, image, timestamp = candidate
                        skipped += 1
                        last = max_frames is not None and count + skipped + 1 >= max_frames
                        if not last:
                            future = reader.submit(read)
                    if stop.is_set():
                        break
                    result = analyze(image, timestamp)
                    count += 1
                    analysis_rate.tick()
                    if ui.paced and ui.wait_for_frame(timestamp, stop):
                        break
                    with ready:
                        pending.append((started, image, result, timestamp))
                        ready.notify()
                    if last:
                        break
                return count, skipped, time.perf_counter() - first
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
                    started, frame, result, timestamp = pending.pop()
                now = time.perf_counter()
                if first_display is None:
                    first_display = now
                ui.begin_frame(frame, now, timestamp)
                displayed += 1
                running = ui.render(*result)
                display_rate.tick()
                age += display_rate.end - started
                if not running:
                    break
        finally:
            stop.set()
        count, skipped, elapsed = task.result()
    if displayed:
        logger.info(
            "Analysis %d frames %.2f FPS, skipped before analysis %d, "
            "display %d frames %.2f FPS, skipped %d after analysis, "
            "mean read-to-window-events age %.2f ms",
            count,
            count / elapsed,
            skipped,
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

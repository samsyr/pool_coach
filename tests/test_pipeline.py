from threading import Event, current_thread, main_thread
from unittest.mock import Mock

import pytest

from pool_coach.pipeline import run_pipeline


def test_slow_window_skips_only_display_frames(caplog):
    read = Mock()
    read.side_effect = [(0, True, i, i) for i in range(10)]
    ui = Mock(paced=False)
    first_display = Event()
    last_analysis = Event()
    analyzed = []
    shown = []

    def analyze(i, timestamp):
        assert timestamp == i
        if i == 1:
            assert first_display.wait(2)
        analyzed.append(i)
        if i == 9:
            last_analysis.set()
        return (i,)

    def render(i):
        assert current_thread() is main_thread()
        assert ui.begin_frame.call_args.args[0] == i
        shown.append(i)
        first_display.set()
        assert last_analysis.wait(2)
        return True

    ui.render.side_effect = render
    with caplog.at_level("INFO"):
        run_pipeline(read, analyze, ui, 10)
    assert analyzed == list(range(10))
    assert shown[0] == 0 and shown[-1] == 9
    assert len(shown) < 10
    assert f"skipped {10 - len(shown)}" in caplog.text
    assert read.call_count == 10


def test_worker_failure_reaches_main_thread():
    read = Mock()
    read.return_value = (0, True, 1, 0)
    with pytest.raises(ValueError, match="bad frame"):
        run_pipeline(read, Mock(side_effect=ValueError("bad frame")), Mock(), 2)


def test_eof_displays_final_result_and_stops():
    read = Mock()
    read.side_effect = [(0, True, "frame", 0.0), (0, False, None, 0)]
    ui = Mock(paced=False)
    analyze = Mock(return_value=("result",))
    run_pipeline(read, analyze, ui, None)
    analyze.assert_called_once_with("frame", 0.0)
    ui.render.assert_called_once_with("result")
    assert read.call_count == 2


def test_quit_stops_paced_reader():
    read = Mock()
    read.side_effect = [(0, True, "frame", t) for t in range(10)]
    ui = Mock(paced=True)
    ui.playback.is_due.return_value = False
    ui.wait_for_frame.side_effect = lambda t, stop: t > 0 and stop.wait(2)
    ui.render.return_value = False
    run_pipeline(read, Mock(return_value=()), ui, 10)
    ui.render.assert_called_once()
    # One displayed, one awaiting its deadline, and at most one prefetched.
    assert read.call_count <= 3


@pytest.mark.parametrize("limit", [None, 6])
def test_late_analysis_catches_up_by_source_timestamp(monkeypatch, caplog, limit):
    from pool_coach.timing import PlaybackClock

    now = 100.0
    monkeypatch.setattr("pool_coach.pipeline.time.perf_counter", lambda: now)
    positions = [0, 0.03, 0.065, 0.10, 0.15, 0.19]
    read = Mock(
        side_effect=[(now, True, i, t) for i, t in enumerate(positions)] + [(now, False, None, 0)]
    )
    ui = Mock(paced=True, fps=30, playback=PlaybackClock(30))
    analyzed = []

    def analyze(i, timestamp):
        nonlocal now
        analyzed.append(i)
        now += 1 if not i else 0.12
        return (i,)

    def wait(timestamp, stop):
        nonlocal now
        now += ui.playback.delay(timestamp, now, ui.fps)
        return False

    ui.wait_for_frame.side_effect = wait
    with caplog.at_level("INFO"):
        run_pipeline(read, analyze, ui, limit)
    assert analyzed == [0, 1, 3, 5]
    assert read.call_count == (7 if limit is None else 6)
    assert "skipped before analysis 2" in caplog.text
    assert ui.render.call_args.args == (5,)

from threading import Event, current_thread, main_thread
from unittest.mock import Mock

import pytest

from pool_coach.pipeline import run_pipeline


def test_slow_window_skips_only_display_frames(caplog):
    capture = Mock()
    capture.read.side_effect = [(True, i) for i in range(10)]
    capture.get.side_effect = range(10)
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
        run_pipeline(capture, analyze, ui, 10)
    assert analyzed == list(range(10))
    assert shown[0] == 0 and shown[-1] == 9
    assert len(shown) < 10
    assert f"skipped {10 - len(shown)}" in caplog.text
    assert capture.read.call_count == 10


def test_worker_failure_reaches_main_thread():
    capture = Mock()
    capture.read.return_value = (True, 1)
    with pytest.raises(ValueError, match="bad frame"):
        run_pipeline(capture, Mock(side_effect=ValueError("bad frame")), Mock(), 2)


def test_eof_displays_final_result_and_stops():
    capture = Mock()
    capture.read.side_effect = [(True, "frame"), (False, None)]
    capture.get.return_value = 0.0
    ui = Mock(paced=False)
    analyze = Mock(return_value=("result",))
    run_pipeline(capture, analyze, ui, None)
    analyze.assert_called_once_with("frame", 0.0)
    ui.render.assert_called_once_with("result")
    assert capture.read.call_count == 2


def test_quit_stops_paced_reader():
    capture = Mock()
    capture.read.return_value = (True, "frame")
    ui = Mock(paced=True, fps=1)
    ui.render.return_value = False
    run_pipeline(capture, Mock(return_value=()), ui, 3)
    ui.render.assert_called_once()
    assert capture.read.call_count <= 2

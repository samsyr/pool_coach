from unittest.mock import Mock

import cv2
import numpy as np
import pytest

from pool_coach.ui import billiard_ui


@pytest.fixture
def ui(monkeypatch):
    monkeypatch.delenv("POOL_COACH_UNPACED", raising=False)
    monkeypatch.delenv("POOL_COACH_DISPLAY_SIZE", raising=False)
    monkeypatch.setenv("POOL_COACH_KEY_METHOD", "waitKey")
    capture = Mock()
    capture.get.return_value = 50
    return billiard_ui.BilliardUI(capture)


def test_rate_counts_read_intervals(ui):
    for start in (1, 1.01, 1.05):
        ui.begin_frame(None, start)
    assert ui.actual_fps == pytest.approx(40)


@pytest.mark.parametrize("method", ["waitKey", "pollKey"])
def test_keys_and_unpaced_render(ui, monkeypatch, method):
    monkeypatch.setenv("POOL_COACH_KEY_METHOD", method)
    monkeypatch.setenv("POOL_COACH_UNPACED", "1")
    ui = billiard_ui.BilliardUI(ui.video_capture)
    keys = Mock(side_effect=map(ord, "+-Q"))
    show = Mock()
    sleep = Mock()
    monkeypatch.setattr(cv2, method, keys)
    monkeypatch.setattr(cv2, "imshow", show)
    monkeypatch.setattr(billiard_ui.time, "sleep", sleep)
    for i, fps in enumerate([51, 50, 50]):
        ui.begin_frame(np.zeros((100, 200, 3), np.uint8), i)
        assert ui.render("", False, (), 0) == (i < 2)
        assert ui.fps == fps
    assert show.call_count == 3
    sleep.assert_not_called()


def test_deadline_includes_read_and_window_events(ui, monkeypatch):
    sleep = Mock()
    monkeypatch.setattr(billiard_ui.time, "sleep", sleep)
    monkeypatch.setattr(
        billiard_ui.time, "perf_counter", Mock(side_effect=[1.01, 1.015, 1.021, 1.04, 1.045])
    )
    monkeypatch.setattr(cv2, "waitKey", lambda ms: -1)
    for start in (1, 1.021):
        ui.begin_frame(None, start)
        ui.wait_and_react_keyboard_input()
    sleep.assert_called_once_with(pytest.approx(0.005))
    assert ui.timings["waitKey"] == pytest.approx(0.010)


def test_scaled_overlapping_boxes_and_history(ui, ball, monkeypatch):
    ui.display_size = (100, 50)
    source = np.full((100, 200, 3), 200, np.uint8)
    monkeypatch.setattr(ui, "show_frame", lambda: None)
    monkeypatch.setattr(ui, "draw_info_texts", lambda text, avg: None)
    monkeypatch.setattr(cv2, "waitKey", lambda ms: -1)
    ui.begin_frame(source, 0)
    ui.render("", False, (ball, ball), 2)
    assert ui.frame.shape == (50, 100, 3)
    assert tuple(ui.frame[0, 0]) == (169, 156, 156)
    assert not ui.mask.any()
    assert np.all(source == 200)
    assert ball.x == 5
    assert ui.tracking_history[1][-1] == (2, 2)
    ui.balls = ()
    for _ in range(billiard_ui.BALL_TAIL_BUFFER_SIZE):
        ui.draw_ball_tails()
    assert not ui.tracking_history


@pytest.mark.parametrize("x,y", [(0, 0), (190, 0), (190, 90), (0, 90)])
def test_edge_boxes_keep_other_side_clear(ui, ball, monkeypatch, x, y):
    ui.display_size = (100, 50)
    ball.xmin, ball.xmax = x, x + 10
    ball.ymin, ball.ymax = y, y + 10
    monkeypatch.setattr(ui, "show_frame", lambda: None)
    monkeypatch.setattr(ui, "draw_info_texts", lambda text, avg: None)
    monkeypatch.setattr(cv2, "waitKey", lambda ms: -1)
    ui.begin_frame(np.zeros((100, 200, 3), np.uint8), 0)
    ui.render("", False, (ball,), 1)
    assert ui.frame[-1 if y else 0, -1 if x else 0].any()
    assert not ui.frame[0 if y else -1, 0 if x else -1].any()
    assert not ui.mask.any()


def test_default_display_size(ui):
    assert ui.display_size == (960, 540)

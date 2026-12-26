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
    ui.window_open = True
    monkeypatch.setattr(cv2, "getWindowProperty", lambda *args: 1)
    monkeypatch.setattr(cv2, "getWindowImageRect", lambda name: (0, 0, 960, 540))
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
        billiard_ui.time, "perf_counter", Mock(side_effect=[1.0, 1.015, 1.021, 1.045])
    )
    for timestamp in (0, 0.02, 0.04):
        ui.wait_for_frame(timestamp)
    sleep.assert_called_once_with(pytest.approx(0.005))


def test_scaled_markers_and_history(ui, ball, monkeypatch):
    ui.display_size = (100, 50)
    source = np.full((100, 200, 3), 200, np.uint8)
    monkeypatch.setattr(ui, "show_frame", lambda: None)
    monkeypatch.setattr(ui, "draw_info_texts", lambda text, avg: None)
    monkeypatch.setattr(cv2, "waitKey", lambda ms: -1)
    ui.begin_frame(source, 0)
    ui.render("", False, (ball, ball), 2)
    assert ui.frame.shape == (50, 100, 3)
    assert (ui.frame[:12, :12] != 200).any()
    assert np.all(source == 200)
    assert ball.x == 5
    assert ui.trails.history[1][-1][1:3] == (2.5, 2.5)
    ui.balls = ()
    ui.begin_frame(source, 3.0)
    ui.draw_ball_tails()
    assert not ui.trails.history


@pytest.mark.parametrize("x,y", [(0, 0), (190, 0), (190, 90), (0, 90)])
def test_edge_markers_keep_other_side_clear(ui, ball, monkeypatch, x, y):
    ui.display_size = (100, 50)
    ball.xmin, ball.xmax = x, x + 10
    ball.ymin, ball.ymax = y, y + 10
    ball.x, ball.y = x + 5, y + 5
    monkeypatch.setattr(ui, "show_frame", lambda: None)
    monkeypatch.setattr(ui, "draw_info_texts", lambda text, avg: None)
    monkeypatch.setattr(cv2, "waitKey", lambda ms: -1)
    ui.begin_frame(np.zeros((100, 200, 3), np.uint8), 0)
    ui.render("", False, (ball,), 1)
    corner = ui.frame[:: -1 if y else 1, :: -1 if x else 1]
    assert corner[:12, :12].any()
    assert not corner[-12:, -12:].any()


def test_default_display_size(ui):
    assert ui.display_size == (960, 540)


def test_presentation_mode_toggles_details_but_keeps_trails(ui, monkeypatch):
    monkeypatch.setattr(ui, "show_frame", Mock())
    monkeypatch.setattr(cv2, "waitKey", Mock(side_effect=[ord("h"), ord("H"), -1]))
    for method in (
        "draw_ball_tails",
        "highlight_detected_balls",
        "draw_info_texts",
        "draw_shot_completed",
    ):
        monkeypatch.setattr(ui, method, Mock())
    for i in range(3):
        ui.begin_frame(np.zeros((100, 200, 3), np.uint8), i)
        ui.render("", False, (), 0)
    assert ui.draw_ball_tails.call_count == 3
    assert ui.highlight_detected_balls.call_count == 2
    assert ui.draw_info_texts.call_count == 2
    assert ui.draw_shot_completed.call_count == 2


def test_window_resize_keeps_aspect_and_trails(ui, monkeypatch):
    rect = Mock(return_value=(0, 0, 800, 800))
    visible = Mock(return_value=1)
    monkeypatch.setattr(cv2, "getWindowImageRect", rect)
    monkeypatch.setattr(cv2, "getWindowProperty", visible)
    ui.window_open = True
    assert ui.follow_window_size(1920, 1080)
    assert ui.display_size == (800, 450)
    rect.return_value = (0, 0, 3840, 2160)
    assert ui.follow_window_size(1920, 1080)
    assert ui.display_size == (1280, 720)
    ui.trails.history[1] = [(0, 10, 20, 4)]
    ui.trails.rescale(2, 2)
    assert list(ui.trails.history[1]) == [(0, 20, 40, 8)]
    visible.return_value = 0
    assert not ui.follow_window_size(1920, 1080)

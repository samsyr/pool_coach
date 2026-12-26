from unittest.mock import Mock

import pytest

from pool_coach import settings
from pool_coach.app import main
from pool_coach.vision.inference import BilliardInference


def test_cli_rejects_negative_limit(monkeypatch):
    monkeypatch.setattr("sys.argv", ["pool-coach", "--max-frames", "-1"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


def test_tracking_matches_by_id():
    model = Mock()
    box = Mock()
    box.conf.item.return_value = 0.9
    box.id.item.return_value = 1
    coords = Mock()
    coords.tolist.side_effect = [[0, 0, 10, 10], [3, 4, 13, 14]]
    box.xyxy = [coords]
    model.track.return_value = [Mock(boxes=[box])]
    vision = BilliardInference(model)
    vision.detect_balls_in_frame(Mock(), 0.0)
    assert vision.balls[0].speed == 0
    vision.detect_balls_in_frame(Mock(), 0.04)
    assert vision.balls[0].speed == pytest.approx(125.0)
    assert model.track.call_args.kwargs["tracker"] == str(settings.TRACKER_PATH)
    assert settings.TRACKER_PATH.is_file()


@pytest.mark.parametrize(
    "source,headless,override,expected",
    [
        ("demo.mp4", False, None, True),
        ("demo.mp4", False, False, False),
        ("demo.mp4", True, None, False),
        (0, False, None, False),
    ],
)
def test_pipeline_defaults(monkeypatch, source, headless, override, expected):
    import sys

    import cv2

    from pool_coach import app

    capture = Mock()
    capture.get.return_value = 60
    capture.read.return_value = (True, Mock())
    monkeypatch.setattr(cv2, "VideoCapture", lambda source: capture)
    monkeypatch.setattr(cv2, "destroyAllWindows", Mock())
    monkeypatch.setitem(sys.modules, "ultralytics", Mock())
    monkeypatch.setattr(app, "BilliardInference", Mock(return_value=Mock(balls=[])))
    monkeypatch.setattr(app, "SpeedPool", Mock())
    monkeypatch.setattr(app, "ShotDetector", Mock())
    monkeypatch.setattr(app, "ShotRecorder", Mock())
    monkeypatch.setattr("pool_coach.ui.billiard_ui.BilliardUI.render", Mock())
    pipeline = Mock()
    monkeypatch.setattr(app, "run_pipeline", pipeline)
    app.run(source, headless, 1, override)
    assert pipeline.called is expected
    assert capture.read.called is not expected


@pytest.mark.parametrize("fps", [30, 60, 120])
def test_speed_uses_source_pixels_per_second(fps):
    model = Mock()
    box = Mock()
    box.conf.item.return_value = 0.9
    box.id.item.return_value = 1
    dx = 120 / fps
    coords = Mock()
    coords.tolist.side_effect = [[0, 0, 10, 10], [dx, 0, dx + 10, 10]]
    box.xyxy = [coords]
    model.track.return_value = [Mock(boxes=[box])]
    vision = BilliardInference(model)
    vision.detect_balls_in_frame(Mock(), 0)
    vision.detect_balls_in_frame(Mock(), 1 / fps)
    assert vision.balls[0].speed == pytest.approx(120)

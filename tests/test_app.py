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
    vision.detect_balls_in_frame(Mock())
    assert vision.balls[0].speed == 0
    vision.detect_balls_in_frame(Mock())
    assert vision.balls[0].speed == pytest.approx(5 / settings.INIT_FPS)
    assert model.track.call_args.kwargs["tracker"] == str(settings.TRACKER_PATH)
    assert settings.TRACKER_PATH.is_file()

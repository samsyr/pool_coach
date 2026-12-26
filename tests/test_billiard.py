import pytest

from pool_coach.billiard.ball import BilliardBall
from pool_coach.billiard.collisions import contact_points
from pool_coach.billiard.shot_detector import ShotDetector
from pool_coach.settings import BALL_MOVEMENT_THRESHOLD


def test_bounds(ball):
    assert (ball.x, ball.y, ball.get_radius()) == (5, 5, 5)


@pytest.mark.parametrize(("offset", "points"), [(10, [(10, 5)]), (11, [])])
def test_contact_once(ball, offset, points):
    other = BilliardBall(2, offset, 0, offset + 10, 10, 1)
    assert contact_points([ball, other]) == points


def test_shot_requires_movement_then_consecutive_still_frames(ball):
    detector = ShotDetector(2)
    assert not detector.update([ball], 1.0)
    assert not detector.update([ball], 1.0)
    ball.speed = BALL_MOVEMENT_THRESHOLD
    assert not detector.update([ball], 1.0)
    ball.speed = 0
    assert not detector.update([ball], 1.0)
    assert not detector.update([], 1.0)
    assert not detector.update([ball], 1.0)
    assert detector.update([ball], 1.0)
    assert detector.update([ball], 1.0)
    ball.speed = BALL_MOVEMENT_THRESHOLD * 2
    assert not detector.update([ball], 1.0)


def test_invalid_settle_time():
    with pytest.raises(ValueError):
        ShotDetector(0)


@pytest.mark.parametrize(("fps", "frames"), [(30, 13), (60, 25), (120, 50)])
def test_settle_duration_uses_source_time(ball, fps, frames):
    detector = ShotDetector()
    ball.speed = 55
    assert not detector.update([ball], 0)
    ball.speed = 0
    for _ in range(frames - 1):
        assert not detector.update([ball], 1 / fps)
    assert detector.update([ball], 1 / fps)

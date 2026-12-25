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
    assert not detector.update([ball])
    assert not detector.update([ball])
    ball.speed = BALL_MOVEMENT_THRESHOLD
    assert not detector.update([ball])
    ball.speed = 0
    assert not detector.update([ball])
    assert not detector.update([])
    assert not detector.update([ball])
    assert detector.update([ball])
    assert detector.update([ball])
    ball.speed = 1
    assert not detector.update([ball])


def test_invalid_settle_time():
    with pytest.raises(ValueError):
        ShotDetector(0)

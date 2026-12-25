import pytest

from pool_coach.billiard.ball import BilliardBall


@pytest.fixture
def ball() -> BilliardBall:
    return BilliardBall(1, 0, 0, 10, 10, 0.9)

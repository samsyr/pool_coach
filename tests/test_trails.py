import math

import cv2
import numpy as np
import pytest

from pool_coach.billiard.ball import BilliardBall
from pool_coach.ui import trails as trails_module
from pool_coach.ui.demo import suppress_green_paths
from pool_coach.ui.trails import BallTrails, _smooth


@pytest.fixture(autouse=True)
def tail_seconds(monkeypatch):
    monkeypatch.setattr(trails_module, "BALL_TAIL_SECONDS", 0.7)


def draw(trails, t, x=None, y=30, track_id=1):
    image = np.zeros((60, 200, 3), np.uint8)
    balls = () if x is None else (BilliardBall(track_id, x - 10, y - 10, x + 10, y + 10, 1),)
    trails.draw(image, balls, 1, 1, t)
    return image[:, :, 0]


@pytest.mark.parametrize("fps", [30, 60])
def test_tail_tapers_fades_and_spares_ball(fps):
    trails = BallTrails()
    for i in range(int(0.8 * fps) + 1):
        image = draw(trails, i / fps, 10 + 200 * i / fps)
    assert 0 < image[30, 40] < image[30, 90] < image[30, 145] < 255
    assert image[:, 40].sum() < image[:, 145].sum()
    assert not image[30, 170]
    assert not image[:, 181:].any()
    assert draw(trails, 1.1).max() < image.max()
    assert not draw(trails, 0.81 + 0.7).any()
    assert not trails.history


def test_ignore_jitter_occlusions_and_untracked_balls():
    trails = BallTrails()
    draw(trails, 0, 20)
    assert not draw(trails, 0.03, 21).any()
    assert not draw(trails, 0.45, 90).any()
    assert not draw(trails, 0.48, 198).any()
    assert not draw(trails, 0.51, 170, track_id=0).any()


def test_clipped_trail_does_not_wrap():
    trails = BallTrails()
    draw(trails, 0, -5, 1)
    image = draw(trails, 0.05, 40, 1)
    assert image[:8, :25].any()
    assert not image[-10:].any()
    assert not image[:, -10:].any()


def test_smoothing_keeps_cushion_bounce_and_damps_small_wobble():
    path = [(0, 0, 0, 10), (0.1, 10, 1, 10), (0.2, 20, 0, 10), (0.3, 10, 10, 10)]
    result = list(_smooth(path, 10))
    assert result[1][2] == pytest.approx(0.5)
    assert result[2:] == path[2:]


def test_smoothing_flattens_slow_wobble():
    path = [(i / 60, 5 * i, 2 * math.sin(i * math.pi / 5), 10) for i in range(40)]
    result = list(_smooth(path, 10))
    assert max(abs(p[2]) for p in result[6:-6]) < 1


def test_green_paths_are_removed_without_residue():
    image = np.full((540, 960, 3), (110, 120, 125), np.uint8)
    cv2.line(image, (300, 200), (800, 500), (0, 255, 0), 3, cv2.LINE_AA)
    suppress_green_paths(image)
    assert np.abs(image.astype(int) - (110, 120, 125)).max() <= 3


def test_new_track_id_continues_only_the_same_ball():
    trails = BallTrails()
    for i in range(6):
        draw(trails, i / 60, 20 + 5 * i)
    draw(trails, 8 / 60, 60, track_id=2)
    assert list(trails.history) == [2]
    assert len(trails.history[2]) == 7
    draw(trails, 9 / 60, 180, track_id=3)
    assert len(trails.history[3]) == 1

import pytest

from pool_coach.timing import PlaybackClock, VideoClock


def test_variable_source_intervals_and_late_frame():
    playback = PlaybackClock(30)
    assert playback.delay(5.0, 10.0, 30) == 0
    assert playback.delay(5.032, 10.012, 30) == pytest.approx(0.020)
    assert playback.delay(5.080, 10.090, 30) == 0
    assert playback.delay(5.112, 10.100, 30) == pytest.approx(0.012)
    assert playback.delay(5.144, 10.112, 60) == pytest.approx(0.016)


def test_invalid_or_duplicate_timestamps():
    clock = VideoClock(25)
    timestamps = [clock.advance(t) for t in (0, 0, float("nan"), 20, 170)]
    assert timestamps == pytest.approx([0, 0.04, 0.08, 0.12, 0.17])


@pytest.mark.parametrize("fps", [float("nan"), float("inf"), 0, -1])
def test_unavailable_fps(fps):
    clock = VideoClock(fps)
    assert clock.advance(-1) == 0
    assert clock.advance(-1) == pytest.approx(1 / 30)

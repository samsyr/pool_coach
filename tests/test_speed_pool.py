from pool_coach.billiard.ball import BilliardBall
from pool_coach.games.speed_pool import SpeedPool


def layout(spacing):
    return [BilliardBall(i, i * spacing, 0, i * spacing + 10, 10, 1) for i in range(10)]


def test_rack_break_and_finish(monkeypatch):
    game = SpeedPool()
    times = iter([1.0, 3.5])
    monkeypatch.setattr("pool_coach.games.speed_pool.time.perf_counter", lambda: next(times))
    game.run_frame(layout(500), 10)
    assert not game.is_game_on
    game.run_frame(layout(12), 10)
    assert game.rack_has_been_ready
    game.run_frame(layout(500), 10)
    assert game.is_game_on
    game.run_frame(layout(12)[:1], 1)
    assert not game.is_game_on
    assert game.rack_time == 2.5
    assert not game.rack_has_been_ready


def test_rerack_resets_timer():
    game = SpeedPool()
    game.run_frame(layout(12), 10)
    game.run_frame(layout(500), 10)
    game.run_frame(layout(12), 10)
    assert not game.is_game_on
    assert game.rack_time == 0


def test_video_time_controls_rack_timer():
    game = SpeedPool()
    game.run_frame(layout(12), 10, 0)
    game.run_frame(layout(500), 10, 1.5)
    game.run_frame(layout(500), 9, 6.25)
    assert game.rack_time == 4.75

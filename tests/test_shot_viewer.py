import json
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

from pool_coach.billiard.ball import BilliardBall
from pool_coach.recording.shot_reader import ShotFrame, read_shot, shot_files
from pool_coach.visualization import shot_viewer, timeline
from pool_coach.visualization.shot_player import ShotPlayer
from pool_coach.visualization.table_renderer import TableRenderer


@pytest.fixture
def frames():
    return [
        ShotFrame(t, (BilliardBall(1, x, 10, x + 20, 30, 0.9),))
        for t, x in [(0, 100), (0.1, 150), (0.35, 200)]
    ]


@pytest.mark.parametrize("video", [False, True])
def test_read_shot_uses_one_relative_clock(tmp_path, ball, video):
    path = tmp_path / "shot.json"
    first = {"t_perf": 60, "balls": [ball.to_record()]}
    last = {"t_perf": 61, "balls": []}
    if video:
        first["source_ms"] = 4000
        last["source_ms"] = 4250
    path.write_text(json.dumps({"frames": [first, last]}))
    start, end = read_shot(path)
    assert start.seconds == 0
    assert start.balls[0].to_record() == ball.to_record()
    assert end.seconds == (0.25 if video else 1)
    assert not end.balls


@pytest.mark.parametrize(
    "data",
    [
        [],
        [{"t_perf": 2, "balls": []}],
        [{"t_perf": 2, "balls": []}, {"t_perf": 1, "balls": []}],
        [{"t_perf": None, "balls": []}],
    ],
)
def test_invalid_recording(tmp_path, data):
    path = tmp_path / "shot.json"
    path.write_text(json.dumps({"frames": data}))
    with pytest.raises(ValueError):
        read_shot(path)


def test_play_pause_slow_motion_and_restart(frames):
    player = ShotPlayer(frames)
    player.advance(0.1)
    assert player.index == 1
    player.handle_key(" ")
    player.advance(10)
    assert player.position == 0.1
    player.handle_key("-")
    player.handle_key(" ")
    player.advance(0.4)
    assert player.position == pytest.approx(0.3)
    assert player.index == 1
    player.handle_key("+")
    player.advance(0.1)
    assert player.position == 0.35
    assert player.index == 2 and not player.playing
    player.handle_key(" ")
    assert player.index == 0 and player.playing
    player.advance(0.2)
    player.handle_key("r")
    assert player.position == 0 and player.index == 0


def test_trails_include_skipped_frames_and_clear_after_restart(frames):
    renderer = TableRenderer(frames)
    first = renderer.render(0)
    last = renderer.render(2)
    assert len(renderer.trails.history[1]) == 3
    assert renderer.trails.moving == {1}
    without_trail = TableRenderer([frames[0], frames[-1]])
    without_trail.render(0)
    without_trail.trails.clear()
    assert not np.array_equal(last, without_trail.render(1))
    assert np.array_equal(first, renderer.render(0))
    assert not renderer.trails.moving


def test_viewer_plays_to_end_and_quits(monkeypatch, frames):
    for method in (
        "namedWindow",
        "resizeWindow",
        "imshow",
        "setMouseCallback",
        "destroyAllWindows",
    ):
        monkeypatch.setattr(cv2, method, Mock())
    monkeypatch.setattr(cv2, "getWindowProperty", lambda *_: 1)
    monkeypatch.setattr(cv2, "waitKeyEx", Mock(side_effect=[-1, ord("q")]))
    monkeypatch.setattr(shot_viewer, "time", Mock(perf_counter=Mock(side_effect=[2, 2.5])))
    shot_viewer.show_shot(frames)
    assert cv2.imshow.call_count == 2
    cv2.destroyAllWindows.assert_called_once()


def test_timeline_uses_elapsed_time_and_drag_pauses(frames):
    viewer = shot_viewer.ShotViewer(frames)
    middle = (timeline.LEFT + timeline.RIGHT) // 2
    viewer.mouse(cv2.EVENT_LBUTTONDOWN, middle, timeline.Y, 0, None)
    assert viewer.player.position == pytest.approx(0.175)
    assert viewer.player.index == 1 and not viewer.player.playing
    viewer.mouse(cv2.EVENT_MOUSEMOVE, timeline.RIGHT + 30, timeline.Y + 10, 0, None)
    assert viewer.player.index == 2
    viewer.mouse(cv2.EVENT_LBUTTONUP, timeline.LEFT, timeline.Y, 0, None)
    viewer.mouse(cv2.EVENT_MOUSEMOVE, middle, timeline.Y, 0, None)
    assert viewer.player.index == 0 and not viewer.dragging


def test_frame_steps_are_clamped_and_include_duplicate_timestamps(frames):
    player = ShotPlayer([frames[0], frames[1], frames[1], frames[2]])
    for key, index in [("left", 0), (".", 1), ("right", 2), (".", 3), (".", 3), (",", 2)]:
        player.handle_key(key)
        assert not player.playing
        assert player.index == index
        assert player.position == player.frames[index].seconds


def test_track_selection_speed_distance_and_path_modes(frames):
    viewer = shot_viewer.ShotViewer(frames)
    viewer.handle_key("right")
    x, y, _ = viewer.renderer.circle(frames[1].balls[0])
    viewer.mouse(cv2.EVENT_LBUTTONDOWN, x + shot_viewer.TABLE_X, y + shot_viewer.TABLE_Y, 0, None)
    assert viewer.selected == 1
    assert "500.0 px/s" in viewer.track_info()
    assert "Distance 50.0 px" in viewer.track_info()
    assert "Total 100.0 px" in viewer.track_info()
    viewer.handle_key("-")
    viewer.handle_key("right")
    assert "200.0 px/s" in viewer.track_info()
    viewer.handle_key("left")
    assert "Distance 50.0 px" in viewer.track_info()
    viewer.handle_key("t")
    bare = viewer.compose()
    viewer.handle_key("a")
    paths = viewer.compose()
    # The future segment is visible even while paused at frame two.
    x2, _, _ = viewer.renderer.circle(frames[2].balls[0])
    pixel = y + shot_viewer.TABLE_Y, (x + x2) // 2 + shot_viewer.TABLE_X
    assert not np.array_equal(bare[pixel], paths[pixel])
    viewer.mouse(cv2.EVENT_LBUTTONDOWN, 25, 65, 0, None)
    assert viewer.selected is None
    assert not np.array_equal(paths[pixel], viewer.compose()[pixel])


def test_motion_breaks_at_missing_detections_jumps_and_equal_times(frames):
    first, second, last = frames
    samples = [
        first,
        second,
        ShotFrame(0.2, ()),
        last,
        last,
        ShotFrame(0.4, (BilliardBall(1, 0, 0, 20, 20, 1),)),
    ]
    viewer = shot_viewer.ShotViewer(samples)
    analysis = viewer.renderer.analysis
    assert analysis.totals[1] == 50
    assert [len(segment) for segment in analysis.paths[1]] == [2, 1, 1, 1]
    assert analysis.samples[3][1].speed is None
    assert analysis.samples[4][1].speed is None
    viewer.selected = 1
    viewer.player.seek(0.2)
    assert "Not visible" in viewer.track_info()


def test_browse_game_from_folder_or_recording(tmp_path, ball):
    first = tmp_path / "shot_0001_1.json"
    second = tmp_path / "shot_0002_2.json"
    for path, end in [(second, 2), (first, 1)]:
        path.write_text(
            json.dumps({"frames": [{"t_perf": t, "balls": [ball.to_record()]} for t in (0, end)]})
        )
    files, index = shot_files(tmp_path)
    assert files == [first, second] and index == 0
    assert shot_files(second) == (files, 1)
    assert shot_files(tmp_path / "shot.json") == ([tmp_path / "shot.json"], 0)
    viewer = shot_viewer.ShotViewer(read_shot(first), tuple(files))
    viewer.selected = 1
    viewer.handle_key("-")
    viewer.handle_key("down")
    assert viewer.shot_index == 1 and viewer.player.duration == 2
    assert viewer.selected is None and viewer.player.speed == 0.5
    viewer.handle_key("]")
    assert viewer.shot_index == 1
    viewer.handle_key("up")
    assert viewer.player.duration == 1
    viewer.handle_key("[")
    assert viewer.shot_index == 0

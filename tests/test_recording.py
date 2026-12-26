import json

import pytest

from pool_coach.recording.shot_recorder import ShotRecorder


def test_one_file_per_shot_and_one_directory_per_game(tmp_path, ball):
    recorder = ShotRecorder(tmp_path)
    recorder.on_frame([ball], False, True)
    assert not list(tmp_path.iterdir())
    for completed in (False, True, True, False, True):
        recorder.on_frame([ball], True, completed)
    paths = sorted(tmp_path.glob("game_0001/*.json"))
    assert len(paths) == 2
    first, second = [json.loads(path.read_text()) for path in paths]
    assert first["frame_count"] == 2
    assert first["frames"][0]["balls"][0]["id"] == 1
    assert second["shot_index"] == 2
    assert second["interval_since_previous_shot_completed_sec"] >= 0
    recorder.on_frame([], False, False)
    recorder.on_frame([ball], True, False)
    recorder.on_frame([ball], True, True)
    assert len(list(tmp_path.glob("game_0002/shot_0001_*.json"))) == 1


def test_preserves_existing_game(tmp_path, ball):
    (tmp_path / "game_0001").mkdir()
    ShotRecorder(tmp_path).on_frame([ball], True, False)
    assert (tmp_path / "game_0002").is_dir()


def test_video_timestamp_is_separate_from_processing_time(tmp_path, ball):
    recorder = ShotRecorder(tmp_path)
    recorder.on_frame([ball], True, False, source_ms=0.0)
    recorder.on_frame([ball], True, True, source_ms=16.67)
    frames = json.loads(next(tmp_path.glob("game_*/*.json")).read_text())["frames"]
    assert [frame["source_ms"] for frame in frames] == [0.0, 16.67]
    assert frames[1]["t_perf"] >= frames[0]["t_perf"]


def test_shot_interval_uses_video_time(tmp_path, ball):
    recorder = ShotRecorder(tmp_path)
    for timestamp, completed in [(0, False), (50, True), (100, False), (2050, True)]:
        recorder.on_frame([ball], True, completed, source_ms=timestamp)
    shot = json.loads(next(tmp_path.glob("game_*/shot_0002_*.json")).read_text())
    assert shot["interval_since_previous_shot_completed_sec"] == pytest.approx(2)
    assert shot["speed_unit"] == "px/s"

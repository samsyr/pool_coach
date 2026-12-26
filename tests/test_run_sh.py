import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def launcher(tmp_path):
    script = tmp_path / "run.sh"
    shutil.copy(Path(__file__).resolve().parents[1] / "run.sh", script)
    python = tmp_path / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\n')
    python.chmod(0o755)
    samples = tmp_path / "conf/sample_videos"
    samples.mkdir(parents=True)
    (samples / "game video.mp4").touch()
    return script


def test_source_arguments(launcher, tmp_path):
    def arguments(*args):
        return subprocess.check_output([launcher, *args], text=True).splitlines()[2:]

    path = str(tmp_path / "conf/sample_videos/game video.mp4")
    assert arguments() == []
    assert arguments("game video.mp4") == ["--source", path]
    assert arguments(path, "--max-frames", "90") == ["--source", path, "--max-frames", "90"]
    assert arguments("0") == ["--source", "0"]
    assert arguments("--source", "2") == ["--source", "2"]
    assert arguments("--headless", "--source=game video.mp4") == ["--headless", "--source", path]


def test_missing_video(launcher, tmp_path):
    (tmp_path / "missing.mp4").touch()
    result = subprocess.run([launcher, "missing.mp4"], check=False, capture_output=True, text=True)
    assert result.returncode == 2
    assert "conf/sample_videos/missing.mp4" in result.stderr

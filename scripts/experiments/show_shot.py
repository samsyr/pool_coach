"""Play a recorded shot without opening the video or running inference."""

import argparse
from pathlib import Path

from pool_coach.recording.shot_reader import read_shot, shot_files
from pool_coach.settings import SHOT_RECORDINGS_DIR
from pool_coach.visualization.shot_viewer import show_shot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", nargs="?", type=Path, help="Shot JSON or game folder (default: latest recording)"
    )
    args = parser.parse_args()
    path = args.path
    try:
        if path is None:
            path = max(
                SHOT_RECORDINGS_DIR.glob("game_*/shot_*.json"),
                key=lambda p: p.stat().st_mtime_ns,
                default=None,
            )
            if path is None:
                parser.error("No recordings found. Specify a shot JSON file.")
        files, index = shot_files(path)
        frames = read_shot(files[index])
        print(f"{files[index]} - {len(frames)} frames, {frames[-1].seconds:.2f} s")
        show_shot(frames, tuple(files), index)
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as error:
        parser.error(f"Cannot read {path}: {error}")


if __name__ == "__main__":
    main()

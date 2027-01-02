# Virtual Billiard Coach

![Pale blue trails follow the balls during shots on a gray table and a break on a brown table](doc/demo.gif)

*[Watch Pool Coach track balls on two different tables](doc/ball-trails.mp4) (24 seconds, MP4, normal speed, silent).*

Pool Coach tracks billiard balls in overhead video, detects the break, times a
Speed Pool game and records completed shots for analysis.

## Interested in using Pool Coach?

Coaching and progress tracking look especially promising. Repeating a drill
could reveal patterns in cue ball position and show how consistency changes
over time.

[Help wanted · Explore coaching ideas and suggest a drill](doc/help-wanted.md)

## How it works

YOLO11 detects balls and ByteTrack assigns track IDs. The application compares
positions across frames to estimate motion. Two independent pieces of game logic
use those observations to answer different questions.

- [Speed Pool](src/pool_coach/games/speed_pool.py) looks for a compact rack,
  allows an isolated cue ball and starts the clock when the balls disperse.
  A rolling ball count reduces the effect of brief missed detections.
- [Shot detection](src/pool_coach/billiard/shot_detector.py) waits for movement
  followed by about 417 ms of stillness. Missing detections reset the stillness timer.

```mermaid
flowchart TD
    A[Camera or video] --> B[OpenCV capture]
    B --> C[YOLO11 and ByteTrack]
    C --> D[Tracked balls and motion]
    D --> E[Speed Pool timer]
    D --> F[Shot detector]
    D --> G[OpenCV overlays]
    E --> G
    F --> G
    D --> H[Shot recorder]
    E --> H
    F --> H
    H --> I[JSON files]
```

The [application loop](src/pool_coach/app.py) connects tracking, game state,
recording and the optional display. The rules and recorder run without a camera,
GPU or graphical window in the unit tests.

## Run the demo

Use Python 3.11 from the repository root. The editable install keeps the model,
tracker configuration and video accessible in the checkout.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m pool_coach
```

The default source is the bundled demo. Use `q` to quit and `+` or `-` to adjust
the playback rate for video files. On Linux, `./run.sh` uses the project's virtual
environment, Qt XCB, a 960 × 540 display and four OpenCV threads. Override these
last two settings with `POOL_COACH_DISPLAY_SIZE` and `POOL_COACH_THREADS`.

Pass a source as the first argument to `run.sh` or use `--source`. A filename
is resolved under `conf/sample_videos/`. A number selects a camera.

```bash
./run.sh demo.mp4
./run.sh cover.mp4
./run.sh "/absolute/path/to/my game.mp4" --max-frames 90
./run.sh 0
```

Press **H** during playback to hide the texts for a clean presentation. Press it
again to restore them. Ball markers, trails and the shot-completed border stay
visible. The tapered trails show the last 2.8 seconds of tracked motion. The brighter end
follows the ball. Color (BGR), opacity and lifetime are adjustable in
`src/pool_coach/settings.py` via `BALL_TAIL_COLOR`, `BALL_TAIL_ALPHA` and
`BALL_TAIL_SECONDS`.

Drag the window edges to resize it. The picture keeps its proportions and is redrawn
at the new size up to 1280 × 720. Larger windows scale that image. Closing the window
stops the program.

Windowed video playback overlaps decoding, analysis and display by default.
Playback follows video timestamps, including variable frame intervals. For missing
or repeated timestamps the clock advances by one frame at the reported FPS
(30 FPS fallback if unavailable). The camera uses elapsed capture time.
If analysis falls behind, playback skips to the latest frame due according to
the video clock. A slow window shows the latest completed result. The exit log
counts frames skipped before analysis and after analysis separately.
`--max-frames` counts source frames, including skipped frames.

Use `./run.sh --no-pipeline` to analyze and display every frame even when
playback slows down. Headless file analysis also processes every frame.
Camera capture stays sequential.

For timing experiments, set `POOL_COACH_UNPACED=1` to disable playback pacing
and `POOL_COACH_KEY_METHOD=pollKey` to compare against the default `waitKey(1)`.
The overlay shows the measured rate over up to 200 intervals.

```bash
# Use the first camera
pool-coach --source 0

# Check the model and tracker without opening a window
pool-coach --headless --max-frames 30

# Analyze a local video
pool-coach --source /path/to/game.mp4
```

For the pinned Linux/CUDA environment, install `python -m pip install -r requirements.txt`
before the editable install. A CPU can run the demo, though playback speed depends
on inference time.

### AMD Radeon and other GPUs without CUDA

PyTorch falls back to the CPU on these machines. The optional Vulkan backend runs
the same weights on the GPU through [ncnn](https://github.com/Tencent/ncnn).

```bash
python -m pip install -e ".[vulkan]"
./run.sh demo.mp4 --backend vulkan
./run.sh demo.mp4 --backend vulkan --imgsz 640  # faster, misses more balls
```

The first run converts the weights for the video's shape and stores the result under
`model/`, which Git ignores. Set `POOL_COACH_BACKEND=vulkan` and `POOL_COACH_IMGSZ`
to change the defaults. PyTorch remains the default backend.

On an AMD A10-5750M laptop with a Radeon HD 8600M, the network took 236 ms per frame
at 960 and 117 ms at 640, compared with 1434 ms and 698 ms on the CPU. Windowed
playback of the 60 FPS demo showed 2.2 FPS at 960 and 4.2 FPS at 640, because decoding
the skipped frames takes time too. Use `--headless` to analyze every frame.

## Configuration and output

| File | Purpose |
| --- | --- |
| [settings.py](src/pool_coach/settings.py) | Paths, motion thresholds, rack size and overlay settings |
| [bytetrack.yaml](conf/bytetrack.yaml) | Tracker thresholds and track retention |
| `model/best_weights.pt` | Detection weights |
| [Dataset notes](model/README.only_balls.v3i.yolov11.txt) | Roboflow export details |

During an active game, the [recorder](src/pool_coach/recording/shot_recorder.py)
writes a file such as `recordings/game_0001/shot_0001_1760000000.json` when the
balls settle. It stores frame timestamps, track IDs, bounding boxes, centers,
confidence and speed in source pixels per second. Each game gets a separate directory. Git ignores
local recordings. Video frames include the source time in milliseconds
(`source_ms`) alongside the processing timestamp (`t_perf`). The game clock and
shot intervals use video time even in headless mode or at changed playback speed.
Older recordings without `speed_unit` use a different motion score.

## Replay a shot

From the repository root with the virtual environment active, open a local
recording, a game folder, or the latest recording by modification time.

```bash
python scripts/experiments/show_shot.py shot.json
python scripts/experiments/show_shot.py recordings/game_0101/
python scripts/experiments/show_shot.py
```

The viewer needs a graphical desktop and the JSON file. It runs without a
camera, source video or detection model. It fits the view to the detections
across the entire shot. Colors identify tracking IDs and can change when a
track is lost. The green area shows the observed region in camera coordinates.
The recording contains no cushion or pocket locations.

Playback uses video timestamps when available and elapsed processing time
otherwise. Opening a game folder starts at its first `shot_*.json` file.
Opening one of those files lets you browse neighboring shots in the same folder.

Click or drag on the timeline to pause at a point in the shot. Click a tracked
ball to see its current speed, distance so far and total distance for its ID.
Click empty cloth to clear the selection. In the full path view, white highlights
the selected track, including its future motion.

The viewer measures distances in source pixels and speed in pixels per second,
even for older recordings. It uses consecutive centers with the same nonzero ID.
Missing detections, repeated timestamps, gaps over 0.4 seconds and jumps over
ten ball radii break the path. A dash indicates missing speed data. Tracking
jitter can add small distances even when a ball appears stationary.

| Key | Action |
| --- | --- |
| Space | Pause or resume. Replay when finished. |
| R | Restart at the current speed |
| - / + | Change speed from 0.1× to 4× |
| ← / → or `,` / `.` | Pause and step back or forward one frame |
| ↑ / ↓ or `[` / `]` | Previous or next shot in the game |
| A | Toggle full paths for the entire shot |
| T | Toggle fading trails and leave the full path view |
| Q / Esc | Close the viewer |

## Prototype status

Pool Coach uses a publicly available ball detector based on
[Ultralytics YOLO11s](https://docs.ultralytics.com/models/yolo11/).
Using existing weights let us focus on tracking and game logic first. We
haven't fine-tuned the detector for Pool Coach yet. The bundled
`model/best_weights.pt` checkpoint lists AGPL-3.0 in its metadata.

The prototype uses a children's pool table, a miniature version of a full-size
table. Fast-moving balls can disappear from
the tracking overlay during a hard shot. We plan to train on more examples of
fast motion and measure how often tracks are lost or change ID.
[Follow the tracking work in issue #1](https://github.com/samsyr/pool_coach/issues/1).

See the [performance report in Finnish](doc/optimoinnit.md) for measurements
on the bundled video. Run `./run.sh` to try the default settings.

## Limitations

- Distance thresholds use image pixels. Changing camera height or resolution
  may require recalibration.
- Image speed depends on camera geometry. The movement threshold is 54 px/s,
  equivalent to the original 0.9 pixels per frame at 60 FPS.
- Skipping frames before analysis may miss short movements or break tracks.
  For frame-by-frame shot analysis, use `--no-pipeline` or `--headless`.
- Contact detection estimates overlapping ball positions. The experimental
  visualizations in `scripts/experiments/` are separate from the live display.

## Development

For a lightweight test environment, start with a fresh Python 3.11 virtual
environment and run the same checks as [GitHub Actions](.github/workflows/tests.yml).

```bash
python -m pip install --no-deps -e .
python -m pip install -r requirements-dev.txt
python -m pip install numpy==2.4.4 opencv-python-headless==4.13.0.92
ruff check .
ruff format --check .
python -m pytest -q --cov
```

The checks fail if branch coverage drops below 80% or a function's cyclomatic
complexity exceeds 21. Both limits reflect the current code and should tighten over time.

The tests cover tracking by ID, ball contact, shot completion, rack transitions,
recording boundaries and command-line validation. The headless demo above
provides a separate integration check with the actual weights.

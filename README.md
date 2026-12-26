# Virtual Billiard Coach

![Overhead view of a break with ball detections and motion trails](doc/demo.gif)

*Recorded prototype run at half speed. [Watch the full demo at normal speed (MP4)](conf/sample_videos/demo.mp4).*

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
  followed by 25 consecutive frames of stillness. An empty frame interrupts the
  count so a tracking dropout cannot complete a shot on its own.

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

Windowed video playback overlaps decoding, analysis and display by default.
Every input frame goes through tracking and shot recording in order. A slow window
shows the latest completed result, so motion trails can have fewer samples. The
exit log reports both rates, skipped display frames and the mean time from the
start of reading to window event processing. Use `--no-pipeline` to show every frame. Camera and headless runs stay sequential.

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
confidence and a motion score. Each game gets a separate directory. Git ignores
local recordings. Video frames include the decoder position in milliseconds
(`source_ms`) alongside the processing timestamp (`t_perf`).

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
- The recorded speed is a motion score based on pixel displacement and a fixed
  FPS setting. It does not measure physical speed.
- The timer uses elapsed processing time. Headless playback runs without a frame
  cap, so its timings can differ from the original video.
- Contact detection estimates overlapping ball positions. The experimental
  visualizations in `scripts/experiments/` are separate from the live display.

## Development

For a lightweight test environment, start with a fresh Python 3.11 virtual
environment and run the same checks as [GitHub Actions](.github/workflows/tests.yml).

```bash
python -m pip install --no-deps -e .
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
python -m pytest -q
```

The tests cover tracking by ID, ball contact, shot completion, rack transitions,
recording boundaries and command-line validation. The headless demo above
provides a separate integration check with the actual weights.

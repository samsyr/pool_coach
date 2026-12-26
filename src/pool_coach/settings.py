from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO_PATH = ROOT / "conf/sample_videos/demo.mp4"
VIDEO_SOURCE: str | int = str(DEMO_PATH)
TRACKER_PATH = ROOT / "conf/bytetrack.yaml"

### Define configuration parameters
DETECTION_THRESHOLD = 0.5
IOU = 0.1
MOVEMENT_THRESHOLD = 1.0
MIN_BALL_COUNT_IN_RACK = 9
VERBOSE = False
BALL_DIAMETER = 50
# Trail age is measured in source seconds. Colors are BGR.
BALL_TAIL_SECONDS = 2.8
BALL_TAIL_ALPHA = 0.94
BALL_TAIL_COLOR = (255, 249, 160)

# Equivalent to the original 0.9 pixels per frame at 60 Hz.
BALL_MOVEMENT_THRESHOLD = 54.0  # source pixels per second
SHOT_SETTLE_SECONDS = 5 / 12
SHOT_ENDED_FLASH_SECONDS = 1.0
SHOT_COMPLETED_BAR_TOP = 256
SHOT_COMPLETED_BAR_HEIGHT = 64
SHOT_COMPLETED_BAR_PAD_X = 10
SHOT_COMPLETED_BAR_ALPHA = 0.25
SHOT_COMPLETED_TEXT = "SHOT COMPLETED"
# Per-shot JSON logs (ball coords each frame); only while speed_pool.is_game_on
SHOT_RECORDINGS_DIR = ROOT / "recordings"


### Define the hardcoded constants
BOUNDING_BOX_COLORS = [
    (164, 120, 87),
    (68, 148, 228),
    (93, 97, 209),
    (178, 182, 133),
    (88, 159, 106),
    (96, 202, 231),
    (159, 124, 168),
    (169, 162, 241),
    (98, 118, 150),
    (172, 176, 184),
]

### Model
MODEL_PATH = ROOT / "model/best_weights.pt"
# The size the weights were trained at. PyTorch reads it from the checkpoint.
VULKAN_IMGSZ = 960

# Colors
BRIGHT_COLOR = (255, 128, 255)
RED_COLOR = (0, 0, 255)
GRAY_COLOR = (128, 128, 128)
LIGHT_BLUE_COLOR = (256, 256, 50)
WHITE_COLOR = (256, 256, 256)

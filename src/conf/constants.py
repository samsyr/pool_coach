### Input video capture parameter
input_video_capture_parameter = 0 # webcam
#input_video_capture_parameter = "./assets/speed_pool.mp4"
#input_video_capture_parameter = "/home/sampo/Videos/demo.mp4"

### Define configuration parameters
DETECTION_THRESHOLD = 0.5
IOU = 0.1
MOVEMENT_THRESHOLD = 1.0
MIN_BALL_COUNT_IN_RACK = 9
VERBOSE = False
BALL_DIAMETER = 50
BALL_TAIL_BUFFER_SIZE = 150
# Polyline blend weight (lower = fainter tails over the video)
BALL_TAIL_LINE_ALPHA = 0.1
# Ball bbox overlay: 0.5 = 50% transparent stroke vs video

BALL_HIGHLIGHT_RECT_ALPHA = 0.25
BALL_HIGHLIGHTED_COLOR = (75, 25, 25)

BALL_MOVEMENT_THRESHOLD = 0.015
# Frames all balls must stay below speed threshold after motion to count "turn over"
SHOT_SETTLE_MIN_FRAMES = 25
# Flash duration (frames) when a turn just ended
SHOT_ENDED_FLASH_FRAMES = 60
SHOT_COMPLETED_BAR_TOP = 256
SHOT_COMPLETED_BAR_HEIGHT = 64
SHOT_COMPLETED_BAR_PAD_X = 10
SHOT_COMPLETED_BAR_ALPHA = 0.25
SHOT_COMPLETED_TEXT = "SHOT COMPLETED"
# Per-shot JSON logs (ball coords each frame); only while speed_pool.is_game_on
SHOT_RECORDINGS_DIR = "recordings"


### Define the hardcoded constants
INIT_FPS = 60
BOUNDING_BOX_COLORS = [(164, 120, 87), (68, 148, 228), (93, 97, 209), (178, 182, 133), (88, 159, 106), (96,202,231), (159,124,168), (169,162,241), (98,118,150), (172,176,184)]

### Model
MODEL_DIR = "model/best_weights.pt"

# Colors
BRIGHT_COLOR = (256, 128, 256)
RED_COLOR = (0, 0, 256)
GRAY_COLOR = (128, 128, 128)
LIGHT_BLUE_COLOR = (256, 256, 50)
WHITE_COLOR = (256, 256, 256)


import os

import cv2
from ultralytics import YOLO

from billiard.inference import BilliardInference
from conf import constants
from games.speed_pool import SpeedPool
from ui.billiard_ui import BilliardUI
from utils.shot_recorder import ShotRecorder

os.environ["OPENCV_FFMPEG_READ_ATTEMPTS"] = "100000"

video_capture = cv2.VideoCapture(constants.input_video_capture_parameter)
model = YOLO(constants.MODEL_DIR, task='detect')
billiard_inference = BilliardInference(model)
ui = BilliardUI(billiard_inference, video_capture)
speed_pool = SpeedPool()
shot_recorder = ShotRecorder(constants.SHOT_RECORDINGS_DIR, speed_pool)
while True:
    frame = ui.read_frame()
    billiard_inference.detect_balls_in_frame(frame)
    game_info_text = speed_pool.run_frame(billiard_inference)

    ui.update_shot_settled_state(speed_pool)
    shot_recorder.on_frame(billiard_inference, ui.shot_completed)
    ui.highlight_detected_balls()
    ui.draw_ball_tails()
    ui.draw_info_texts(game_info_text)
    ui.draw_shot_completed()
    ui.show_frame()
    ui.wait_and_react_keyboard_input()

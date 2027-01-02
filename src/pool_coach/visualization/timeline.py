"""Shared drawing and pointer coordinates in the OpenCV image."""

import cv2

from pool_coach.visualization.table_renderer import HEIGHT, WIDTH

LEFT = 216
RIGHT = WIDTH - 196
Y = HEIGHT + 84


def contains(x: int, y: int) -> bool:
    return LEFT - 8 <= x <= RIGHT + 8 and abs(y - Y) <= 14


def time_at(x: int, duration: float) -> float:
    return max(0, min(1, (x - LEFT) / (RIGHT - LEFT))) * duration


def draw(image, position: float, duration: float, color):
    fraction = position / duration if duration else 1
    knob = LEFT + round((RIGHT - LEFT) * fraction)
    cv2.line(image, (LEFT, Y), (RIGHT, Y), (77, 75, 58), 3)
    cv2.line(image, (LEFT, Y), (knob, Y), color, 3)
    cv2.circle(image, (knob, Y), 6, color, -1, cv2.LINE_AA)

"""Suppress the green paths baked into the bundled screen recording."""

import cv2
import numpy as np


def suppress_green_paths(frame: np.ndarray) -> None:
    # Find the lines and build the smooth fill at half size to keep playback fast.
    h, w = frame.shape[:2]
    size = (max(1, w // 2), max(1, h // 2))
    small = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
    b, g, r = cv2.split(small)
    mask = cv2.compare(cv2.subtract(g, cv2.max(b, r)), 24, cv2.CMP_GT)
    # The upper-left timer in the old UI is green too.
    mask[: round(size[1] * 0.145), : round(size[0] * 0.19)] = 0
    if not cv2.countNonZero(mask):
        return

    # Cover the compression fringe, then fill from the surrounding cloth.
    reach = 2 * max(1, round(w / 480)) + 1
    mask = cv2.dilate(mask, np.ones((reach, reach), np.uint8))
    # The old magenta boxes must not bleed into the fill.
    magenta = cv2.compare(cv2.subtract(cv2.min(b, r), g), 40, cv2.CMP_GT)
    magenta = cv2.dilate(magenta, np.ones((3, 3), np.uint8))
    keep = cv2.bitwise_not(cv2.bitwise_or(mask, magenta))
    window = (2 * reach + 1, 2 * reach + 1)
    known = cv2.boxFilter(cv2.bitwise_and(small, small, mask=keep), cv2.CV_32F, window)
    weight = cv2.boxFilter(keep, cv2.CV_32F, window) / 255

    # OpenCV 4 returns (N, 1, 2) and OpenCV 5 returns (N, 2).
    points = cv2.findNonZero(cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST))
    x, y = points.reshape(-1, 2).T
    sx, sy = np.minimum(x // 2, size[0] - 1), np.minimum(y // 2, size[1] - 1)
    share = weight[sy, sx]
    known_nearby = share > 0.02
    x, y, sx, sy = (v[known_nearby] for v in (x, y, sx, sy))
    frame[y, x] = np.rint(known[sy, sx] / share[known_nearby, None]).clip(0, 255).astype(np.uint8)

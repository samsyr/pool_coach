"""Time-based tracking overlays in display coordinates."""

import math
from collections import deque
from operator import itemgetter

import cv2
import numpy as np

from pool_coach.settings import (
    BALL_TAIL_ALPHA,
    BALL_TAIL_COLOR,
    BALL_TAIL_SECONDS,
)

# Fixed-point coordinates keep subpixel motion smooth at small display sizes.
_SHIFT = 4
_UNIT = 1 << _SHIFT
_SHADOW = (64, 46, 12)
# Smoothing windows on each side of a point, in frames.
_REACHES = (12, 6, 3, 1)
# Bridge detection gaps up to this many source seconds.
MAX_GAP = 0.4


def _smooth_at(path, i, radius):
    """Average out detector wobble, but keep cushion rebounds sharp."""
    t, x, y, r = path[i]
    limit = (radius * 0.3) ** 2
    for reach in _REACHES:
        if reach > min(i, len(path) - 1 - i):
            continue
        # A window that bends away from its chord contains a real turn.
        window = [path[k] for k in range(i - reach, i + reach + 1)]
        t0, x0, y0, _ = window[0]
        t1, x1, y1, _ = window[-1]
        vx, vy = (x1 - x0) / (t1 - t0), (y1 - y0) / (t1 - t0)
        offsets = [(x0 + (p[0] - t0) * vx - p[1], y0 + (p[0] - t0) * vy - p[2]) for p in window]
        if all(dx * dx + dy * dy < limit for dx, dy in offsets):
            dx, dy = offsets[reach]
            if reach == 1:
                return t, x + dx * 0.5, y + dy * 0.5, r
            n = len(window)
            return (
                t,
                x + dx - sum(o[0] for o in offsets) / n,
                y + dy - sum(o[1] for o in offsets) / n,
                r,
            )
    return path[i]


def _smooth(points, radius):
    return [_smooth_at(points, i, radius) for i in range(len(points))]


class BallTrails:
    def __init__(self):
        self.history = {}
        # Smoothed copies of history. Only the newest points still change.
        self.paths = {}
        self.moving = set()

    def rescale(self, fx, fy):
        """Keep visible trails in place when the display size changes."""
        for trails in (self.history, self.paths):
            for track_id, points in trails.items():
                trails[track_id] = deque(
                    (t, x * fx, y * fy, r * (fx + fy) / 2) for t, x, y, r in points
                )

    def clear(self):
        self.history.clear()
        self.paths.clear()
        self.moving.clear()

    def _adopt(self, track_id, x, y, radius, now, visible):
        """Continue a just-lost trail when the tracker gives the ball a new ID."""
        best = None
        for old_id, points in self.history.items():
            t, px, py, r = points[-1]
            gap = now - t
            if old_id in visible or not 0 < gap <= MAX_GAP:
                continue
            if not 0.6 < radius / r < 1.7:
                continue
            t0, x0, y0, _ = points[-min(4, len(points))]
            if t > t0:
                px += (px - x0) / (t - t0) * gap
                py += (py - y0) / (t - t0) * gap
            error = math.hypot(x - px, y - py) / radius
            if error < 1.5 + 8 * gap and (best is None or error < best[0]):
                best = error, old_id
        if best:
            self.history[track_id] = self.history.pop(best[1])
            self.paths[track_id] = self.paths.pop(best[1])

    def draw(self, frame, balls, sx, sy, now):
        self.update(balls, sx, sy, now)
        self.paint(frame, now)

    def update(self, balls, sx, sy, now, offset=(0, 0)):
        """Track a sample even when playback skips displaying this frame."""
        self.moving.clear()
        for track_id, points in list(self.history.items()):
            path = self.paths[track_id]
            while points and now - points[0][0] >= BALL_TAIL_SECONDS:
                points.popleft()
                path.popleft()
            if not points:
                del self.history[track_id], self.paths[track_id]

        visible = {ball.id for ball in balls}
        for ball in balls:
            if not ball.id:
                continue
            x, y = ball.x * sx + offset[0], ball.y * sy + offset[1]
            radius = max(2, ((ball.xmax - ball.xmin) * sx + (ball.ymax - ball.ymin) * sy) / 4)
            if ball.id not in self.history:
                self._adopt(ball.id, x, y, radius, now, visible)
            points = self.history.setdefault(ball.id, deque())
            path = self.paths.setdefault(ball.id, deque())
            if points:
                t, px, py, _ = points[-1]
                # Avoid drawing a chord across a long occlusion or an ID jump.
                if now < t or now - t > MAX_GAP or math.hypot(x - px, y - py) > 10 * radius:
                    points.clear()
                    path.clear()
                elif now == t:
                    continue
            points.append((now, x, y, radius))
            path.append(points[-1])
            # A point changes only when a longer smoothing window becomes available.
            for reach in _REACHES:
                if reach < len(points):
                    path[-1 - reach] = _smooth_at(points, len(points) - 1 - reach, radius)

        # Let the visible path fade even if a ball has fallen into a pocket.
        for track_id, points in self.history.items():
            _, cx, cy, radius = points[-1]
            # Ignore detector jitter when the ball is at rest.
            if any((x - cx) ** 2 + (y - cy) ** 2 > radius**2 for _, x, y, _ in points):
                self.moving.add(track_id)

    def paint(self, frame, now):
        if self.moving:
            self._draw_paths(frame, [self.paths[i] for i in self.moving], now)

    @staticmethod
    def _draw_paths(frame, paths, now):
        """Draw all trails into one mask so the cost barely depends on their number."""
        arrays = [np.array(path) for path in paths]
        radius = max(path[-1][3] for path in paths)
        pad = math.ceil(radius) + 3
        h, w = frame.shape[:2]
        low = np.min([a[:, 1:3].min(axis=0) for a in arrays], axis=0)
        high = np.max([a[:, 1:3].max(axis=0) for a in arrays], axis=0)
        x0, y0 = max(0, int(low[0]) - pad), max(0, int(low[1]) - pad)
        x1, y1 = min(w, int(high[0]) + pad + 1), min(h, int(high[1]) + pad + 1)
        if x1 <= x0 or y1 <= y0:
            return

        pieces = []
        for points in arrays:
            steps = np.hypot(np.diff(points[:, 1]), np.diff(points[:, 2]))
            points = points[np.concatenate(([True], steps > 0.01))]
            steps = steps[steps > 0.01]
            if not len(steps):
                continue
            # Resample evenly along the path so the taper has no visible steps.
            along = np.concatenate(([0.0], np.cumsum(steps)))
            nodes = np.linspace(0, along[-1], max(2, math.ceil(along[-1] / 8) + 1))
            t = np.interp(nodes, along, points[:, 0])
            center = np.stack(
                (np.interp(nodes, along, points[:, 1]), np.interp(nodes, along, points[:, 2])), 1
            ) - (x0, y0)
            # Age fades the trail. Distance tapers it even when a fast ball
            # has covered the whole path within a few frames.
            age = np.clip(1 - (now - t) / BALL_TAIL_SECONDS, 0, 1)
            life = age * np.sqrt(nodes / along[-1])
            width = max(2, points[-1, 3] * 0.52)
            half = np.maximum(0.5, width * life * (1 + 0.35 * life**3) / 2)

            delta = np.diff(center, axis=0)
            delta /= np.maximum(np.hypot(delta[:, 0], delta[:, 1]), 1e-6)[:, None]
            normal = np.stack((-delta[:, 1], delta[:, 0]), 1)
            start, end = normal * half[:-1, None], normal * half[1:, None]
            quads = np.stack(
                (center[:-1] + start, center[1:] + end, center[1:] - end, center[:-1] - start), 1
            )
            turns = np.append((delta[1:] * delta[:-1]).sum(axis=1) < 0.995, False)
            pieces += zip(
                life[1:].tolist(),
                np.rint(255 * life[1:] ** 1.2).tolist(),
                np.rint(quads * _UNIT).astype(np.int32),
                turns.tolist(),
                np.rint(center[1:] * _UNIT).astype(int).tolist(),
                np.rint(half[1:] * _UNIT).astype(int).tolist(),
            )

        roi = frame[y0:y1, x0:x1]
        mask = np.zeros(roi.shape[:2], np.uint8)
        # Oldest first, so the fresher trail stays on top where paths cross.
        pieces.sort(key=itemgetter(0))
        for _, opacity, quad, turn, center, half in pieces:
            cv2.fillConvexPoly(mask, quad, opacity, cv2.LINE_AA, _SHIFT)
            if turn:  # Round the corners.
                cv2.circle(mask, center, half, opacity, -1, cv2.LINE_AA, _SHIFT)

        # A low-contrast penumbra keeps the light stroke legible on pale cloth.
        size = mask.shape[::-1]
        soft = cv2.resize(mask, (size[0] // 2 + 1, size[1] // 2 + 1), interpolation=cv2.INTER_AREA)
        soft = cv2.GaussianBlur(soft, (0, 0), max(0.6, radius * 0.14))
        soft = cv2.resize(soft, size, interpolation=cv2.INTER_LINEAR)
        core = cv2.GaussianBlur(mask, (3, 3), 0.7)
        for layer in (soft, core):
            for path in paths:
                _, x, y, r = path[-1]
                center = (round((x - x0) * _UNIT), round((y - y0) * _UNIT))
                cv2.circle(layer, center, round(r * _UNIT), 0, -1, cv2.LINE_AA, _SHIFT)

        # Trails cover a small part of the table, so blend only the pixels they touch.
        touched = cv2.findNonZero(cv2.max(soft, core))
        if touched is None:
            return
        x, y = touched.reshape(-1, 2).T
        pixels = roi[y, x].astype(np.float32)
        for layer, strength, color in (
            (soft, 0.62, _SHADOW),
            (core, BALL_TAIL_ALPHA, BALL_TAIL_COLOR),
        ):
            alpha = layer[y, x].astype(np.float32)[:, None] * (strength / 255)
            pixels += alpha * (np.float32(color) - pixels)
        roi[y, x] = np.rint(pixels).astype(np.uint8)

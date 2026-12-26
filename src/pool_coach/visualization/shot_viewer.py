"""OpenCV window for recorded shot playback and track inspection."""

import time
from pathlib import Path

import cv2
import numpy as np

from pool_coach.recording.shot_reader import ShotFrame, read_shot
from pool_coach.visualization import timeline
from pool_coach.visualization.shot_player import ShotPlayer
from pool_coach.visualization.table_renderer import HEIGHT, WIDTH, TableRenderer

WINDOW = "Pool Coach | Shot Viewer"
ACCENT = (180, 236, 107)
WHITE = (247, 247, 239)
MUTED = (174, 177, 154)
TABLE_X, TABLE_Y = 20, 58
# waitKeyEx returns platform-specific codes for arrow keys.
ARROWS = {
    code: name
    for name, codes in (
        ("left", (65361, 2424832, 63234)),
        ("right", (65363, 2555904, 63235)),
        ("up", (65362, 2490368, 63232)),
        ("down", (65364, 2621440, 63233)),
    )
    for code in codes
}


class ShotViewer:
    def __init__(self, frames: list[ShotFrame], paths: tuple[Path, ...] = (), index=0):
        self.paths = paths
        self.shot_index = index
        self.player = ShotPlayer(frames)
        self.renderer = TableRenderer(frames)
        self.selected = None
        self.all_paths = False
        self.trails = True
        self.dragging = False
        self.dirty = True

    def change_shot(self, direction):
        index = self.shot_index + direction
        if not 0 <= index < len(self.paths):
            return
        frames = read_shot(self.paths[index])
        speed = self.player.speed
        self.player = ShotPlayer(frames)
        self.player.speed = speed
        self.renderer = TableRenderer(frames)
        self.shot_index = index
        self.selected = None
        self.dragging = False

    def handle_key(self, key: str):
        if key in ("up", "["):
            self.change_shot(-1)
        elif key in ("down", "]"):
            self.change_shot(1)
        elif key == "a":
            self.all_paths = not self.all_paths
        elif key == "t":
            self.all_paths = False
            self.trails = not self.trails
        else:
            self.player.handle_key(key)
        self.dirty = True

    def mouse(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.dragging = timeline.contains(x, y)
            if TABLE_X <= x < TABLE_X + WIDTH and TABLE_Y <= y < TABLE_Y + HEIGHT:
                self.selected = self.renderer.ball_at(self.player.index, x - TABLE_X, y - TABLE_Y)
                self.dirty = True
        if self.dragging and event in (
            cv2.EVENT_LBUTTONDOWN,
            cv2.EVENT_MOUSEMOVE,
            cv2.EVENT_LBUTTONUP,
        ):
            self.player.seek(timeline.time_at(x, self.player.duration))
            self.dragging = event != cv2.EVENT_LBUTTONUP
            self.dirty = True

    def track_info(self) -> str:
        if self.selected is None:
            return "Click a ball to inspect its speed and distance"
        analysis = self.renderer.analysis
        motion = analysis.samples[self.player.index].get(self.selected)
        total = analysis.totals[self.selected]
        if motion is None:
            return f"Track {self.selected}    Not visible in this frame    Total {total:.1f} px"
        speed = "--" if motion.speed is None else f"{motion.speed:.1f}"
        return (
            f"Track {self.selected}    {speed} px/s    Distance {motion.distance:.1f} px"
            f"    Total {total:.1f} px"
        )

    def compose(self) -> np.ndarray:
        player = self.player
        table = self.renderer.render(
            player.index, selected=self.selected, all_paths=self.all_paths, trails=self.trails
        )
        image = cv2.copyMakeBorder(
            table, TABLE_Y, 126, TABLE_X, TABLE_X, cv2.BORDER_CONSTANT, value=(30, 27, 17)
        )

        def label(text, x, y, color=WHITE, scale=0.56, weight=1):
            cv2.putText(
                image, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, weight, cv2.LINE_AA
            )

        label("POOL COACH", 24, 36, ACCENT, 0.63, 2)
        label("/   Shot viewer", 182, 36, WHITE, 0.63)
        if self.paths:
            path = self.paths[self.shot_index]
            title = path.parent.name if len(self.paths) > 1 else path.name
            label(f"{title[:20]}    Shot {self.shot_index + 1} / {len(self.paths)}", 385, 36)
        frame = player.frames[player.index]
        counter = f"Frame {player.index + 1} / {len(player.frames)}"
        counter_width = cv2.getTextSize(counter, cv2.FONT_HERSHEY_SIMPLEX, 0.56, 1)[0][0]
        label(f"{len(frame.balls)} balls", WIDTH - counter_width - 100, 36, MUTED)
        label(counter, WIDTH + 16 - counter_width, 36)
        y = timeline.Y
        state = "Playing" if player.playing else "Paused"
        if player.position >= player.duration:
            state = "Finished"
        label(state, 24, y + 6, ACCENT, 0.59, 2)
        label(f"{player.speed:g}x", 132, y + 6)
        timeline.draw(image, player.position, player.duration, ACCENT)
        label(f"{player.position:.2f} / {player.duration:.2f} s", 916, y + 6)
        label(self.track_info(), 24, y + 42, WHITE if self.selected else MUTED)
        mode = "All paths" if self.all_paths else ("Trails" if self.trails else "No trails")
        label(mode, 990, y + 42, ACCENT)
        label(
            "SPACE  Play/pause     R  Restart     -/+  Speed     ,/.  Frame     [/]  Shot     A  All paths     T  Trails     Q  Quit",
            24,
            y + 80,
            MUTED,
            0.50,
        )
        self.dirty = False
        return image


def show_shot(frames: list[ShotFrame], paths: tuple[Path, ...] = (), index=0):
    viewer = ShotViewer(frames, paths, index)
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO | cv2.WINDOW_GUI_NORMAL)
    try:
        cv2.resizeWindow(WINDOW, 960, 723)
        cv2.setMouseCallback(WINDOW, viewer.mouse)
        previous = time.perf_counter()
        while True:
            player = viewer.player
            if viewer.dirty or player.index != viewer.renderer.index:
                cv2.imshow(WINDOW, viewer.compose())
            code = cv2.waitKeyEx(5 if player.playing else 40)
            key = ARROWS.get(code, chr(code).lower() if 0 <= code < 128 else "")
            if key in ("q", "\x1b"):
                break
            try:
                if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                    break
            except cv2.error:  # Qt may already have destroyed the window.
                break
            if key:
                # Pause and step relative to the frame actually on screen.
                viewer.handle_key(key)
                previous = time.perf_counter()
            else:
                now = time.perf_counter()
                was_playing = player.playing
                player.advance(now - previous)
                previous = now
                if was_playing != player.playing:
                    viewer.dirty = True
    finally:
        cv2.destroyAllWindows()

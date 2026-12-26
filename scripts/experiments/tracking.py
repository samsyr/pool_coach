import argparse
import os
from collections import deque

import numpy as np
from ultralytics import YOLO

from pool_coach.opencv import cv2


def window_closed(window_name: str) -> bool:
    """
    Best-effort, cross-backend-ish detection of an OpenCV window being closed.
    On some Linux HighGUI backends WND_PROP_VISIBLE is unreliable, so we check
    multiple properties and handle cv2.error.
    """
    try:
        visible = cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE)
        # Often becomes 0 when closed (but not always)
        if visible < 1:
            return True

        autosize = cv2.getWindowProperty(window_name, cv2.WND_PROP_AUTOSIZE)

        # Often becomes -1 when the window is destroyed
        return autosize < 0
    except cv2.error:
        # If the backend can't find the window, treat it as closed.
        return True


def main() -> None:
    os.environ["OPENCV_FFMPEG_READ_ATTEMPTS"] = "100000"
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--resolution", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"),
        help="Preview size in pixels (defaults to the source resolution)",
        default=[800, 600]
    )
    resolution = parser.parse_args().resolution
    if resolution and min(resolution) <= 0:
        parser.error("width and height must be positive")

    # Load the YOLO11 model
    model = YOLO("model/best_weights.pt", verbose=False)

    # Open the video file or real time webcam
    # input_video_capture_parameter = 2 # Realtime webcam capture
    input_video_capture_parameter = "conf/sample_videos/demo.mp4"

    cap = cv2.VideoCapture(input_video_capture_parameter)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video source: {input_video_capture_parameter}")

    window_name = "YOLO11 Tracking"
    tracking_history = {}



    try:
        while cap.isOpened():
            success, frame = cap.read()
            if success:
                # Run YOLO11 tracking on the frame, persisting tracks between frames
                results = model.track(frame, persist=True)

                # Visualize the results on the frame
                annotated_frame = results[0].plot(labels=False)

                # Update tracking history and draw lines
                for track in results[0].boxes:
                    track_id = int(track.id[0]) if track.id[0] is not None else 0
                    if track_id is not None:
                        x_center = int((track.xyxy[0][0] + track.xyxy[0][2]) / 2)
                        y_center = int((track.xyxy[0][1] + track.xyxy[0][3]) / 2)
                        if track_id not in tracking_history:
                            tracking_history[track_id] = deque(maxlen=500)
                        tracking_history[track_id].append((x_center, y_center))
                        if len(tracking_history[track_id]) > 1:
                            cv2.polylines(
                                annotated_frame,
                                [np.array(tracking_history[track_id], dtype=np.int32)],
                                isClosed=False,
                                color=(0, 255, 0),
                                thickness=2,
                            )

                # Display the annotated frame
                annotated_frame = cv2.resize(annotated_frame, tuple(resolution))
                cv2.imshow(window_name, annotated_frame)

                # Break the loop if 'q' is pressed
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

                # Now that waitKey processed events, check if the user closed the window
                if window_closed(window_name):
                    break

    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

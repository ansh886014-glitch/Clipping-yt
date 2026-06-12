from __future__ import annotations

from typing import Any


class VisualAnalyzer:
    def detect_action_scenes(self, video_path: str, threshold: float = 30.0) -> list[dict[str, Any]]:
        try:
            import cv2
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("opencv-python and numpy are required for visual analysis.") from exc

        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30

        prev_frame = None
        action_moments: list[dict[str, Any]] = []
        frame_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if prev_frame is not None:
                diff = cv2.absdiff(prev_frame, gray)
                motion_score = float(np.mean(diff))
                if motion_score > threshold:
                    action_moments.append(
                        {
                            "timestamp": round(frame_count / fps, 2),
                            "motion_score": round(motion_score, 2),
                        }
                    )

            prev_frame = gray
            frame_count += 1

        cap.release()
        return action_moments

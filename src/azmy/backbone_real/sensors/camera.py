"""Camera abstraction — v8.2 (Sovereign Tactical OS).

Provides a simple interface to read frames from a camera.
On Linux/PC: uses OpenCV.
On Android/Termux: uses a placeholder (requires termux-api or custom bridge).
"""
from __future__ import annotations


class Camera:
    """Simple camera abstraction."""

    def __init__(self, resolution: str = "720p", fps: int = 15):
        self.resolution = resolution
        self.fps = fps
        self._cap = None

    def open(self) -> bool:
        """Open the camera. Returns True on success."""
        try:
            import cv2
            # Parse resolution (e.g., "720p" -> 1280x720)
            width, height = self._parse_resolution(self.resolution)
            self._cap = cv2.VideoCapture(0)
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self._cap.set(cv2.CAP_PROP_FPS, self.fps)
            return self._cap.isOpened()
        except ImportError:
            # OpenCV not available — fallback to Termux API
            return self._open_termux()

    def _open_termux(self) -> bool:
        """Fallback for Termux (requires termux-api)."""
        import shutil
        return shutil.which("termux-camera-photo") is not None

    def read(self) -> bytes | None:
        """Read one frame (JPEG bytes)."""
        # 1. Try OpenCV (Linux/PC)
        if self._cap is not None and self._cap.isOpened():
            ret, frame = self._cap.read()
            if ret:
                import cv2
                _, buf = cv2.imencode(".jpg", frame)
                return buf.tobytes()
        # 2. Fallback to Termux API
        import shutil
        if shutil.which("termux-camera-photo"):
            import subprocess
            import os
            tmp = os.path.join(os.path.expanduser("~"), ".camera_frame.jpg")
            try:
                subprocess.run(
                    ["termux-camera-photo", "-c", "0", tmp],
                    check=True, capture_output=True, timeout=15
                )
                with open(tmp, "rb") as f:
                    data = f.read()
                os.unlink(tmp)
                return data
            except Exception:
                return None
        return None

    def close(self) -> None:
        """Release the camera."""
        if self._cap is not None:
            self._cap.release()

    @staticmethod
    def _parse_resolution(res: str) -> tuple[int, int]:
        mapping = {
            "480p": (640, 480),
            "720p": (1280, 720),
            "1080p": (1920, 1080),
        }
        return mapping.get(res, (1280, 720))

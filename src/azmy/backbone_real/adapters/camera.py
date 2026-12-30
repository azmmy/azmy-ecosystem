from .errors import CapabilityUnavailable


def open_camera(index: int = 0):
    try:
        import cv2  # noqa: PLC0415
    except ImportError as exc:
        raise CapabilityUnavailable(
            "camera",
            "ثبّت: pip install backbone-agents[desktop]",
        ) from exc
    return cv2.VideoCapture(index)

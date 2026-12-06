"""Захват кадра USB-камеры (OpenCV) для policy.

Используется фазой 2/3: когда к камере подключена панорама/лицо, MLP
обучается с веткой кадра (см. docs/ai-policy.md, phase 3).

Пример:
    cam = Camera(dev=0, w=1280, h=720)
    frame = cam.grab()          # -> np.ndarray (h, w) gray, 0..255
    if frame is None: ...
"""
from __future__ import annotations

import threading

import numpy as np

try:  # cv2 нужен только когда реально используется камера (фаза 2/3)
    import cv2  # noqa: F401
    _CV2_ERR = None
except ImportError as _e:  # pragma: no cover
    _CV2_ERR = str(_e)


class Camera:
    def __init__(self, dev: int | str = 0, w: int | None = None, h: int | None = None):
        if _CV2_ERR:
            raise RuntimeError(f"opencv-python не установлен: {_CV2_ERR} — камера отключена")
        src = str(dev)
        self.cap = cv2.VideoCapture(src)
        if not self.cap.isOpened():
            raise RuntimeError(f"Camera {src} not opened")
        if w is not None:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(w))
        if h is not None:
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(h))
        self.w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        self.h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        self.fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 0.0)
        self.uri = src if src.startswith("rtsp://") else None
        self._lock = threading.Lock()
        self._frame = None
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._running = True
        self._t.start()

    def _loop(self):
        while self._running:
            ok, frame = self.cap.read()
            if not ok or frame is None:
                self._frame = None
            else:
                self._frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # небольшая пауза, чтобы не грузить CPU
            import time
            time.sleep(0.03)

    def grab(self):
        with self._lock:
            return self._frame.copy() if self._frame is not None else None

    def close(self):
        self._running = False
        self._t.join(timeout=2)
        self.cap.release()


_CAM = None


def get_camera(dev: int = 0, w: int | None = None, h: int | None = None):
    global _CAM
    if _CAM is None or _CAM.cap is None or not _CAM.cap.isOpened():
        _CAM = Camera(dev=dev, w=w, h=h)
    return _CAM

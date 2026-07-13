import sys
import threading
import time

import cv2

import config


class CameraStream:
    """
    Kamerayı ayrı bir thread'de sürekli okuyarak
    bellekte yalnızca en güncel kareyi tutar.
    """

    def __init__(self):

        if sys.platform == "win32":
            self.camera = cv2.VideoCapture(
                config.CAMERA_INDEX,
                cv2.CAP_DSHOW
            )
        else:
            self.camera = cv2.VideoCapture(config.CAMERA_INDEX)

        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        self.camera.set(cv2.CAP_PROP_FPS, config.TARGET_FPS)

        try:
            self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass

        if not self.camera.isOpened():
            raise RuntimeError(
                f"Kamera açılamadı (index={config.CAMERA_INDEX})"
            )

        actual_fps = self.camera.get(cv2.CAP_PROP_FPS)
        print(f"Camera FPS : {actual_fps}")

        self.resolution = (
            f"{config.FRAME_WIDTH}x{config.FRAME_HEIGHT}"
        )

        self._lock = threading.Lock()

        self.latest_frame = None

        self.running = True

        self.capture_thread = threading.Thread(
            target=self._capture_loop,
            daemon=True,
        )

        self.capture_thread.start()

    def get_frame_data(self):

        with self._lock:
            return self.latest_frame

    def _capture_loop(self):

        while self.running:

            read_start = time.perf_counter()

            # Kamera sadece bu thread tarafından okunuyor.
            success, frame = self.camera.read()

            read_ms = (
                time.perf_counter() - read_start
            ) * 1000

            if not success or frame is None:
                time.sleep(0.001)
                continue

            capture_timestamp_ms = time.time() * 1000
            encode_start = time.perf_counter()

            success, buffer = cv2.imencode(
                ".jpg",
                frame,
                [
                    int(cv2.IMWRITE_JPEG_QUALITY),
                    config.JPEG_QUALITY,
                ],
            )

            encode_ms = (
                time.perf_counter() - encode_start
            ) * 1000

            if not success:
                continue

            frame_data = {
                "jpeg": buffer.tobytes(),
                "timestamp": capture_timestamp_ms,
                "resolution": self.resolution,
                "read_ms": read_ms,
                "encode_ms": encode_ms,
            }

            with self._lock:
                self.latest_frame = frame_data

    def release(self):

        self.running = False

        if self.capture_thread.is_alive():
            self.capture_thread.join(timeout=1)

        if self.camera is not None:
            self.camera.release()
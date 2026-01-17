"""
RTMP Ingest Module
==================

Captures live video from USB webcam and pushes to RTMP ingest endpoint.
"""

import os
import cv2
import signal
import subprocess
from datetime import datetime
from typing import Optional, Tuple
from dataclasses import dataclass
import numpy as np


@dataclass
class IngestConfig:
    """Configuration for RTMP ingest."""
    resolution: Tuple[int, int] = (1280, 720)
    fps: int = 24
    bitrate: str = "2500k"
    device: int = 0  # /dev/video0


class WebcamCapture:
    """
    USB webcam capture using OpenCV.

    Configured for Logitech C920 at 720p.
    """

    def __init__(self, device: int, resolution: Tuple[int, int]):
        self.device = device
        self.resolution = resolution
        self.camera: Optional[cv2.VideoCapture] = None

    def start(self):
        """Initialize webcam capture."""
        self.camera = cv2.VideoCapture(self.device)
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        self.camera.set(cv2.CAP_PROP_FPS, 30)

        if not self.camera.isOpened():
            raise RuntimeError(f"Failed to open camera device {self.device}")

        print(f"[INGEST] Webcam initialized at {self.resolution[0]}x{self.resolution[1]}")

    def read_frame(self) -> Optional[np.ndarray]:
        """Capture a single frame."""
        if self.camera is None:
            return None

        ret, frame = self.camera.read()
        if not ret:
            return None

        return frame

    def stop(self):
        """Release webcam."""
        if self.camera:
            self.camera.release()
            print("[INGEST] Webcam released")


class FFmpegPipeline:
    """
    FFmpeg subprocess for RTMP ingest.

    Encodes frames to H.264 and pushes to ingest endpoint.
    """

    def __init__(self, config: IngestConfig, rtmp_url: str, stream_key: str):
        self.config = config
        self.rtmp_url = rtmp_url
        self.stream_key = stream_key
        self.process: Optional[subprocess.Popen] = None

    def start(self):
        """Start FFmpeg encoding process."""
        width, height = self.config.resolution

        cmd = [
            'ffmpeg',
            '-y',
            '-f', 'rawvideo',
            '-vcodec', 'rawvideo',
            '-pix_fmt', 'bgr24',
            '-s', f'{width}x{height}',
            '-r', str(self.config.fps),
            '-i', '-',
            '-c:v', 'libx264',
            '-preset', 'veryfast',
            '-tune', 'zerolatency',
            '-b:v', self.config.bitrate,
            '-maxrate', self.config.bitrate,
            '-bufsize', '5000k',
            '-pix_fmt', 'yuv420p',
            '-g', str(self.config.fps * 2),
            '-f', 'flv',
            f'{self.rtmp_url}/{self.stream_key}'
        ]

        self.process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        print(f"[INGEST] FFmpeg started, pushing to {self.rtmp_url}")

    def push_frame(self, frame: np.ndarray):
        """Push a single frame to FFmpeg stdin."""
        if self.process and self.process.stdin:
            self.process.stdin.write(frame.tobytes())

    def stop(self):
        """Stop FFmpeg process."""
        if self.process:
            if self.process.stdin:
                self.process.stdin.close()
            self.process.wait()
            print("[INGEST] FFmpeg stopped")


class RTMPIngest:
    """
    Captures webcam and pushes to RTMP ingest endpoint.

    Features:
    - Live webcam capture (Logitech C920)
    - H.264 encoding via FFmpeg
    - Graceful shutdown handling
    """

    def __init__(self, rtmp_url: str, stream_key: str,
                 config: Optional[IngestConfig] = None):
        self.config = config or IngestConfig()
        self.webcam = WebcamCapture(self.config.device, self.config.resolution)
        self.pipeline = FFmpegPipeline(self.config, rtmp_url, stream_key)
        self.running = False
        self.frame_count = 0

    def run(self):
        """Main ingest loop."""
        self.running = True

        def shutdown_handler(sig, frame):
            print("\n[INGEST] Shutdown signal received...")
            self.running = False

        signal.signal(signal.SIGINT, shutdown_handler)
        signal.signal(signal.SIGTERM, shutdown_handler)

        self.webcam.start()
        self.pipeline.start()

        frame_duration = 1.0 / self.config.fps

        print(f"[INGEST] Starting capture at {self.config.fps} FPS")

        try:
            while self.running:
                frame_start = datetime.now().timestamp()

                frame = self.webcam.read_frame()
                if frame is None:
                    continue

                if frame.shape[:2][::-1] != self.config.resolution:
                    frame = cv2.resize(frame, self.config.resolution)

                self.pipeline.push_frame(frame)

                self.frame_count += 1

                if self.frame_count % (self.config.fps * 60) == 0:
                    print(f"[INGEST] Frames pushed: {self.frame_count}")

                elapsed = datetime.now().timestamp() - frame_start
                sleep_time = max(0, frame_duration - elapsed)
                if sleep_time > 0:
                    import time
                    time.sleep(sleep_time)

        finally:
            self.webcam.stop()
            self.pipeline.stop()
            print(f"[INGEST] Total frames: {self.frame_count}")


if __name__ == "__main__":
    import os

    RTMP_URL = os.getenv("RTMP_URL")
    STREAM_KEY = os.getenv("STREAM_KEY")

    config = IngestConfig(
        resolution=(1280, 720),
        fps=24,
        bitrate="2500k",
        device=0,
    )

    ingest = RTMPIngest(
        rtmp_url=RTMP_URL,
        stream_key=STREAM_KEY,
        config=config
    )

    ingest.run()

#!/usr/bin/env python3
"""Optional Logitech/Raspberry Pi camera face-position bridge for MyPet.

Requires: pip install opencv-python
It sends only normalized face position/confidence. The LLM gateway forwards this
to Unity for local, low-latency head tracking; video frames never go to the LLM.
"""

from __future__ import annotations

import argparse
import json
import socket
import time

try:
    import cv2
except ImportError as exc:  # pragma: no cover - dependency guidance
    raise SystemExit("缺少 OpenCV：请运行  python -m pip install opencv-python") from exc


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=27844)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()

    capture = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    capture.set(cv2.CAP_PROP_FPS, 30)
    if not capture.isOpened():
        raise SystemExit(f"无法打开摄像头编号 {args.camera}")

    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    next_send = 0.0
    last = (False, 0.0, 0.0, 0.0)

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                time.sleep(0.05)
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=5,
                                               minSize=(70, 70))
            height, width = gray.shape
            if len(faces):
                x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
                # Camera x is mirrored so moving right feels like moving right in the window.
                nx = -(((x + w * .5) / width) * 2.0 - 1.0)
                ny = -(((y + h * .5) / height) * 2.0 - 1.0)
                confidence = min(1.0, 0.55 + (w * h) / (width * height) * 3.0)
                last = (True, nx, ny, confidence)
                if args.preview:
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (70, 220, 120), 2)
            else:
                last = (False, 0.0, 0.0, 0.0)

            now = time.monotonic()
            if now >= next_send:
                detected, nx, ny, confidence = last
                packet = {
                    "type": "face", "detected": detected,
                    "x": nx, "y": ny, "confidence": confidence,
                }
                udp.sendto(json.dumps(packet).encode("utf-8"), (args.host, args.port))
                next_send = now + 0.1

            if args.preview:
                cv2.imshow("MyPet owner tracking (Q to quit)", frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
    finally:
        capture.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

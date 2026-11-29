#!/usr/bin/env python3
"""Track the owner's head and nearby hands for the MyPet attention system.

The bridge keeps the original face fields for compatibility and appends a hand
target. With a monocular webcam, "near" is estimated from the fraction of the
image occupied by the hand bounding box. Unity gives a nearby hand priority;
otherwise the pet looks back at the owner's head.

Face and hand detection both use MediaPipe Tasks. Short face dropouts are held
briefly and target coordinates are smoothed before they are sent to Unity.

Requires: pip install opencv-python mediapipe
The MyPet gateway must already be listening on UDP 27844.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
from pathlib import Path
from typing import Iterable, Sequence


Box = tuple[float, float, float, float]


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def normalized_box_target(box: Box, width: int, height: int) -> tuple[float, float]:
    """Return box centre as -1..1 coordinates, with positive Y pointing up."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) * .5 / max(1, width)
    cy = (y0 + y1) * .5 / max(1, height)
    return clamp((cx - .5) * 2.0, -1.0, 1.0), clamp(-((cy - .5) * 2.0), -1.0, 1.0)


def box_area_ratio(box: Box, width: int, height: int) -> float:
    x0, y0, x1, y1 = box
    return clamp(max(0.0, x1 - x0) * max(0.0, y1 - y0) /
                 max(1.0, float(width * height)), 0.0, 1.0)


def landmarks_box(landmarks: Iterable[object], width: int, height: int) -> Box:
    xs = [clamp(float(point.x), 0.0, 1.0) * width for point in landmarks]
    ys = [clamp(float(point.y), 0.0, 1.0) * height for point in landmarks]
    return min(xs), min(ys), max(xs), max(ys)


def choose_largest_box(boxes: Sequence[Box], width: int, height: int) -> Box | None:
    if not boxes:
        return None
    return max(boxes, key=lambda box: box_area_ratio(box, width, height))


def smooth_target(previous: tuple[float, float] | None,
                  current: tuple[float, float], alpha: float) -> tuple[float, float]:
    """Exponentially smooth a normalized camera target."""
    if previous is None:
        return current
    amount = clamp(alpha, 0.0, 1.0)
    return (previous[0] + (current[0] - previous[0]) * amount,
            previous[1] + (current[1] - previous[1]) * amount)


def orient_target(target: tuple[float, float], mirror_x: bool) -> tuple[float, float]:
    """Map camera coordinates to the viewer-facing Unity presentation."""
    return (-target[0], target[1]) if mirror_x else target


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MyPet camera head/hand attention bridge")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV camera index")
    parser.add_argument("--host", default="127.0.0.1", help="MyPet gateway host")
    parser.add_argument("--port", type=int, default=27844, help="MyPet gateway sensor port")
    # Brio's 16:9 mode exposes the widest useful presentation frame. The old
    # 640x480 default selected a 4:3 mode which looked visibly cropped.
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=float, default=15.0)
    parser.add_argument("--no-mirror-x", action="store_false", dest="mirror_x",
                        help="disable the default horizontal mirror correction")
    parser.set_defaults(mirror_x=True)
    parser.add_argument("--face-confidence", type=float, default=.5)
    parser.add_argument("--face-model", default=str(
        Path(__file__).resolve().parent.parent / "models" / "blaze_face_short_range.tflite"))
    parser.add_argument("--face-hold-seconds", type=float, default=.35,
                        help="keep the last face target across short detector dropouts")
    parser.add_argument("--face-smoothing", type=float, default=.35,
                        help="EMA blend amount for face target coordinates")
    parser.add_argument("--max-hands", type=int, default=2)
    parser.add_argument("--hand-confidence", type=float, default=.55)
    parser.add_argument("--hand-model", default=str(
        Path(__file__).resolve().parent.parent / "models" / "hand_landmarker.task"))
    parser.add_argument("--hand-near-area", type=float, default=.035,
                        help="enter threshold: hand box area / image area")
    parser.add_argument("--preview", action="store_true")
    return parser.parse_args()


def open_camera(cv2: object, index: int, width: int, height: int, fps: float):
    """Try Windows camera backends in order and return the first usable capture."""
    backends = (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY)
    for backend in backends:
        capture = cv2.VideoCapture(index, backend)
        # MJPG makes 1280x720 available on more Windows webcam drivers without
        # silently falling back to a cropped low-bandwidth mode.
        capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        capture.set(cv2.CAP_PROP_FPS, fps)
        if capture.isOpened():
            return capture
        capture.release()
    return None


def main() -> int:
    args = parse_args()
    os.environ.setdefault("MPLCONFIGDIR", str(
        Path(__file__).resolve().parent.parent / "tmp" / "matplotlib"))
    try:
        import cv2
        import numpy as np
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions
        from mediapipe.tasks.python.vision.core.image import Image, ImageFormat
        from mediapipe.tasks.python.vision.core.vision_task_running_mode import VisionTaskRunningMode
    except ImportError:
        print("Missing camera dependencies. Run: python -m pip install -r tools/requirements-mypet-live.txt",
              file=sys.stderr)
        return 2

    capture = open_camera(cv2, args.camera, args.width, args.height, args.fps)
    if capture is None:
        print(f"Cannot open camera index {args.camera}. Connect/enable the camera and try indexes 0, 1, 2.",
              file=sys.stderr)
        return 3

    face_model_path = Path(args.face_model).resolve()
    if not face_model_path.is_file():
        print(f"Missing MediaPipe face model: {face_model_path}", file=sys.stderr)
        return 4
    model_path = Path(args.hand_model).resolve()
    if not model_path.is_file():
        print(f"Missing MediaPipe hand model: {model_path}", file=sys.stderr)
        return 5
    face_options = vision.FaceDetectorOptions(
        base_options=BaseOptions(model_asset_path=str(face_model_path)),
        running_mode=VisionTaskRunningMode.VIDEO,
        min_detection_confidence=clamp(args.face_confidence, .1, .99),
        min_suppression_threshold=.3,
    )
    faces = vision.FaceDetector.create_from_options(face_options)
    hand_options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=VisionTaskRunningMode.VIDEO,
        num_hands=max(1, args.max_hands),
        min_hand_detection_confidence=clamp(args.hand_confidence, .1, .99),
        min_hand_presence_confidence=clamp(args.hand_confidence, .1, .99),
        min_tracking_confidence=clamp(args.hand_confidence, .1, .99),
    )
    hands = vision.HandLandmarker.create_from_options(hand_options)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    interval = 1.0 / max(1.0, args.fps)
    next_send = 0.0
    hand_near = False
    face_target: tuple[float, float] | None = None
    face_box: Box | None = None
    face_score = 0.0
    last_face_at = float("-inf")
    face_hold_seconds = clamp(args.face_hold_seconds, 0.0, 2.0)
    face_smoothing = clamp(args.face_smoothing, .05, 1.0)
    enter_area = clamp(args.hand_near_area, .005, .5)
    exit_area = enter_area * .68
    print(f"[camera] head + hand tracking camera={args.camera} -> udp://{args.host}:{args.port}")
    print(f"[camera] capture={int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
          f"{int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))} @ "
          f"{capture.get(cv2.CAP_PROP_FPS):.1f} fps")
    print(f"[camera] horizontal mirror correction={'on' if args.mirror_x else 'off'}")
    print(f"[camera] MediaPipe face threshold={clamp(args.face_confidence, .1, .99):.2f} "
          f"hold={face_hold_seconds:.2f}s smoothing={face_smoothing:.2f}")
    print(f"[camera] nearby hand area threshold={enter_area:.3f} (exit={exit_area:.3f})")
    print("[camera] preview: press Q to exit" if args.preview else "[camera] Ctrl+C to exit")

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                time.sleep(.05)
                continue
            now = time.monotonic()
            if now < next_send:
                if args.preview:
                    cv2.imshow("MyPet head + hand tracking", frame)
                    if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
                        break
                continue
            next_send = now + interval
            height, width = frame.shape[:2]

            packet = {
                "type": "camera",
                "detected": False, "x": 0.0, "y": 0.0, "confidence": 0.0,
                "hand_detected": False, "hand_near": False,
                "hand_x": 0.0, "hand_y": 0.0,
                "hand_confidence": 0.0, "hand_area": 0.0,
            }
            rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            media_image = Image(image_format=ImageFormat.SRGB, data=rgb)
            timestamp_ms = int(now * 1000)

            face_result = faces.detect_for_video(media_image, timestamp_ms)
            current_face_box: Box | None = None
            current_face_score = 0.0
            if face_result.detections:
                detection = max(
                    face_result.detections,
                    key=lambda item: item.bounding_box.width * item.bounding_box.height,
                )
                bounds = detection.bounding_box
                current_face_box = (
                    float(bounds.origin_x), float(bounds.origin_y),
                    float(bounds.origin_x + bounds.width),
                    float(bounds.origin_y + bounds.height),
                )
                if detection.categories:
                    current_face_score = float(detection.categories[0].score)
                raw_target = orient_target(
                    normalized_box_target(current_face_box, width, height), args.mirror_x)
                face_target = smooth_target(face_target, raw_target, face_smoothing)
                face_box = current_face_box
                face_score = current_face_score
                last_face_at = now
                packet.update(detected=True, x=face_target[0], y=face_target[1],
                              confidence=face_score)
                if args.preview:
                    x0, y0, x1, y1 = (int(v) for v in current_face_box)
                    cv2.rectangle(frame, (x0, y0), (x1, y1), (60, 220, 120), 2)
                    cv2.putText(frame, f"HEAD {face_score:.2f}", (x0, max(20, y0 - 8)),
                                cv2.FONT_HERSHEY_SIMPLEX, .55, (60, 220, 120), 2)
            elif face_target is not None and now - last_face_at <= face_hold_seconds:
                age_ratio = (now - last_face_at) / max(.001, face_hold_seconds)
                held_confidence = face_score * (1.0 - .3 * clamp(age_ratio, 0.0, 1.0))
                packet.update(detected=True, x=face_target[0], y=face_target[1],
                              confidence=held_confidence)
                if args.preview and face_box is not None:
                    x0, y0, x1, y1 = (int(v) for v in face_box)
                    cv2.rectangle(frame, (x0, y0), (x1, y1), (60, 180, 240), 2)
                    cv2.putText(frame, "HEAD HOLD", (x0, max(20, y0 - 8)),
                                cv2.FONT_HERSHEY_SIMPLEX, .55, (60, 180, 240), 2)
            else:
                face_target = None
                face_box = None
                face_score = 0.0

            result = hands.detect_for_video(media_image, timestamp_ms)
            detected_boxes: list[Box] = []
            hand_scores: list[float] = []
            if result.hand_landmarks:
                for index, hand_landmarks in enumerate(result.hand_landmarks):
                    detected_boxes.append(landmarks_box(hand_landmarks, width, height))
                    score = .86
                    if index < len(result.handedness) and result.handedness[index]:
                        score = float(result.handedness[index][0].score)
                    hand_scores.append(score)
                    if args.preview:
                        for point in hand_landmarks:
                            cv2.circle(frame, (int(point.x * width), int(point.y * height)),
                                       2, (50, 190, 240), -1)
            hand_box = choose_largest_box(detected_boxes, width, height)
            if hand_box is not None:
                selected_index = detected_boxes.index(hand_box)
                area = box_area_ratio(hand_box, width, height)
                hand_near = area >= (exit_area if hand_near else enter_area)
                hx, hy = orient_target(normalized_box_target(hand_box, width, height), args.mirror_x)
                packet.update(hand_detected=True, hand_near=hand_near,
                              hand_x=hx, hand_y=hy,
                              hand_confidence=hand_scores[selected_index],
                              hand_area=area)
                if args.preview:
                    x0, y0, x1, y1 = (int(v) for v in hand_box)
                    colour = (40, 80, 255) if hand_near else (50, 190, 240)
                    cv2.rectangle(frame, (x0, y0), (x1, y1), colour, 2)
                    cv2.putText(frame, f"HAND {'NEAR' if hand_near else 'FAR'} {area:.3f}",
                                (x0, max(20, y0 - 8)), cv2.FONT_HERSHEY_SIMPLEX,
                                .5, colour, 2)
            else:
                hand_near = False

            udp.sendto(json.dumps(packet, separators=(",", ":")).encode("utf-8"),
                       (args.host, args.port))
            if args.preview:
                active = "HAND" if packet["hand_near"] else ("HEAD" if packet["detected"] else "NONE")
                cv2.putText(frame, f"PET TARGET: {active}", (14, 28),
                            cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2)
                cv2.imshow("MyPet head + hand tracking", frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        faces.close()
        hands.close()
        capture.release()
        udp.close()
        if args.preview:
            cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

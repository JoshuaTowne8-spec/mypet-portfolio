#!/usr/bin/env python3
"""Inspect or record the ESP32-S3 INMP441 PCM stream without cloud APIs."""

from __future__ import annotations

import argparse
import math
import socket
import sys
import time
import wave
from array import array
from pathlib import Path

from mypet_audio_protocol import CHANNELS, SAMPLE_RATE, decode_audio_packet


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Monitor MyPet INMP441 UDP PCM")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=27845)
    parser.add_argument("--seconds", type=float, default=0,
                        help="Stop after this many seconds; 0 runs until Ctrl+C")
    parser.add_argument("--record", default="",
                        help="Optional output WAV path")
    return parser.parse_args()


def pcm_rms(pcm: bytes) -> float:
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        return 0.0
    mean = sum(samples) / len(samples)
    variance = sum((sample - mean) ** 2 for sample in samples) / len(samples)
    return math.sqrt(variance) / 32768.0


def main() -> None:
    args = parse_args()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.host, args.port))
    sock.settimeout(.5)
    wav = None
    if args.record:
        path = Path(args.record)
        path.parent.mkdir(parents=True, exist_ok=True)
        wav = wave.open(str(path), "wb")
        wav.setnchannels(CHANNELS)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
    print(f"[audio-monitor] listening udp://{args.host}:{args.port}")
    started = time.monotonic()
    report_at = started + 1
    packets = samples = lost = 0
    rms_sum = peak_rms = 0.0
    last_sequence: dict[str, int] = {}
    try:
        while not args.seconds or time.monotonic() - started < args.seconds:
            try:
                raw, sender = sock.recvfrom(2048)
            except socket.timeout:
                if time.monotonic() >= report_at:
                    print("[audio-monitor] no PCM packets received")
                    report_at = time.monotonic() + 1
                continue
            try:
                packet = decode_audio_packet(raw)
            except ValueError as exc:
                print(f"[audio-monitor] invalid packet: {exc}")
                continue
            previous = last_sequence.get(sender[0])
            if previous is not None:
                delta = (packet.sequence - previous) & 0xFFFFFFFF
                if 1 < delta < 0x7FFFFFFF:
                    lost += delta - 1
            last_sequence[sender[0]] = packet.sequence
            value = pcm_rms(packet.pcm)
            packets += 1
            samples += packet.sample_count
            rms_sum += value
            peak_rms = max(peak_rms, value)
            if wav:
                wav.writeframesraw(packet.pcm)
            now = time.monotonic()
            if now >= report_at:
                average = rms_sum / max(1, packets)
                print(
                    f"[audio-monitor] packets={packets}/s lost={lost} "
                    f"samples={samples} rms_avg={average:.5f} rms_peak={peak_rms:.5f}"
                )
                packets = samples = lost = 0
                rms_sum = peak_rms = 0.0
                report_at = now + 1
    except KeyboardInterrupt:
        print("\n[audio-monitor] stopped")
    finally:
        sock.close()
        if wav:
            wav.close()
            print(f"[audio-monitor] saved {args.record}")


if __name__ == "__main__":
    main()

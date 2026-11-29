"""Binary UDP protocol used by the ESP32-S3 INMP441 audio stream."""

from __future__ import annotations

import struct
from dataclasses import dataclass


MAGIC = b"MP16"
HEADER = struct.Struct("<4sIIHH")
SAMPLE_RATE = 16_000
BITS_PER_SAMPLE = 16
CHANNELS = 1


@dataclass(frozen=True)
class AudioPacket:
    sequence: int
    timestamp_ms: int
    sample_rate: int
    sample_count: int
    pcm: bytes


def decode_audio_packet(data: bytes) -> AudioPacket:
    """Validate and decode one little-endian mono PCM16 UDP packet."""
    if len(data) < HEADER.size:
        raise ValueError("audio packet is shorter than its header")
    magic, sequence, timestamp_ms, sample_rate, sample_count = HEADER.unpack_from(data)
    if magic != MAGIC:
        raise ValueError("audio packet has an unknown magic value")
    if sample_rate != SAMPLE_RATE:
        raise ValueError(f"unsupported sample rate: {sample_rate}")
    expected_bytes = sample_count * (BITS_PER_SAMPLE // 8) * CHANNELS
    pcm = data[HEADER.size:]
    if len(pcm) != expected_bytes:
        raise ValueError(
            f"audio payload length mismatch: expected {expected_bytes}, got {len(pcm)}"
        )
    return AudioPacket(sequence, timestamp_ms, sample_rate, sample_count, pcm)

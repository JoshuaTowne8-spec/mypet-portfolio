#!/usr/bin/env python3
"""MyPet sensor aggregation and constrained LLM behavior gateway.

Facts arrive from ESP32/camera over UDP 27844. Low-latency facts are forwarded to
Unity 27842. Meaningful events are converted to one allow-listed action plan and
sent to Unity 27843. With no API key the same pipeline uses a deterministic policy,
so the demo remains testable and safe offline.
"""

from __future__ import annotations

import argparse
import json
import queue
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from mypet_audio_protocol import SAMPLE_RATE, decode_audio_packet
from mypet_qwen_asr import QwenStreamingAsr


ACTIONS = (
    "no_op", "natural_stand", "lie_down", "sleep", "walk", "run", "jump",
    "name_response", "direction_attention", "turn_left", "turn_right",
    "approach_listening", "welcome_home", "quiet_companion", "tired_sleep",
    "peek_checkin", "special_moment", "eat", "drink", "wake", "stop",
    "sit_observe", "sit_relaxed", "lie_awake", "side_rest", "lie_to_sit",
    "sit_to_sleep", "sleep_to_lie", "look_left", "look_right", "look_up",
    "look_down", "look_left_up", "look_left_down", "look_right_up",
    "look_right_down", "look_neutral", "walk_back", "slow_curve_left",
    "slow_curve_right", "walk_curve_left", "walk_curve_right", "trot_left",
    "trot_right", "run_left", "run_right", "sneak_left", "sneak_right",
    "sprint", "sprint_left", "sprint_right", "moving_turn_left",
    "moving_turn_right", "jump_up", "jump_down", "running_jump",
    "trotting_jump", "long_jump", "eat_alternate", "stand_eat_one",
    "stand_eat_two", "stand_drink", "urinate",
)


@dataclass
class SensorState:
    seq: int = 0
    ts_ms: int = 0
    distance_m: float = 3.0
    touch: bool = False
    touch_strength: float = 0.0
    touch_mask: int = 0
    audio_rms: float = 0.0
    name_detected: bool = False
    transcript: str = ""
    face_detected: bool = False
    face_x: float = 0.0
    face_y: float = 0.0
    face_confidence: float = 0.0
    gesture: str = "none"
    last_update_s: float = field(default_factory=time.time)


DEFAULT_PERSONALITY = {
    "name": "皮蛋",
    "traits": {
        "sociability": 0.72,
        "energy": 0.58,
        "curiosity": 0.76,
        "caution": 0.32,
        "affection": 0.70,
    },
    "style": "自然、温和、不过度兴奋；先观察再靠近；用户安静时减少打扰。",
    "additional_system_prompt": "",
}


class Gateway:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.state = SensorState()
        self.previous = SensorState()
        self.personality = self._load_personality(Path(args.personality))
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.action_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.audio_sock: socket.socket | None = None
        self.asr: QwenStreamingAsr | None = None
        self.audio_last_sequence: dict[str, int] = {}
        self.audio_packets = 0
        self.audio_dropped_packets = 0
        self.last_decision_at = 0.0
        self.last_touch_at = -100.0
        self.last_presence_at = -100.0
        self.sequence = 0
        self.runtime_context = {}
        self.runtime_context_at = 0.0
        self.last_seen = {}
        self.last_events = {}
        self.audio_baseline = 0.0
        self.generation = 0
        self.decision_lock = threading.RLock()
        self.cloud_jobs = queue.Queue(maxsize=16)
        self.worker = threading.Thread(target=self._cloud_worker, daemon=True)
        self.worker.start()
        self.provider = os.environ.get("MYPET_LLM_PROVIDER", args.provider).strip().lower()
        if self.provider not in {"qwen", "openai"}:
            raise ValueError("MYPET_LLM_PROVIDER must be 'qwen' or 'openai'")

        provider_key_name = "DASHSCOPE_API_KEY" if self.provider == "qwen" else "OPENAI_API_KEY"
        self.api_key = (
            os.environ.get(provider_key_name, "").strip()
            or os.environ.get("MYPET_LLM_API_KEY", "").strip()
        )
        default_model = "qwen3.7-flash" if self.provider == "qwen" else "gpt-6.2-sol"
        self.model = (
            os.environ.get("MYPET_LLM_MODEL", "").strip()
            or args.model.strip()
            or default_model
        )
        default_base_url = (
            "https://dashscope.aliyuncs.com/compatible-mode/v1"
            if self.provider == "qwen"
            else "https://api.openai.com/v1"
        )
        self.base_url = (
            os.environ.get("MYPET_LLM_BASE_URL", "").strip()
            or args.base_url.strip()
            or default_base_url
        ).rstrip("/")

    @staticmethod
    def _load_personality(path: Path) -> dict[str, Any]:
        if not path.exists():
            return DEFAULT_PERSONALITY.copy()
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            merged = DEFAULT_PERSONALITY.copy()
            merged.update(loaded)
            merged["traits"] = {**DEFAULT_PERSONALITY["traits"], **loaded.get("traits", {})}
            return merged
        except (OSError, ValueError) as exc:
            print(f"[gateway] personality config invalid, using defaults: {exc}")
            return DEFAULT_PERSONALITY.copy()

    def run(self) -> None:
        self.sock.bind((self.args.listen_host, self.args.sensor_port))
        self.sock.settimeout(0.5)
        self._start_live_asr()
        if self.api_key and not self.args.no_api:
            label = "阿里云百炼 OpenAI 兼容 API" if self.provider == "qwen" else "OpenAI Responses API"
            mode = f"{label} ({self.model})"
        else:
            mode = "offline rules"
        print(f"[gateway] sensor input udp://{self.args.listen_host}:{self.args.sensor_port}")
        print(f"[gateway] Unity sensors -> 127.0.0.1:{self.args.unity_sensor_port}")
        print(f"[gateway] Unity actions -> 127.0.0.1:{self.args.unity_action_port}")
        print(f"[gateway] decision mode: {mode}")

        if self.args.demo:
            threading.Thread(target=self._demo_sequence, daemon=True).start()

        while True:
            try:
                raw, sender = self.sock.recvfrom(16384)
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[gateway] stopped")
                if self.asr:
                    self.asr.stop()
                if self.audio_sock:
                    self.audio_sock.close()
                return
            try:
                packet = json.loads(raw.decode("utf-8"))
                if not isinstance(packet, dict):
                    raise ValueError("packet must be a JSON object")
                self._handle_packet(packet, sender)
            except (UnicodeDecodeError, ValueError, TypeError) as exc:
                print(f"[gateway] ignored malformed packet from {sender}: {exc}")

    def _start_live_asr(self) -> None:
        if not self.args.enable_asr:
            return
        if self.provider != "qwen":
            raise RuntimeError("Live INMP441 ASR currently requires --provider qwen")
        if self.args.no_api or not self.api_key:
            raise RuntimeError("Live ASR requires DASHSCOPE_API_KEY and API mode")
        base_url = (
            self.args.asr_base_url.strip()
            or os.environ.get("DASHSCOPE_BASE_URL", "").strip()
            or self.base_url
        )
        hotwords = tuple(
            item.strip() for item in self.args.asr_hotwords.split(",") if item.strip()
        )
        self.asr = QwenStreamingAsr(
            api_key=self.api_key,
            base_url=base_url,
            model=self.args.asr_model,
            sample_rate=SAMPLE_RATE,
            hotwords=hotwords,
            max_sentence_silence_ms=self.args.asr_max_sentence_silence_ms,
            speech_noise_threshold=self.args.asr_speech_noise_threshold,
            on_final_transcript=self._submit_final_transcript,
            on_partial_transcript=self._show_partial_transcript
            if self.args.asr_log_partials else None,
        )
        self.asr.start()
        self.audio_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.audio_sock.bind((self.args.listen_host, self.args.audio_port))
        self.audio_sock.settimeout(.5)
        threading.Thread(
            target=self._audio_receive_loop,
            daemon=True,
            name="MyPet INMP441 UDP",
        ).start()
        print(
            f"[gateway] INMP441 PCM16 input udp://{self.args.listen_host}:"
            f"{self.args.audio_port} -> ASR {self.args.asr_model}"
        )

    def _audio_receive_loop(self) -> None:
        assert self.audio_sock is not None
        while self.asr is not None:
            try:
                raw, sender = self.audio_sock.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                return
            try:
                packet = decode_audio_packet(raw)
            except ValueError as exc:
                if self.audio_dropped_packets < 5:
                    print(f"[audio] ignored packet from {sender}: {exc}")
                self.audio_dropped_packets += 1
                continue
            sender_key = sender[0]
            previous = self.audio_last_sequence.get(sender_key)
            if previous is not None:
                delta = (packet.sequence - previous) & 0xFFFFFFFF
                if delta == 0 or delta > 0x7FFFFFFF:
                    self.audio_dropped_packets += 1
                    continue
                if delta > 1:
                    self.audio_dropped_packets += delta - 1
            self.audio_last_sequence[sender_key] = packet.sequence
            self.audio_packets += 1
            self.asr.push_audio(packet.pcm)

    def _submit_final_transcript(self, transcript: str) -> None:
        packet = {
            "type": "speech",
            "transcript": transcript,
            "sentence_end": True,
            "level": max(.55, self.state.audio_rms),
            "source": "qwen-asr",
        }
        data = json.dumps(packet, ensure_ascii=False).encode("utf-8")
        # Re-enter the normal UDP aggregation path so ASR and hardware state
        # changes are serialized by the gateway's main thread.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as local_sock:
            local_sock.sendto(data, ("127.0.0.1", self.args.sensor_port))

    @staticmethod
    def _show_partial_transcript(transcript: str) -> None:
        print(f"[asr] partial: {transcript}")

    def _handle_packet(self, packet: dict[str, Any], sender: tuple[str, int]) -> None:
        packet_type = str(packet.get("type", "sensor_frame")).lower()
        if packet_type == "runtime_context":
            if sender[0] == "127.0.0.1" and isinstance(packet.get("context"), dict):
                self.runtime_context = packet["context"]
                self.runtime_context_at = time.time()
            return
        self._expire_inputs()
        self.previous = SensorState(**asdict(self.state))
        channels = {"sensor_frame": ("tof", "touch", "mic", "face", "gesture"),
                    "microphone": ("mic",), "speech": ("mic",),
                    "camera": ("face",)}.get(packet_type, (packet_type,))
        for channel in channels:
            self.last_seen[channel] = time.time()
        if packet_type == "sensor_frame":
            self._apply_frame(packet)
            self._forward_frame_to_unity()
        elif packet_type in {"tof", "touch", "mic", "microphone", "speech", "face", "camera", "leave"}:
            self._apply_single(packet)
            self._send_udp(packet, self.args.unity_sensor_port)
        else:
            print(f"[gateway] ignored unknown sensor packet type: {packet_type}")
            return

        events = self._derive_events()
        if events:
            with self.decision_lock:
                self.generation += 1
                if "gesture_stop" in events:
                    events = ["gesture_stop"]
                elif "voice_command" in events or "name_called" in events or "gesture_beckon" in events:
                    events = [e for e in events if e not in {"owner_approached", "owner_returned"}]
                # One sensor frame produces one current intent. Replaying every
                # simultaneous edge would turn a live interaction into a queue.
                self._decide_and_send(events[0], sender[0])

    def _apply_frame(self, packet: dict[str, Any]) -> None:
        self.state.seq = int(packet.get("seq", self.state.seq))
        self.state.ts_ms = int(packet.get("ts_ms", self.state.ts_ms))
        self.state.distance_m = self._clamp(float(packet.get("distance_m", self.state.distance_m)), 0.05, 8.0)
        self.state.touch = bool(packet.get("touch", False))
        self.state.touch_strength = self._clamp(float(packet.get("touch_strength", int(self.state.touch))), 0.0, 1.0)
        self.state.touch_mask = int(packet.get("touch_mask", 0))
        self.state.audio_rms = self._clamp(float(packet.get("audio_rms", 0.0)), 0.0, 1.0)
        self.state.transcript = str(packet.get("transcript", "")).strip()
        self.state.name_detected = bool(packet.get("name_detected", False)) or self._contains_pet_name(
            self.state.transcript
        )
        self.state.face_detected = bool(packet.get("face_detected", self.state.face_detected))
        self.state.face_x = self._clamp(float(packet.get("face_x", self.state.face_x)), -1.0, 1.0)
        self.state.face_y = self._clamp(float(packet.get("face_y", self.state.face_y)), -1.0, 1.0)
        self.state.face_confidence = self._clamp(float(packet.get("face_confidence", self.state.face_confidence)), 0.0, 1.0)
        self.state.gesture = str(packet.get("gesture", "none"))[:32].lower()
        self.state.last_update_s = time.time()

    def _apply_single(self, packet: dict[str, Any]) -> None:
        packet_type = str(packet.get("type", "")).lower()
        if packet_type == "tof":
            self.state.distance_m = self._clamp(float(packet.get("distance", 3.0)), 0.05, 8.0)
        elif packet_type == "touch":
            self.state.touch = float(packet.get("strength", 1.0)) > 0
            self.state.touch_strength = self._clamp(float(packet.get("strength", 1.0)), 0.0, 1.0)
        elif packet_type in {"mic", "microphone"}:
            self.state.audio_rms = self._clamp(float(packet.get("level", 0.0)), 0.0, 1.0)
            self.state.transcript = str(packet.get("transcript", "")).strip()
            self.state.name_detected = bool(packet.get("nameDetected", False)) or self._contains_pet_name(
                self.state.transcript
            )
        elif packet_type == "speech":
            self.state.transcript = str(packet.get("transcript", packet.get("text", ""))).strip()
            self.state.name_detected = self._contains_pet_name(self.state.transcript)
            self.state.audio_rms = self._clamp(float(packet.get("level", .55)), 0.0, 1.0)
        elif packet_type in {"face", "camera"}:
            self.state.face_detected = bool(packet.get("detected", False))
            self.state.face_x = self._clamp(float(packet.get("x", 0.0)), -1.0, 1.0)
            self.state.face_y = self._clamp(float(packet.get("y", 0.0)), -1.0, 1.0)
            self.state.face_confidence = self._clamp(float(packet.get("confidence", 0.0)), 0.0, 1.0)
        elif packet_type == "leave":
            self.state.distance_m = 5.0
            self.state.face_detected = False
            self.state.face_confidence = 0.0
        self.state.last_update_s = time.time()

    def _forward_frame_to_unity(self) -> None:
        # Unity receives one coherent frame so debounce, hold, release, distance
        # transitions, and packet sequence checks all use the same timestamp.
        self._send_udp({"type": "sensor_frame", **asdict(self.state)},
                       self.args.unity_sensor_port)

    def _expire_inputs(self) -> None:
        now = time.time()
        stale = lambda key, ttl: now - self.last_seen.get(key, 0) > ttl
        if stale("mic", 1.2):
            self.state.audio_rms = 0.0
            self.state.name_detected = False
        if stale("touch", 1.4):
            self.state.touch = False
            self.state.touch_strength = 0.0
        if stale("face", 2.4):
            self.state.face_detected = False
            self.state.face_confidence = 0.0
        if stale("tof", 1.5):
            self.state.distance_m = 8.0
        if stale("gesture", 1.2):
            self.state.gesture = "none"

    @staticmethod
    def _priority(event: str) -> int:
        if event == "gesture_stop": return 0
        if event in {"gesture_point_left", "gesture_point_right"}: return 1
        if event in {"voice_command", "name_called", "gesture_beckon", "gesture_wave", "sudden_sound"}: return 2
        if event in {"touch", "double_touch"}: return 3
        return 4

    def _derive_events(self) -> list[str]:
        now = time.time()
        events = []
        # Collect all edges before arbitration: a touch must not hide stop/name/leave.
        if self.state.gesture != "none" and self.state.gesture != self.previous.gesture:
            events.append("gesture_" + self.state.gesture)
        if self.state.transcript and self.state.transcript != self.previous.transcript:
            events.append("voice_command")
        elif self.state.name_detected and not self.previous.name_detected:
            events.append("name_called")
        if self.state.touch and not self.previous.touch:
            profile = self.runtime_context.get("profile", {}) if now - self.runtime_context_at < 2 else {}
            window = self._clamp(float(profile.get("doubleTouchSeconds", .55)), .2, .7)
            events.append("double_touch" if now - self.last_touch_at <= window else "touch")
            self.last_touch_at = now
        # Require both a high absolute level and a clear rise above recent room
        # noise. This prevents fans and electrical noise from repeatedly firing.
        if self.state.audio_rms < self.args.sudden_sound_threshold:
            self.audio_baseline = self.audio_baseline * .96 + self.state.audio_rms * .04
        loud_gate = max(self.args.sudden_sound_threshold,
                        self.audio_baseline + self.args.sudden_sound_margin)
        if (self.state.audio_rms >= loud_gate and self.previous.audio_rms < loud_gate
                and not self.state.name_detected):
            events.append("sudden_sound")
        present = (self.state.face_detected and self.state.face_confidence >= .55) or self.state.distance_m < 1.6
        was_present = (self.previous.face_detected and self.previous.face_confidence >= .55) or self.previous.distance_m < 1.6
        if present and not was_present:
            events.append("owner_returned" if now - self.last_presence_at > 12 else "owner_approached")
        if not present and was_present and self.state.distance_m > 2.2:
            self.last_presence_at = now
            events.append("owner_left")
        return sorted(events, key=self._priority)

    def _decide_and_send(self, event: str, source: str) -> None:
        now = time.time()
        priority = self._priority(event)
        # Per-event debounce; stop always bypasses it and invalidates older cloud jobs.
        cooldown = (self.args.sudden_sound_cooldown if event == "sudden_sound"
                    else self.args.minimum_decision_interval)
        if priority != 0 and now - self.last_events.get(event, -100) < cooldown:
            return
        self.last_events[event] = now
        context = {
            "event": event, "source": source,
            "local_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sensor_state": asdict(self.state), "personality": self.personality,
            "runtime": self.runtime_context if now - self.runtime_context_at < 2 else {},
            "available_actions": ACTIONS,
        }
        # Direct requests and tactile feedback have deterministic low latency.
        # Only contextual interpretation may wait on the model, on a separate worker.
        cloud_voice_command = event == "voice_command" and self.api_key and not self.args.no_api
        if (priority <= 3 and not cloud_voice_command) or not self.api_key or self.args.no_api:
            self._send_event_plan(self._local_policy(event), event, now)
        else:
            try:
                # Only the latest contextual request is useful. A running cloud
                # call is invalidated by generation; queued older calls are dropped.
                while True:
                    self.cloud_jobs.get_nowait()
                    self.cloud_jobs.task_done()
            except queue.Empty:
                pass
            try:
                self.cloud_jobs.put_nowait((self.generation, event, now, context))
            except queue.Full:
                self._send_event_plan(self._local_policy(event), event, now)

    def _send_event_plan(self, plan: dict[str, Any], event: str, occurred: float) -> None:
        plan = self._validate_plan(plan)
        plan.update(eventName=event, priority=self._priority(event), occurredAt=occurred,
                    validSeconds=4.0, confidence=1.0)
        self._send_udp(plan, self.args.unity_action_port)
        print(f"[gateway] event={event} -> action={plan['action']} reason={plan['reason']}")

    def _cloud_worker(self) -> None:
        while True:
            generation, event, occurred, context = self.cloud_jobs.get()
            try:
                if generation != self.generation or time.time() - occurred >= 4:
                    continue
                try:
                    plan = self._call_cloud_api(context)
                except Exception as exc:
                    print(f"[gateway] API failed, using local fallback: {exc}")
                    plan = self._local_policy(event)
                with self.decision_lock:
                    if generation == self.generation and time.time() - occurred < 4:
                        self._send_event_plan(plan, event, occurred)
            except (ValueError, TypeError, KeyError) as exc:
                print(f"[gateway] invalid cloud plan: {exc}")
            finally:
                self.cloud_jobs.task_done()

    def _local_policy(self, event: str) -> dict[str, Any]:
        mapping = {
            "touch": "quiet_companion",
            "double_touch": "jump",
            "name_called": "name_response",
            "sudden_sound": "direction_attention",
            "owner_approached": "approach_listening",
            "owner_returned": "welcome_home",
            "owner_left": "peek_checkin",
            "gesture_wave": "name_response",
            "gesture_beckon": "approach_listening",
            "gesture_stop": "stop",
            "gesture_point_left": "turn_left",
            "gesture_point_right": "turn_right",
        }
        action = mapping.get(event, "no_op")
        if event == "voice_command":
            transcript = self.state.transcript.replace(" ", "")
            if any(word in transcript for word in ("停", "别动", "不要")):
                action = "stop"
            elif any(word in transcript for word in ("过来", "来这里", "靠近")):
                action = "approach_listening"
            elif any(word in transcript for word in ("尿尿", "上厕所", "排泄")):
                action = "urinate"
            elif any(word in transcript for word in ("坐下", "坐好", "坐着")):
                action = "sit_observe"
            elif any(word in transcript for word in ("趴下", "趴着")):
                action = "lie_awake"
            elif any(word in transcript for word in ("睡觉", "休息")):
                action = "tired_sleep"
            elif any(word in transcript for word in ("后退", "退后")):
                action = "walk_back"
            elif any(word in transcript for word in ("抬头", "看上面")):
                action = "look_up"
            elif any(word in transcript for word in ("低头", "看下面")):
                action = "look_down"
            elif "吃" in transcript:
                action = "eat"
            elif "喝" in transcript:
                action = "drink"
            elif any(word in transcript for word in ("跳上", "跳高")):
                action = "jump_up"
            elif any(word in transcript for word in ("跳下", "下来")):
                action = "jump_down"
            elif any(word in transcript for word in ("远跳", "大跳")):
                action = "long_jump"
            elif "跳" in transcript:
                action = "jump"
            elif any(word in transcript for word in ("冲刺", "快跑")):
                action = "sprint"
            elif self._contains_pet_name(transcript):
                action = "name_response"
            else:
                action = "direction_attention"
        return {
            "action": action,
            "reason": (
                f"离线语音规则根据“{self.state.transcript[:40]}”选择"
                if event == "voice_command" else f"离线规则根据 {event} 选择"
            ),
            "intensity": 0.65,
            "cooldownMs": 1800,
        }

    @staticmethod
    def _action_plan_schema() -> dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "required": ["action", "reason", "intensity", "cooldownMs"],
            "properties": {
                "action": {"type": "string", "enum": list(ACTIONS)},
                "reason": {"type": "string", "maxLength": 120},
                "intensity": {"type": "number", "minimum": 0, "maximum": 1},
                "cooldownMs": {"type": "integer", "minimum": 750, "maximum": 15000},
            },
        }

    def _system_prompt(self) -> str:
        return (
            "你是数字宠物的高层行为规划器。只根据已经汇总的事实与性格选择一个动作；"
            "不要编造传感器事实，不要输出骨骼、坐标、代码或未列出的动作。"
            "优先保持动作连续、不过度响应；低置信度时选择 no_op。"
            "移动、转身和头部追踪由 Unity 安全控制器完成。"
            "只输出 JSON 对象，包含 action、reason、intensity、cooldownMs；"
            "action 必须是 available_actions 中的一项，intensity 为 0 到 1，"
            "cooldownMs 为 750 到 15000。不要输出 Markdown。"
            + str(self.personality.get("additional_system_prompt", ""))
        )

    def _call_cloud_api(self, context: dict[str, Any]) -> dict[str, Any]:
        if self.provider == "qwen":
            return self._call_qwen_chat_api(context)
        return self._call_openai_responses_api(context)

    def _call_qwen_chat_api(self, context: dict[str, Any]) -> dict[str, Any]:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {
                    "role": "user",
                    "content": json.dumps(context, ensure_ascii=False, separators=(",", ":")),
                },
            ],
            # qwen-turbo supports JSON object mode, but not JSON Schema mode.
            # The local allow-list remains authoritative even for valid JSON.
            "response_format": {"type": "json_object"},
            "enable_thinking": False,
            "temperature": 0.2,
            "max_tokens": 180,
        }
        payload = self._post_json(self.base_url + "/chat/completions", body)
        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Qwen Chat API returned no message content") from exc
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Qwen Chat API returned empty message content")
        plan = json.loads(content)
        if not isinstance(plan, dict):
            raise ValueError("Qwen returned JSON that is not an action plan object")
        action = plan.get("action")
        if not isinstance(action, str) or action.lower() not in ACTIONS:
            raise ValueError("Qwen returned an action outside the local allow-list")
        return plan

    def _call_openai_responses_api(self, context: dict[str, Any]) -> dict[str, Any]:
        schema = self._action_plan_schema()
        body = {
            "model": self.model,
            "instructions": self._system_prompt(),
            "input": json.dumps(context, ensure_ascii=False, separators=(",", ":")),
            "text": {"format": {
                "type": "json_schema", "name": "pet_action_plan",
                "strict": True, "schema": schema,
            }},
        }
        payload = self._post_json(self.base_url + "/responses", body)
        text = self._extract_output_text(payload)
        if not text:
            raise RuntimeError("Responses API returned no output text")
        return json.loads(text)

    def _post_json(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self.api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.args.api_timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
        return payload

    @staticmethod
    def _extract_output_text(payload: dict[str, Any]) -> str:
        for item in payload.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text" and isinstance(content.get("text"), str):
                    return content["text"]
        return ""

    def _validate_plan(self, plan: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(plan, dict):
            raise ValueError("Action plan must be a JSON object")
        action = str(plan.get("action", "no_op")).lower()
        if action not in ACTIONS:
            action = "no_op"
        try:
            intensity = self._clamp(float(plan.get("intensity", 0.5)), 0.0, 1.0)
            cooldown_ms = int(self._clamp(float(plan.get("cooldownMs", 1500)), 750, 15000))
        except (TypeError, ValueError):
            intensity, cooldown_ms = 0.5, 1500
        self.sequence += 1
        return {
            "type": "action_plan",
            "requestId": f"gw-{int(time.time() * 1000)}-{self.sequence}-{uuid.uuid4().hex[:6]}",
            "action": action,
            "reason": str(plan.get("reason", "无可靠动作决定"))[:120],
            "intensity": intensity,
            "cooldownMs": cooldown_ms,
            "hasOwnerTarget": True,
            "ownerDetected": self.state.face_detected,
            "faceX": self.state.face_x,
            "faceY": self.state.face_y,
            "faceConfidence": self.state.face_confidence,
        }

    def _send_udp(self, packet: dict[str, Any], port: int) -> None:
        data = json.dumps(packet, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.action_sock.sendto(data, ("127.0.0.1", port))

    def _demo_sequence(self) -> None:
        frames = [
            (1.0, {"distance_m": 3.5, "face_detected": False}),
            (2.5, {"distance_m": 0.9, "face_detected": True, "face_confidence": .96, "face_x": -.25}),
            (3.0, {"distance_m": 0.8, "face_detected": True, "face_confidence": .97,
                   "face_x": .2, "name_detected": True, "audio_rms": .58}),
            (3.0, {"distance_m": 0.7, "face_detected": True, "face_confidence": .97,
                   "touch": True, "touch_strength": .9}),
            (.3, {"distance_m": 0.7, "face_detected": True, "face_confidence": .97, "touch": False}),
            (3.0, {"distance_m": 3.8, "face_detected": False}),
        ]
        for delay, frame in frames:
            time.sleep(delay)
            packet = {"type": "sensor_frame", **frame}
            # Exercise the exact aggregation/decision path without depending on a
            # local firewall rule. Real ESP32/camera packets still use UDP.
            self._handle_packet(packet, ("built-in-demo", 0))

    @staticmethod
    def _clamp(value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))

    def _contains_pet_name(self, transcript: str) -> bool:
        if not transcript:
            return False
        configured = str(self.personality.get("name", "皮蛋")).strip()
        compact = "".join(transcript.lower().split())
        hotwords = {configured, "皮蛋", "皮蛋儿", "小皮蛋"}
        return any(word and "".join(word.lower().split()) in compact for word in hotwords)


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="MyPet sensor + constrained LLM gateway")
    parser.add_argument("--listen-host", default="0.0.0.0")
    parser.add_argument("--sensor-port", type=int, default=27844)
    parser.add_argument("--audio-port", type=int, default=27845)
    parser.add_argument("--unity-sensor-port", type=int, default=27842)
    parser.add_argument("--unity-action-port", type=int, default=27843)
    parser.add_argument("--personality", default=str(root / "config" / "pet_personality.json"))
    parser.add_argument(
        "--provider", choices=("qwen", "openai"), default="qwen",
        help="Cloud provider; qwen uses Alibaba Cloud Bailian by default",
    )
    parser.add_argument("--model", default="", help="Provider model override")
    parser.add_argument("--base-url", default="", help="OpenAI-compatible API base URL override")
    parser.add_argument(
        "--enable-asr", action="store_true",
        help="Stream INMP441 PCM from UDP to Qwen Audio ASR Streaming",
    )
    parser.add_argument(
        "--asr-model", default="qwen-audio-3.1-asr-flash-streaming",
        help="Qwen live speech-recognition model",
    )
    parser.add_argument(
        "--asr-base-url", default="",
        help="Bailian workspace HTTPS Base URL used to derive the ASR WebSocket URL",
    )
    parser.add_argument("--asr-hotwords", default="皮蛋,小皮蛋,皮蛋儿")
    parser.add_argument("--asr-max-sentence-silence-ms", type=int, default=650)
    parser.add_argument("--asr-speech-noise-threshold", type=float, default=.1)
    parser.add_argument("--asr-log-partials", action="store_true")
    # A cloud response must arrive before the Unity action plan expires (4 s).
    parser.add_argument("--api-timeout", type=float, default=3.0)
    parser.add_argument("--minimum-decision-interval", type=float, default=1.2)
    parser.add_argument("--sudden-sound-threshold", type=float, default=.92)
    parser.add_argument("--sudden-sound-margin", type=float, default=.30)
    parser.add_argument("--sudden-sound-cooldown", type=float, default=4.0)
    parser.add_argument("--no-api", action="store_true", help="Force deterministic offline policy")
    parser.add_argument("--demo", action="store_true", help="Generate a simulated sensor story")
    return parser.parse_args()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    Gateway(parse_args()).run()

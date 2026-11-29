"""Qwen Audio ASR Streaming client for live mono PCM16 microphone audio.

The optional ``websocket-client`` dependency is imported only when live ASR is
enabled so the sensor gateway can still run in offline mode without it.
"""

from __future__ import annotations

import json
import queue
import threading
import time
import uuid
from typing import Callable
from urllib.parse import urlsplit


def websocket_url_from_base(base_url: str) -> str:
    parsed = urlsplit(base_url.strip())
    if not parsed.hostname:
        raise ValueError("ASR Base URL must contain a host name")
    port = f":{parsed.port}" if parsed.port else ""
    return f"wss://{parsed.hostname}{port}/api-ws/v1/inference"


def build_run_task(
    task_id: str,
    model: str,
    sample_rate: int,
    hotwords: tuple[str, ...],
    max_sentence_silence_ms: int,
    speech_noise_threshold: float,
) -> dict:
    parameters = {
        "format": "pcm",
        "sample_rate": sample_rate,
        "keep_dialect": False,
        "vad_model": "far_field_meeting_16k",
        "max_sentence_silence": max_sentence_silence_ms,
        "multi_threshold_mode_enabled": True,
        "speech_noise_threshold": speech_noise_threshold,
    }
    vocabulary = {word.strip(): 5 for word in hotwords if word.strip()}
    if vocabulary:
        parameters["vocabulary"] = vocabulary
    return {
        "header": {
            "action": "run-task",
            "task_id": task_id,
            "streaming": "duplex",
        },
        "payload": {
            "task_group": "audio",
            "task": "asr",
            "function": "recognition",
            "model": model,
            "parameters": parameters,
            "input": {},
        },
    }


def build_finish_task(task_id: str) -> dict:
    return {
        "header": {
            "action": "finish-task",
            "task_id": task_id,
            "streaming": "duplex",
        },
        "payload": {"input": {}},
    }


class QwenStreamingAsr:
    """Reconnectable ASR stream with a bounded, latest-audio queue."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        sample_rate: int,
        hotwords: tuple[str, ...],
        max_sentence_silence_ms: int,
        speech_noise_threshold: float,
        on_final_transcript: Callable[[str], None],
        on_partial_transcript: Callable[[str], None] | None = None,
    ) -> None:
        self.api_key = api_key
        self.websocket_url = websocket_url_from_base(base_url)
        self.model = model
        self.sample_rate = sample_rate
        self.hotwords = hotwords
        self.max_sentence_silence_ms = max_sentence_silence_ms
        self.speech_noise_threshold = speech_noise_threshold
        self.on_final_transcript = on_final_transcript
        self.on_partial_transcript = on_partial_transcript
        # 100 packets = about two seconds at 20 ms per packet. If the network
        # stalls, discard old sound instead of replaying stale commands later.
        self.audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=100)
        self.running = threading.Event()
        self.thread: threading.Thread | None = None
        self.dropped_chunks = 0

    def start(self) -> None:
        try:
            import websocket  # type: ignore # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "Live ASR needs websocket-client. Run: "
                "python -m pip install -r tools/requirements-mypet-live.txt"
            ) from exc
        if self.thread and self.thread.is_alive():
            return
        self.running.set()
        self.thread = threading.Thread(target=self._run, daemon=True, name="Qwen ASR")
        self.thread.start()

    def stop(self) -> None:
        self.running.clear()

    def push_audio(self, pcm: bytes) -> None:
        if not self.running.is_set() or not pcm:
            return
        try:
            self.audio_queue.put_nowait(pcm)
        except queue.Full:
            try:
                self.audio_queue.get_nowait()
                self.audio_queue.task_done()
            except queue.Empty:
                pass
            self.dropped_chunks += 1
            try:
                self.audio_queue.put_nowait(pcm)
            except queue.Full:
                self.dropped_chunks += 1

    def _run(self) -> None:
        delay = 1.0
        while self.running.is_set():
            try:
                self._clear_audio_queue()
                self._run_session()
                delay = 1.0
            except Exception as exc:
                if self.running.is_set():
                    print(f"[asr] connection failed: {exc}; retrying in {delay:.0f}s")
                    time.sleep(delay)
                    delay = min(delay * 2, 12.0)

    def _run_session(self) -> None:
        import websocket  # type: ignore

        ws = websocket.create_connection(
            self.websocket_url,
            header=[f"Authorization: Bearer {self.api_key}"],
            timeout=5,
            enable_multithread=True,
        )
        task_id = uuid.uuid4().hex
        started = threading.Event()
        session_active = threading.Event()
        session_active.set()
        sender = threading.Thread(
            target=self._send_audio,
            args=(ws, started, session_active),
            daemon=True,
            name="Qwen ASR audio sender",
        )
        try:
            ws.send(json.dumps(build_run_task(
                task_id,
                self.model,
                self.sample_rate,
                self.hotwords,
                self.max_sentence_silence_ms,
                self.speech_noise_threshold,
            ), ensure_ascii=False))
            sender.start()
            print(f"[asr] connected model={self.model} endpoint={self.websocket_url}")
            while self.running.is_set():
                try:
                    message = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if not message:
                    raise RuntimeError("ASR WebSocket closed")
                if isinstance(message, bytes):
                    continue
                event = json.loads(message)
                name = str(event.get("header", {}).get("event", ""))
                if name == "task-started":
                    started.set()
                elif name == "result-generated":
                    self._handle_result(event)
                elif name == "task-failed":
                    header = event.get("header", {})
                    raise RuntimeError(header.get("error_message") or "ASR task failed")
                elif name == "task-finished":
                    return
        finally:
            session_active.clear()
            started.set()
            if self.running.is_set():
                try:
                    ws.send(json.dumps(build_finish_task(task_id)))
                except Exception:
                    pass
            try:
                ws.close()
            except Exception:
                pass

    def _send_audio(self, ws, started: threading.Event,
                    session_active: threading.Event) -> None:
        if not started.wait(8):
            return
        while self.running.is_set() and session_active.is_set():
            try:
                pcm = self.audio_queue.get(timeout=.5)
            except queue.Empty:
                continue
            try:
                try:
                    ws.send_binary(pcm)
                except Exception:
                    return
            finally:
                self.audio_queue.task_done()

    def _handle_result(self, event: dict) -> None:
        payload = event.get("payload", {})
        sentence = payload.get("output", {}).get("sentence", {})
        if sentence.get("heartbeat"):
            return
        text = str(sentence.get("text", "")).strip()
        if not text:
            return
        if bool(sentence.get("sentence_end", False)):
            print(f"[asr] final: {text}")
            self.on_final_transcript(text)
        elif self.on_partial_transcript:
            self.on_partial_transcript(text)

    def _clear_audio_queue(self) -> None:
        try:
            while True:
                self.audio_queue.get_nowait()
                self.audio_queue.task_done()
        except queue.Empty:
            pass

"""Offline tests for the INMP441 UDP protocol and Qwen ASR event handling."""

import struct
import unittest

from mypet_audio_protocol import HEADER, MAGIC, SAMPLE_RATE, decode_audio_packet
from mypet_qwen_asr import QwenStreamingAsr, build_run_task, websocket_url_from_base


class LiveAudioTests(unittest.TestCase):
    def test_decodes_esp32_pcm_packet(self):
        samples = (-100, 0, 100, 32767)
        pcm = struct.pack("<4h", *samples)
        data = HEADER.pack(MAGIC, 42, 1234, SAMPLE_RATE, len(samples)) + pcm
        packet = decode_audio_packet(data)
        self.assertEqual(packet.sequence, 42)
        self.assertEqual(packet.timestamp_ms, 1234)
        self.assertEqual(packet.pcm, pcm)

    def test_rejects_truncated_pcm_packet(self):
        data = HEADER.pack(MAGIC, 1, 2, SAMPLE_RATE, 4) + b"\x00\x00"
        with self.assertRaisesRegex(ValueError, "length mismatch"):
            decode_audio_packet(data)

    def test_derives_workspace_websocket_url(self):
        url = websocket_url_from_base(
            "https://workspace.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
        )
        self.assertEqual(
            url,
            "wss://workspace.cn-beijing.maas.aliyuncs.com/api-ws/v1/inference",
        )

    def test_run_task_uses_pcm_vad_and_pidan_hotword(self):
        event = build_run_task("abc", "qwen-audio-3.1-asr-flash-streaming", 16000,
                               ("皮蛋",), 650, .1)
        parameters = event["payload"]["parameters"]
        self.assertEqual(parameters["format"], "pcm")
        self.assertEqual(parameters["sample_rate"], 16000)
        self.assertEqual(parameters["vocabulary"]["皮蛋"], 5)
        self.assertEqual(parameters["max_sentence_silence"], 650)

    def test_only_final_asr_result_invokes_behavior_callback(self):
        final = []
        partial = []
        client = QwenStreamingAsr(
            api_key="test",
            base_url="https://workspace.cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
            model="qwen-audio-3.1-asr-flash-streaming",
            sample_rate=16000,
            hotwords=("皮蛋",),
            max_sentence_silence_ms=650,
            speech_noise_threshold=.1,
            on_final_transcript=final.append,
            on_partial_transcript=partial.append,
        )
        client._handle_result({"payload": {"output": {"sentence": {
            "text": "皮蛋，过", "sentence_end": False,
        }}}})
        client._handle_result({"payload": {"output": {"sentence": {
            "text": "皮蛋，过来", "sentence_end": True,
        }}}})
        self.assertEqual(partial, ["皮蛋，过"])
        self.assertEqual(final, ["皮蛋，过来"])


if __name__ == "__main__":
    unittest.main()

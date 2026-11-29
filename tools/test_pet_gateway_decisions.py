"""Offline regression checks for concurrent events and nonblocking stop."""
import copy
import json
import threading
import time
import unittest
from unittest.mock import patch

import mypet_llm_gateway as gateway


class GatewayDecisions(unittest.TestCase):
    def setUp(self):
        with patch("sys.argv", ["gateway", "--no-api"]):
            self.g = gateway.Gateway(gateway.parse_args())
        self.sent = []
        self.g._send_udp = lambda packet, port: self.sent.append((copy.deepcopy(packet), port))
        self.g.last_presence_at = time.time()

    def tearDown(self):
        self.g.sock.close()
        self.g.action_sock.close()

    def packet(self, **values):
        self.g._handle_packet({"type": "sensor_frame", **values}, ("127.0.0.1", 0))

    def plans(self):
        return [p for p, port in self.sent if port == self.g.args.unity_action_port]

    def test_stop_wins_over_touch_and_name(self):
        self.packet(gesture="stop", touch=True, name_detected=True, distance_m=.8)
        self.assertEqual([p["action"] for p in self.plans()], ["stop"])
        self.assertEqual(self.plans()[0]["priority"], 0)

    def test_one_frame_emits_only_highest_priority_current_event(self):
        self.packet(touch=True, name_detected=True)
        self.assertEqual([p["eventName"] for p in self.plans()], ["name_called"])

    def test_chinese_transcript_recognizes_pidan_hotword(self):
        self.g._handle_packet({"type": "speech", "transcript": "皮蛋，过来"},
                              ("127.0.0.1", 0))
        self.assertEqual(self.plans()[-1]["eventName"], "voice_command")
        self.assertEqual(self.plans()[-1]["action"], "approach_listening")

    def test_chinese_toilet_command_selects_urination_action(self):
        self.g._handle_packet({"type": "speech", "transcript": "皮蛋，去尿尿"},
                              ("127.0.0.1", 0))
        self.assertEqual(self.plans()[-1]["eventName"], "voice_command")
        self.assertEqual(self.plans()[-1]["action"], "urinate")

    def test_expanded_behavior_catalog_is_available_to_qwen(self):
        for action in ("sit_observe", "look_left_up", "walk_back", "sprint",
                       "jump_up", "stand_drink", "urinate"):
            self.assertIn(action, gateway.ACTIONS)

    def test_normal_room_sound_does_not_trigger_sudden_sound(self):
        self.packet(audio_rms=.84)
        self.assertNotIn("sudden_sound", [p["eventName"] for p in self.plans()])

    def test_stop_bypasses_other_event_debounce(self):
        self.packet(touch=True)
        self.packet(gesture="stop")
        self.assertEqual(self.plans()[-1]["action"], "stop")

    def test_touch_release_allows_next_touch(self):
        self.g._handle_packet({"type": "touch", "strength": 1}, ("127.0.0.1", 0))
        self.g._handle_packet({"type": "touch", "strength": 0}, ("127.0.0.1", 0))
        self.g._handle_packet({"type": "touch", "strength": 1}, ("127.0.0.1", 0))
        self.assertEqual(self.plans()[-1]["eventName"], "double_touch")

    def test_low_confidence_face_does_not_trigger_presence(self):
        self.packet(face_detected=True, face_confidence=.1, distance_m=4)
        self.assertEqual(self.plans(), [])

    def test_stale_inputs_expire(self):
        self.g.state.face_detected = self.g.state.touch = self.g.state.name_detected = True
        self.g.state.distance_m = .5
        self.g._expire_inputs()
        self.assertFalse(self.g.state.face_detected or self.g.state.touch or self.g.state.name_detected)
        self.assertEqual(self.g.state.distance_m, 8)

    def test_sensor_frame_is_forwarded_to_unity_as_one_coherent_packet(self):
        self.packet(seq=42, ts_ms=1234, distance_m=.36, touch=True,
                    touch_strength=.82, touch_mask=1, audio_rms=.27)
        frames = [p for p, port in self.sent if port == self.g.args.unity_sensor_port]
        self.assertEqual(len(frames), 1)
        frame = frames[0]
        self.assertEqual(frame["type"], "sensor_frame")
        self.assertEqual(frame["seq"], 42)
        self.assertEqual(frame["ts_ms"], 1234)
        self.assertAlmostEqual(frame["distance_m"], .36)
        self.assertTrue(frame["touch"])
        self.assertAlmostEqual(frame["touch_strength"], .82)
        self.assertAlmostEqual(frame["audio_rms"], .27)

    def test_camera_packet_preserves_near_hand_target_for_unity(self):
        self.g._handle_packet({
            "type": "camera", "detected": True, "x": -.2, "y": .25, "confidence": .86,
            "hand_detected": True, "hand_near": True, "hand_x": .64, "hand_y": -.1,
            "hand_confidence": .86, "hand_area": .052,
        }, ("127.0.0.1", 0))
        packets = [p for p, port in self.sent if port == self.g.args.unity_sensor_port]
        self.assertTrue(packets[-1]["hand_near"])
        self.assertAlmostEqual(packets[-1]["hand_x"], .64)
        self.assertAlmostEqual(packets[-1]["hand_area"], .052)

    def test_cloud_wait_does_not_block_stop_and_result_is_discarded(self):
        started, release = threading.Event(), threading.Event()
        def slow_cloud(context):
            started.set()
            release.wait(2)
            return {"action": "welcome_home"}
        self.g.api_key = "test-key"
        self.g.args.no_api = False
        self.g._call_cloud_api = slow_cloud
        self.packet(distance_m=.8)
        self.assertTrue(started.wait(1))
        before = time.monotonic()
        self.packet(distance_m=.8, gesture="stop")
        self.assertLess(time.monotonic() - before, .2)
        release.set()
        self.g.cloud_jobs.join()
        self.assertEqual([p["action"] for p in self.plans()], ["stop"])

    def test_runtime_config_is_not_an_interaction(self):
        self.g._handle_packet({"type": "runtime_context", "context": {"sleeping": True}}, ("127.0.0.1", 0))
        self.assertTrue(self.g.runtime_context["sleeping"])
        self.assertEqual(self.plans(), [])

    def test_qwen_request_uses_supported_json_mode_and_parses_candidate(self):
        self.g.provider = "qwen"
        self.g.model = "qwen3.7-flash"
        self.g.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        captured = {}
        def fake_post(url, body):
            captured.update(url=url, body=body)
            return {"choices": [{"message": {"content": json.dumps({
                "action": "quiet_companion", "reason": "owner is resting",
                "intensity": 0.3, "cooldownMs": 2200,
            })}}]}
        self.g._post_json = fake_post
        plan = self.g._call_qwen_chat_api({"event": "owner_approached", "available_actions": gateway.ACTIONS})
        self.assertEqual(plan["action"], "quiet_companion")
        self.assertEqual(captured["body"]["response_format"], {"type": "json_object"})
        self.assertIn("JSON", captured["body"]["messages"][0]["content"])

    def test_invalid_qwen_fields_cannot_escape_local_action_allowlist(self):
        plan = self.g._validate_plan({"action": "delete_all", "intensity": "bad", "cooldownMs": None})
        self.assertEqual(plan["action"], "no_op")
        self.assertEqual(plan["intensity"], 0.5)
        self.assertEqual(plan["cooldownMs"], 1500)

    def test_invalid_qwen_action_triggers_offline_fallback(self):
        self.g._post_json = lambda url, body: {"choices": [{"message": {
            "content": '{"action":"delete_all","reason":"invalid"}'
        }}]}
        with self.assertRaisesRegex(ValueError, "outside the local allow-list"):
            self.g._call_qwen_chat_api({"event": "owner_returned", "available_actions": gateway.ACTIONS})

    def test_api_timeout_fits_action_validity(self):
        with patch("sys.argv", ["gateway"]):
            self.assertLess(gateway.parse_args().api_timeout, 4.0)


if __name__ == "__main__":
    unittest.main()

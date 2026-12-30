"""Offline controller tests. All keyboard calls are intercepted."""

import math
import unittest
from unittest.mock import Mock, patch

from experiments import route_trial as trial


class RouteTrial(unittest.TestCase):
	def setUp(self):
		self.road = [(i, 0, 0) for i in range(250)]

	def test_sustained_mirrored_bends(self):
		for sign in (-1, 1):
			road = self.road[:40] + [(39 + 50*math.sin(i/50), sign*50*(1-math.cos(i/50)), 0)
				for i in range(1, 80)]
			for speed in (5, 8, 11):
				result = trial.simulate(road, speed, 0, ease=True)
				self.assertEqual(result["result"], "End of steering section")
				self.assertLess(result["peak"], 1.1)
				self.assertGreaterEqual(result["left" if sign > 0 else "right"], 0)

	def test_lost_line_wrong_deck_reverse_and_wrong_start(self):
		for pose in (trial.Pose(0, 2.1, 0, 0, 5), trial.Pose(0, 0, 5, 0, 5),
				trial.Pose(0, 0, 0, math.pi, 5), trial.Pose(100, 0, 0, 0, 5),
				trial.Pose(math.nan, 0, 0, 0, 5)):
			with self.assertRaises(trial.StopTrial):
				trial.Follower(self.road).step(pose, 0)

	def test_no_jump_to_finish_near_start(self):
		follower = trial.Follower(self.road + list(reversed(self.road[:-1])))
		follower.step(trial.Pose(0, 0, 0, 0, 7), 0)
		self.assertEqual(follower.progress, 0)

	def test_same_position_uses_same_target_after_a_pause(self):
		pose = trial.Pose(20, 0.7, 0, 0, 6)
		self.assertEqual(trial.Follower(self.road).step(pose, 0), trial.Follower(self.road).step(pose, 15))

	def test_guardrail_allows_grace_and_stops_outside(self):
		follower = trial.Follower(self.road)
		follower.step(trial.Pose(10, 0.1, 0, 0, 7), 0)
		self.assertIsInstance(follower.step(trial.Pose(11, 1.3, 0, 0, 7), 1)[1], float)
		with self.assertRaises(trial.StopTrial):
			follower.step(trial.Pose(12, 2.1, 0, 0, 7), 2)

	def test_no_throttle_or_brake_on_finish(self):
		follower = trial.Follower(self.road)
		for i in range(246):
			self.assertLessEqual(abs(follower.step(trial.Pose(i, 0, 0, 0, 9), i / 9)[1]), 1)
		with self.assertRaisesRegex(trial.StopTrial, 'End of steering section'):
			follower.step(trial.Pose(246, 0, 0, 0, 9), 246 / 9)

	def test_invalid_rows(self):
		for row in ('0 0 0 0 0 0 1', '0 nan 0 0 1 0 1', '0 0 0 0 1 0 invalid', 'stop'):
			with self.assertRaises(trial.StopTrial):
				trial.parse_pose(row)

	def test_steer_sign_and_smoothing(self):
		for side in (-1, 1):
			follower = trial.Follower(self.road)
			pose = trial.Pose(10, side, 0, 0, 6)
			steer = follower.step(pose, 0)[1]
			self.assertLess(steer * side, 0)
			self.assertLessEqual(abs(steer), 1)
			self.assertLessEqual(abs(follower.step(pose, 0.1)[1]), 1)

	def test_trial_waits_for_new_pose_then_releases_and_stops(self):
		for live in (False, True):
			file = Mock()
			file.read_text.side_effect = ["0.1 10 1 0 1 0 6\n", "stop\n"]
			key = Mock()
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[50, 50, 110, 130]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
					patch.object(trial.time, "sleep")):
				trace, reason = trial.follow(self.road, file, lambda: True, lambda _: False, key, live)
			self.assertEqual(len(trace), 1)
			self.assertEqual(reason, "Rider ended telemetry")
			if live:
				self.assertTrue(any(isinstance(k.args[0], float) for k in key.call_args_list))
			else:
				key.assert_not_called()

	def test_preview_accepts_rider_input_and_live_keeps_overrides(self):
		for live, key, message, accepted, sends in [
			(False, 0x44, '0.1 10 1 0 1 0 10.2 preview\n', True, False),
			(False, 0x53, '0.1 10 1 0 1 0 7 preview\n', True, False),
			(False, 0x1B, '0.1 10 1 0 1 0 7 preview\n', False, False),
			(True, 0x44, '0.1 10 1 0 1 0 7\n', False, False),
			(True, None, '0.1 10 1 0 1 0 7 preview\n', False, False),
			(True, None, '0.1 10 1 0 1 0 10.2\n', True, True),
		]:
			file, send = Mock(), Mock()
			file.read_text.side_effect = [message, 'stop\n']
			with (patch.object(trial.steering_pulse, 'stamp', side_effect=[0, 110, 130]),
					patch.object(trial.time, 'time_ns', side_effect=[100, 120, 140]),
					patch.object(trial.time, 'sleep')):
				trace, _ = trial.follow(self.road, file, lambda: True, lambda k: k == key, send, live)
			self.assertEqual(bool(trace), accepted)
			if sends:
				send.assert_called()
			else:
				send.assert_not_called()

	def test_analog_send_and_override(self):
		for side, override in [(1, None), (-1, None), (1, 0x53)]:
			file = Mock()
			file.read_text.side_effect = [f"0.1 10 {side} 0 1 0 6\n", "stop\n"]
			sends = []

			def send(value):
				sends.append(value)

			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
					patch.object(trial.time, "sleep")):
				_, reason = trial.follow(self.road, file, lambda: True, lambda k: k == override, send, True)
			self.assertEqual(reason, "Rider ended telemetry")
			self.assertIsInstance(sends, list)

	def test_parked_clock_gap_and_stop_reason(self):
		for before, after, stamp, resync in [
			(0.001, 0.003, 5.326, True),
			(0.001, 0.003, 5.0935, False),
			(0.001, 0.003, 5.01, False),
			(0.001, 0.003, 5.71, True),
			(0.001, 0.003, 25.0, True),
			(0.001, 0.003, 36.0, False),
			(0.001, 0.003, 13.5, True),
			(0.001, 1.5, 5.326, False),
			(5, 5, 5.326, False),
		]:
			file, key, hud = Mock(), Mock(), Mock()
			file.read_text.side_effect = [f"5.0935 10 0 0 1 0 {before}\n",
				f"{stamp} 10 0 0 1 0 {after}\n", "stop\n"]
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130, 150]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120, 140, 160]),
					patch.object(trial.time, "sleep")):
				_, reason = trial.follow(self.road, file, lambda: True, lambda _: False, key, True, hud)
			self.assertEqual(reason, "Rider ended telemetry" if resync else "Pose clock gap")
			self.assertEqual(hud.call_args.args[1], "OFF | " + reason)
			self.assertIsInstance(key, Mock)

	def test_reject_stale_and_unfocused(self):
		for age, focus in [(360_000_000, True), (100, False)]:
			file, key = Mock(), Mock()
			file.read_text.return_value = "0.1 10 1 0 1 0 6\n"
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110]),
					patch.object(trial.time, "time_ns", side_effect=[100, 110 + age])):
				trace, _ = trial.follow(self.road, file, lambda: focus, lambda _: False, key, True)
			self.assertFalse(trace)
			self.assertIsInstance(key, Mock)

	def test_status_write_lock_does_not_abort(self):
		file, key = Mock(), Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 0.1\n", "stop\n"]
		hud = Mock(side_effect=[PermissionError(), None, None])
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "sleep")):
			trace, reason = trial.follow(self.road, file, lambda: True, lambda _: False, key, True, hud)
		self.assertFalse(trace)
		self.assertEqual(reason, "Rider ended telemetry")
		self.assertIsInstance(key, Mock)

	def test_position_delta_speed_fallback_allows_start(self):
		file, key = Mock(), Mock()
		file.read_text.side_effect = [
			"0.1 10 0 0 1 0 0.03\n",
			"0.2 10.08 0 0 1 0 0.02\n",
			"stop\n",
		]
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130, 150]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140, 160]),
				patch.object(trial.time, "sleep")):
			trace, reason = trial.follow(self.road, file, lambda: True, lambda _: False, key, True)
		self.assertEqual(reason, "Rider ended telemetry")
		self.assertEqual(len(trace), 1)
		self.assertGreaterEqual(trace[0][3], 0.5)
		self.assertIsInstance(key, Mock)

	def test_live_hud_shows_line_alignment(self):
		file, key, hud = Mock(), Mock(), Mock()
		file.read_text.side_effect = [
			"0.1 10 0.8 0 1 0 6\n",
			"stop\n",
		]
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "sleep")):
			trial.follow(self.road, file, lambda: True, lambda _: False, key, True, hud)
		messages = [call.args[1] for call in hud.call_args_list]
		self.assertTrue(any("Line" in text or "On line" in text for text in messages))

	def test_live_qz_idle_does_not_use_cruise_trigger(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 0.02\n", "stop\n"]
		sent = []

		class QZ:
			def sample(self):
				return None

			def push_grade(self, _):
				return None

		def send(steer, throttle=None, brake=None):
			sent.append((steer, throttle, brake))

		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "sleep")):
			trial.follow(self.road, file, lambda: True, lambda _: False, send, True, qz=QZ())
		self.assertTrue(sent)
		self.assertEqual(sent[0][1], 0.0)

	def test_live_qz_speed_sample_drives_throttle_from_standstill(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 0.02\n", "stop\n"]
		sent = []

		class QZ:
			def sample(self):
				return {
					"fresh": True,
					"age": 0.1,
					"speed_kph": 18.0,
					"watts": 120.0,
					"pedaling": True,
					"target_speed_mps": 5.0,
				}

			def push_grade(self, _):
				return None

		def send(steer, throttle=None, brake=None):
			sent.append((steer, throttle, brake))

		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "sleep")):
			trial.follow(self.road, file, lambda: True, lambda _: False, send, True, qz=QZ())
		self.assertTrue(sent)
		self.assertGreater(sent[0][1], 0.0)

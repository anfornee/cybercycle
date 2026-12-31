"""Offline controller tests. All keyboard calls are intercepted."""

import math
import tempfile
import unittest
from pathlib import Path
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

	def test_follow_calls_tick_hook_while_waiting(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 6\n", "stop\n"]
		on_tick = Mock()
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "sleep")):
			trial.follow(self.road, file, lambda: True, lambda _: False, Mock(), False,
				on_tick=on_tick)
		self.assertGreaterEqual(on_tick.call_count, 1)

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
			(5, 5, 5.326, True),
			(5, 5, 7.2, False),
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
					patch.object(trial.time, "time_ns", side_effect=[100, 120]),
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

	def test_brake_input_keeps_route_active_and_releases_throttle(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 3 braking\n", "0.2 10.3 0 0 1 0 3\n", "stop\n"]
		qz = Mock()
		qz.sample.return_value = {"fresh": True, "watts": 200}
		send = Mock()
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130, 150]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140, 160]),
				patch.object(trial.time, "sleep")):
			trace, reason = trial.follow(self.road, file, lambda: True, lambda _: False, send, True, qz=qz)
		self.assertEqual(reason, "Rider ended telemetry")
		self.assertEqual(len(trace), 2)
		self.assertEqual(send.call_args_list[0].args[1:], (0, 0))
		self.assertGreater(send.call_args_list[1].args[1], 0)

	def test_corner_preview_and_brake(self):
		self.assertEqual(trial.corner_limits(self.road), [trial.MAX_RIDE_SPEED_MPS] * len(self.road))
		for sign in (-1, 1):
			road = self.road[:81] + [(80 + 10*math.sin(i/10), sign*10*(1-math.cos(i/10)), 0)
				for i in range(1, 31)]
			limits = trial.corner_limits(road)
			self.assertAlmostEqual(limits[90], 17 * 0.44704)
			self.assertGreater(limits[65], limits[90])
			self.assertLess(limits[65], trial.MAX_RIDE_SPEED_MPS)
			self.assertEqual(limits[10], trial.MAX_RIDE_SPEED_MPS)
			file = Mock()
			file.read_text.side_effect = ["0.1 50 0 0 1 0 13\n", "stop\n"]
			qz = Mock()
			qz.sample.return_value = {"fresh": True, "watts": 100}
			send = Mock()
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
					patch.object(trial.time, "sleep")):
				trial.follow(road, file, lambda: True, lambda _: False, send, True, qz=qz)
			_, throttle, brake = send.call_args.args
			self.assertEqual(throttle, 0)
			self.assertTrue(0 < brake <= 0.35)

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

	def test_live_qz_power_drives_throttle_from_standstill(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 0.02\n", "stop\n"]
		sent = []

		class QZ:
			def sample(self):
				return {
					"fresh": True,
					"age": 0.1,
					"speed_kph": 0.0,
					"watts": 120.0,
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

	def integrate(self, model, watts, grade, seconds):
		for _ in range(seconds * 10):
			model.step(watts, grade, 0.1)
		return model.v_mps

	def test_flat_benchmarks(self):
		for watts, low, high in [(165, 19.1, 19.2), (170, 19.3, 19.4), (190, 20.1, 20.3), (200, 20.5, 20.7)]:
			mph = self.integrate(trial.CyclingPhysics(), watts, 0, 300) / 0.44704
			self.assertTrue(low <= mph <= high)

	def test_hill_and_coasting(self):
		model = trial.CyclingPhysics()
		flat = self.integrate(model, 170, 0, 180)
		climb = self.integrate(model, 170, 4, 15)
		self.assertLess(climb, flat)
		descent = self.integrate(model, 0, -4, 15)
		self.assertGreater(descent, climb)
		self.assertTrue(0 < self.integrate(model, 0, 0, 5) < descent)

	def test_zero_power_ignores_spinning_wheel_and_never_writes(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 0.02\n", "stop\n"]
		qz = Mock()
		qz.sample.return_value = dict(fresh=True, age=0, speed_kph=25, watts=0)
		send = Mock()
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "sleep")):
			trial.follow(self.road, file, lambda: True, lambda _: False, send, True, qz=qz)
		send.assert_called_once_with(0.0, 0.0, 0.0)
		qz.push_grade.assert_not_called()

	def test_lost_power_ends_drive_before_next_output(self):
		for fresh, watts in [(False, 180), (True, None)]:
			file = Mock()
			file.read_text.side_effect = ["0.1 10 0 0 1 0 0.02\n", "0.2 10 0 0 1 0 0.02\n"]
			qz = Mock()
			qz.sample.side_effect = [dict(fresh=True, age=0, speed_kph=0, watts=150),
				dict(fresh=fresh, age=3, speed_kph=None if fresh else 20, watts=watts)]
			send = Mock()
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
					patch.object(trial.time, "sleep")):
				_, reason = trial.follow(self.road, file, lambda: True, lambda _: False, send, True, qz=qz)
			self.assertEqual(reason, "Lost QZ power")
			self.assertEqual(send.call_count, 1)

	def test_helper_keeps_full_route_in_both_modes(self):
		for live in (True, False):
			file = Mock()
			file.read_text.return_value = "stop\n"
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120]),
					patch.object(trial, "Follower", wraps=trial.Follower) as follower):
				trial.follow(self.road, file, lambda: True, lambda _: False, Mock(), live)
			follower.assert_called_once_with(self.road)

	def test_wait_for_toggle_does_not_expire_first_pose(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 6\n", "stop\n"]
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140]),
				patch.object(trial.time, "monotonic", side_effect=[0, 0, 10, 10] + [10.01]*15)):
			trace, reason = trial.follow(self.road, file, lambda: True, lambda _: False, Mock(), True)
		self.assertEqual(len(trace), 1)
		self.assertEqual(reason, "Rider ended telemetry")

	def test_persistent_helper_keeps_one_pad_and_qz_across_toggles(self):
		import tempfile
		from pathlib import Path
		reset = Mock()
		with (tempfile.TemporaryDirectory() as folder,
				patch.object(trial.steering_pulse, "game_window", return_value=(Mock(), Mock(), Mock(), reset)) as window,
				patch.object(trial.run_trial, "qz_url", "dircon://localhost", create=True),
				patch.object(trial, "QZBridge") as bridge,
				patch.object(trial, "follow", side_effect=[([], "Rider ended telemetry"), ([], "Lost QZ power"), KeyboardInterrupt])):
			(Path(folder) / "route-pose.txt").write_text("stop\n")
			with self.assertRaises(KeyboardInterrupt):
				trial.run_trial(self.road, 42, Path(folder), True)
			window.assert_called_once_with(42, connect_pad=True)
			bridge.return_value.start.assert_called_once()
			self.assertEqual(reset.call_count, 3)

	def test_rejoin_guidance_and_launch(self):
		for side in (-1.55, 1.8):
			follower = trial.Follower(self.road)
			follower.rejoin(trial.Pose(180, side, 0, 0, 0))
			follower.step(trial.Pose(181, side, 0, 0, 1), 1)
		for side, hint in [(2.03, "Move right 2.0 m"), (-11, "Move left 11.0 m"), (13, "No route")]:
			with self.assertRaisesRegex(trial.StopTrial, hint):
				trial.Follower(self.road).rejoin(trial.Pose(180, side, 0, 0, 0))
		with self.assertRaisesRegex(trial.StopTrial, "Turn right 13 deg"):
			trial.Follower(self.road).rejoin(trial.Pose(180, 0, 0, 0.23, 0))

	def test_parked_rejoin(self):
		pose = trial.Pose(180, 0, 0, 0, 0)
		follower = trial.Follower(self.road)
		follower.rejoin(pose)
		self.assertEqual(follower.progress, 180)
		with self.assertRaises(trial.StopTrial):
			trial.Follower(self.road + self.road).rejoin(pose)
		trial.Follower(self.road + self.road).rejoin(pose, allow_ambiguous=True)
		for bad in [trial.Pose(180, 0, 0, 0, 1), trial.Pose(180, 0, 3, 0, 0),
				trial.Pose(180, 0, 0, 3.14, 0), trial.Pose(180, 3, 0, 0, 0)]:
			with self.assertRaises(trial.StopTrial):
				trial.Follower(self.road).rejoin(bad)

	def test_resume_validates_parked_pose_before_throttle(self):
		for x, heading, checkpoint, allowed in [(180, 1, 180, True), (10, 1, 180, False),
				(180, -1, 180, False), (180, 1, None, False), (186, 1, 180, False)]:
			file = Mock()
			file.read_text.side_effect = [f"resume 90.1 {x} 0 0 {heading} 0 0\n", "stop\n"]
			send = Mock()
			with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130]),
					patch.object(trial.time, "time_ns", side_effect=[100, 120, 140])):
				trial.follow(self.road, file, lambda: True, lambda _: False, send, True, checkpoint=checkpoint)
			self.assertEqual(send.called, allowed)

	def test_resume_preserves_absolute_progress(self):
		file = Mock()
		file.read_text.side_effect = ["resume 85.1 180 0 0 1 0 0\n", "resume 85.2 181 0 0 1 0 5\n", "stop\n"]
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130, 150]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140, 160])):
			trace, _ = trial.follow(self.road, file, lambda: True, lambda _: False, Mock(), True, checkpoint=180)
		self.assertEqual(trace[0][1], 181)

	def test_qz_launch_dip_keeps_trial_active(self):
		file = Mock()
		file.read_text.side_effect = ["0.1 10 0 0 1 0 0.7\n", "0.2 10 0 0 1 0 0.2\n",
			"0.3 10.1 0 0 1 0 0.8\n", "stop\n"]
		qz = Mock()
		qz.sample.return_value = dict(fresh=True, watts=19, speed_kph=7, age=0.1)
		send = Mock()
		with (patch.object(trial.steering_pulse, "stamp", side_effect=[0, 110, 130, 150, 170]),
				patch.object(trial.time, "time_ns", side_effect=[100, 120, 140, 160, 180])):
			trace, reason = trial.follow(self.road, file, lambda: True, lambda _: False, send, True, qz=qz)
		self.assertEqual(reason, "Rider ended telemetry")
		self.assertEqual(len(trace), 2)

	def test_route_from_capture_log_uses_latest_ride(self):
		log = "\n".join([
			"CCPose 0 0 0 0 1 0 0",
			"CCPose 0.1 1 0 0 1 0 0",
			"CCPose 2 2 0 0 1 0 0",
			"CCPose 0 unmounted",
			"CCPose 0 0 0 0 1 0 0",
			"CCPose 0.1 6 0 0 1 0 0",
			"CCPose 0.2 12 0 0 1 0 0",
		])
		route = trial.route_from_capture_log(log)
		self.assertEqual(route["version"], 1)
		self.assertEqual(route["path"][0], [0.0, 0.0, 0.0])
		self.assertEqual(route["path"][-1], [12.0, 0.0, 0.0])
		self.assertEqual(len(route["path"]), 13)
		self.assertFalse(route["loop"]["closed"])

	def test_route_from_capture_log_closes_small_loop_gap(self):
		rows = []
		for i in range(25):
			angle = (math.tau * i) / 24
			next_angle = (math.tau * min(i + 1, 24)) / 24
			x, y = 10 * math.cos(angle), 10 * math.sin(angle)
			fx, fy = math.cos(next_angle), math.sin(next_angle)
			rows.append(f"CCPose {i/10:.1f} {x:.4f} {y:.4f} 0 {fx:.5f} {fy:.5f} 0")
		route = trial.route_from_capture_log("\n".join(rows))
		self.assertTrue(route["loop"]["closed"])
		self.assertAlmostEqual(math.dist(route["path"][0][:2], route["path"][-1][:2]), 0.0, places=6)

	def test_ui_route_commands_save_and_load(self):
		with tempfile.TemporaryDirectory() as folder:
			root = Path(folder)
			tag = root.name.replace("-", "")[-8:]
			capture_name = f"testcapture{tag}"
			route_name = f"testroute{tag}"
			capture_file = Path("exports") / f"{capture_name}.txt"
			route_file = Path("exports") / f"{route_name}.json"
			captures = "\n".join([
				"CCPose 0 0 0 0 1 0 0",
				"CCPose 0.1 6 0 0 1 0 0",
				"CCPose 0.2 12 0 0 1 0 0",
			]) + "\n"
			(root / "captures.txt").write_text(captures, encoding="utf8")
			capture_file.unlink(missing_ok=True)
			route_file.unlink(missing_ok=True)
			(root / "ui-request.txt").write_text(f"save_capture {capture_name}\n", encoding="ascii")
			_, current = trial.process_ui_request(root, None, self.road)
			self.assertEqual(current, self.road)
			self.assertTrue(capture_file.exists())

			(root / "ui-request.txt").write_text(f"save_route {route_name}\n", encoding="ascii")
			_, current = trial.process_ui_request(root, None, self.road)
			self.assertEqual(current, self.road)
			self.assertTrue(route_file.exists())
			self.assertIn(route_file.name, (root / "ui-routes.txt").read_text().splitlines())

			(root / "ui-request.txt").write_text(f"load_route {route_name}\n", encoding="ascii")
			loaded_path, loaded_points = trial.process_ui_request(root, None, self.road)
			self.assertEqual(loaded_path, route_file)
			self.assertEqual(loaded_points[0], [0.0, 0.0, 0.0])
			self.assertEqual(loaded_points[-1], [12.0, 0.0, 0.0])

			(root / "ui-request.txt").write_text("lap_mode on\n", encoding="ascii")
			trial.process_ui_request(root, loaded_path, loaded_points)
			self.assertEqual((root / "ui-lap-mode.txt").read_text(encoding="ascii").strip(), "on")
			capture_file.unlink(missing_ok=True)
			route_file.unlink(missing_ok=True)

	def test_downhill_speed_ceiling(self):
		ctrl = trial.SpeedController()
		for speed in (13.4112, 20):
			throttle, _, target = ctrl.step(200, -15, speed, speed)
			self.assertAlmostEqual(target, 13.4112)
			self.assertEqual(throttle, 0)
		self.assertLess(ctrl.step(0, 5, 13, 21)[2], 13.4112)
		self.assertAlmostEqual(ctrl.step(None, 0, 10, 22, 80)[2], 13.4112)

	def test_missing_power_falls_back_but_zero_coasts(self):
		ctrl = trial.SpeedController()
		self.assertEqual(ctrl.step(None, 0, 0, 1, 18)[2], 5)
		self.assertLess(ctrl.step(0, 0, 5, 1.1, 36)[2], 5)
		self.assertAlmostEqual(ctrl.model.cda, 0.33243128)
		self.assertAlmostEqual(trial.CyclingPhysics().step(5000, 0, 0.1),
			(450 / ctrl.model.mass - 0.004 * 9.8067) * 0.1)

	def test_steep_climb_extension(self):
		self.addCleanup(setattr, trial, "MAX_RESISTANCE_LEVEL", trial.MAX_RESISTANCE_LEVEL)
		grades = [i / 100 for i in range(-2000, 2001)]
		previous = [trial.QZBridge.target_level(g) for g in grades]
		trial.MAX_RESISTANCE_LEVEL = 13
		for grade, old in zip(grades, previous):
			self.assertEqual(trial.QZBridge.target_level(grade), 13 if grade >= 12.30 else old)

	def test_parked_route_switch_preserves_only_existing_clean_arming(self):
		bridge = trial.QZBridge("dircon://localhost")
		bridge.sock = Mock()
		bridge.enabled = True
		bridge.end_segment("Route switched")
		self.assertTrue(bridge.enabled)
		bridge.sock.sendall.assert_not_called()
		bridge.update_resistance(4, 2)
		bridge.end_segment("Route switched")
		self.assertFalse(bridge.enabled)
		self.assertEqual(bridge.sock.sendall.call_count, 2)
		bridge.end_segment("Route switched")
		self.assertFalse(bridge.enabled)
		self.assertEqual(bridge.sock.sendall.call_count, 2)

	def test_active_switch_remains_a_fault(self):
		bridge = trial.QZBridge("dircon://localhost")
		bridge.sock = Mock()
		bridge.enabled = True
		bridge.end_segment("Route switched during trial")
		self.assertFalse(bridge.enabled)
		bridge.sock.sendall.assert_not_called()

	def test_moving_rejoin_retry_then_flat_reset(self):
		bridge = trial.QZBridge("dircon://localhost")
		bridge.sock = Mock()
		bridge.enabled = True
		bridge.end_segment("Parked alignment | Move left")
		with self.assertRaisesRegex(trial.StopTrial, "Park before rejoining") as rejected:
			trial.Follower(self.road).rejoin(trial.Pose(9, 0, 0, 0, 0.2))
		bridge.end_segment(str(rejected.exception))
		bridge.sock.sendall.assert_not_called()
		trial.Follower(self.road).rejoin(trial.Pose(9, 0, 0, 0, 0))
		bridge.update_resistance(-10, 2)
		bridge.end_segment("End of steering section")
		self.assertEqual([call.args[0][-3:] for call in bridge.sock.sendall.call_args_list],
			[bytes([4, 10, 0]), bytes([4, 50, 0])])

	def test_parked_rejection_preserves_arming_but_fault_latches(self):
		bridge = trial.QZBridge("dircon://localhost")
		bridge.sock = Mock()
		bridge.enabled = True
		bridge.end_segment("Parked alignment | Move right")
		bridge.sock.sendall.assert_not_called()
		bridge.update_resistance(3, 2)
		self.assertEqual(bridge.sock.sendall.call_count, 1)
		bridge.end_segment("Lost reference line")
		bridge.end_segment("Parked alignment | Move right")
		self.assertFalse(bridge.enabled)
		self.assertEqual(bridge.sock.sendall.call_count, 2)

	def test_slow_corner_heading_lag_only(self):
		for sign in (-1, 1):
			road = self.road[:21] + [(20 + math.cos(0.5)*i, sign*math.sin(0.5)*i, 0)
				for i in range(1, 20)]
			follower = trial.Follower(road)
			follower.step(trial.Pose(19, 0, 0, 0, 6), 0)
			pose = trial.Pose(20 + math.cos(0.5), sign*math.sin(0.5), 0, sign*0.1, 6)
			follower.step(pose, 0.1)
			with self.assertRaisesRegex(trial.StopTrial, "timed out"):
				follower.step(pose, 1)
			for yaw in (sign*0.9, -sign*0.1):
				with self.assertRaises(trial.StopTrial):
					follower.project(trial.Pose(pose.x, pose.y, 0, yaw, 6))
		follower = trial.Follower(self.road)
		follower.step(trial.Pose(10, 0, 0, 0, 6), 0)
		for side, yaw in [(0, 0.4), (1.91, 0)]:
			with self.assertRaises(trial.StopTrial):
				follower.step(trial.Pose(11, side, 0, yaw, 6), 0.1)

	def test_fast_recovery_is_bounded(self):
		follower = trial.Follower(self.road)
		follower.step(trial.Pose(10, 0, 0, 0, 12), 0)
		follower.step(trial.Pose(11, 2.2, 0, 0, 12), 0.1)
		with self.assertRaisesRegex(trial.StopTrial, "timed out"):
			follower.step(trial.Pose(12, 2.2, 0, 0, 12), 1)
		with self.assertRaises(trial.StopTrial):
			follower.step(trial.Pose(12, 3.1, 0, 0, 14), 1.1)

	def test_resistance_gate_deadband_cadence_and_release(self):
		bridge = trial.QZBridge("dircon://localhost")
		bridge.sock = Mock()
		self.assertEqual([bridge.target_level(g) for g in (-20, -3.2, -3.06, 0, 5.76, 7.325, 20)], [1, 3, 4, 5, 9, 9, 12])
		bridge.update_resistance(5, 1)
		bridge.sock.sendall.assert_not_called()
		bridge.enabled = True
		bridge.update_resistance(3, 2)
		self.assertEqual(bridge.sock.sendall.call_args.args[0][-3:], bytes([4, 70, 0]))
		bridge.pending_write = None
		bridge.update_resistance(5, 2.9)
		bridge.update_resistance(3.4, 3)
		self.assertEqual(bridge.sock.sendall.call_count, 1)
		bridge.update_resistance(15, 3.1)
		self.assertEqual(bridge.sock.sendall.call_args.args[0][-3:], bytes([4, 120, 0]))
		self.assertEqual(bridge.sock.sendall.call_count, 2)
		bridge.reset_resistance(fault=True)
		self.assertEqual(bridge.sock.sendall.call_args.args[0][-3:], bytes([4, 50, 0]))
		self.assertFalse(bridge.enabled)

	def test_dircon_disconnect_releases_and_disarms(self):
		bridge = trial.QZBridge("dircon://localhost")
		link = Mock()
		link.recv.return_value = b""
		bridge.enabled = True
		bridge.dirty = True
		with patch.object(trial.socket, "create_connection", return_value=link):
			bridge._run_dircon()
		self.assertEqual(link.sendall.call_args.args[0][-3:], bytes([4, 50, 0]))
		self.assertFalse(bridge.enabled)
		self.assertIsNone(bridge.sock)
		link.close.assert_called_once()

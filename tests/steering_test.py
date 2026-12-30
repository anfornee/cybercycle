"""Simulate the game window and CET file without generating keyboard events."""

import unittest
from unittest.mock import Mock, patch

from experiments import steering_pulse as helper


class PairTrial(unittest.TestCase):
	def simulate(self, requests):
		user = Mock()
		def owner(_, pointer):
			pointer._obj.value = 42

		user.GetWindowThreadProcessId.side_effect = owner
		user.GetAsyncKeyState.return_value = 0
		path = Mock()
		path.read_text.side_effect = requests
		with (
			patch.dict("sys.modules", {"vgamepad": None}),
			patch.object(helper.ctypes, 'WinDLL', return_value=user, create=True),
			patch.object(helper, 'stamp', side_effect=[0, 110, 120]),
			patch.object(helper.time, 'time_ns', side_effect=[100, 115, 125]),
			patch.object(helper.time, 'sleep') as wait,
		):
			helper.run(42, path, 'pair')
			self.waits = wait.call_count
		return [(call.args[0], call.args[2]) for call in user.keybd_event.call_args_list]

	def test_mirrored_taps(self):
		for first, second, a, b in [('right', 'left', 68, 65), ('left', 'right', 65, 68)]:
			self.assertEqual(self.simulate(['start-' + first + ' 7', 'return-' + second + ' 8.49 0.0839 0.457']),
				[(a, 0), (a, 2), (b, 0), (b, 2)])
			self.assertEqual(self.waits, 25)  # 12 ticks per tap and one polling wait

	def test_steeper_capture_uses_bounded_longer_return(self):
		self.assertEqual(self.simulate(['start-left 8.06', 'return-right 8.54 0.1131 0.595']),
			[(65, 0), (65, 2), (68, 0), (68, 2)])
		self.assertEqual(self.waits, 27)
		self.assertEqual(helper.recovery_ticks(8.49, 0.0839, 0.457), 12)
		self.assertEqual(helper.recovery_ticks(8.54, 0.1131, 0.595), 14)
		self.assertEqual(helper.recovery_ticks(8, 0.08, 0.45), 11)
		self.assertEqual(helper.recovery_ticks(9, 0.08, 0.45), 12)
		for speed in (7.99, 9.01, 10.08):
			self.assertEqual(helper.recovery_ticks(speed, 0.1131, 0.595), 10)

	def test_bad_geometry_does_not_send_second_tap(self):
		for payload in ('8', '8 nan 0.4', '8 0.08 -1', '8 0.2 0.5', '8 0.08 inf', 'eight 0.08 0.5'):
			self.assertEqual(self.simulate(['start-right 7', 'return-left ' + payload]), [(68, 0), (68, 2)])

	def test_reject_repeat_or_orphan(self):
		for repeat in ['start-right 7', 'return-right 7 0.08 0.4']:
			self.assertEqual(self.simulate(['start-right 7', repeat]), [(68, 0), (68, 2)])
		self.assertEqual(self.simulate(['return-left 7']), [])

	def test_release_on_lost_focus(self):
		sent = []
		focus = iter([True, False])
		self.assertFalse(helper.pulse(sent.append, lambda: next(focus), lambda dt: None, 1.0))
		self.assertEqual(sent, [1.0, 0.0])

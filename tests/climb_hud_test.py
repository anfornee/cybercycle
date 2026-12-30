import unittest
from experiments.climb_hud import WorkoutFeed
from experiments.ride_stats import RideStats


class WorkoutFeedTest(unittest.TestCase):
	def setUp(self):
		self.stats = RideStats([[0, 0, 0], [1, 0, 1]])
		self.feed = WorkoutFeed(self.stats)

	def test_short_pose_rewrites_keep_power_continuous(self):
		for i in range(321):
			position = None if i % 100 == 55 else 1
			fields = self.feed.update(i / 10, position, 220)
		self.assertEqual(fields[3:5], ["220", "220"])
		self.assertEqual(fields[6], "32")

	def test_stop_stale_position_and_missing_power_break_window(self):
		for distance, power, stop, when in [(None, 220, True, 29.1),
				(None, 220, False, 29.6), (1, None, False, 29.1)]:
			self.stats.reset()
			for t in range(30):
				self.feed.update(t, 1, 220)
			self.feed.update(when, distance, power, stop)
			self.assertEqual(self.feed.update(30, 1, 220)[4], "--")
			self.assertEqual(len(self.stats.window), 0)

import unittest
from experiments.ride_stats import RideStats


class RideStatsTest(unittest.TestCase):
	def setUp(self):
		self.ride = RideStats([[0,0,0], [1,0,2], [2,0,1], [3,0,2]])

	def test_steady_power_and_ascent(self):
		for t in range(61):
			self.ride.update(t, min(3, t), 200)
		self.assertEqual(self.ride.fields(200), ["2.21", "--", "12", "200", "200", "10", "60"])

	def test_coasting_and_missing_data(self):
		for t in range(31):
			self.ride.update(t, 1, 0)
		self.assertEqual(self.ride.fields(0)[2:5], ["0", "0", "0"])
		self.ride.update(31, 1, None)
		self.ride.update(32, 1, 300)
		self.ride.update(33, 1, 300)
		self.assertEqual(self.ride.fields(None)[3], "10")
		self.assertEqual(self.ride.fields(None)[0], "--")
		self.assertEqual(len(self.ride.window), 1)

	def test_irregular_samples_and_restart(self):
		for i in range(321):
			self.ride.update(i/10, 1, 150)
		self.assertEqual(self.ride.fields(150)[4], "150")
		self.ride.update(34, None, None)
		self.ride.update(90, 1, 200)
		self.assertEqual(self.ride.elapsed, 32)
		self.assertEqual(len(self.ride.window), 0)

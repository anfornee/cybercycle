"""Synthetic line comparisons with no game files or live devices."""

import math
import unittest

from experiments.compare_lines import smooth


class GentleLine(unittest.TestCase):
	def test_straight_and_stacked_passes_stay_separate(self):
		road = [(i, 0, 0) for i in range(40)]
		radius = 64 / math.tau
		path = road + [(39 + radius * math.sin(i/radius), radius * (1-math.cos(i/radius)), 6*i/64)
			for i in range(1, 65)] + [(40 + i, 0, 6) for i in range(40)]
		result = smooth(path)
		for a, b in zip(path, result):
			self.assertLessEqual(math.dist(a, b), 0.100001)
		self.assertEqual([p[2] for p in result], [p[2] for p in path])

	def test_bounded_and_reversible(self):
		path = [(i, 0.03 * (-1)**i, i/10) for i in range(30)]
		before = path[:]
		result = smooth(path)
		self.assertEqual(path, before)
		self.assertEqual(result[:2], path[:2])
		self.assertEqual(result[-2:], path[-2:])
		self.assertEqual(result, smooth(path[::-1])[::-1])
		self.assertLessEqual(max(math.dist(a, b) for a, b in zip(path, result)), 0.100001)
		self.assertLess(abs(result[15][1]), 0.03)

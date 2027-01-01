"""Synthetic three-leg ride with an interruption and alignment-only capture."""
import unittest
import tempfile
from pathlib import Path
from importlib.util import find_spec
from experiments.ride_fit import Recorder, combine, export, verify


class RecoveryTest(unittest.TestCase):
	def test_overlap_gap_alignment_and_zero(self):
		def point(t, distance, height):
			return dict(utc=t, distance=distance, altitude=height, power=0, cadence=0)

		rows = list(combine([
			[point(1, 0, 10), point(2, 5, 12)],
			[],
			[point(2, 500, 900), point(4, 600, 300), point(5, 607, 301)],
			[point(6, 0, 0), point(7, 4, 1)],
		], {2: dict(power=999), 3: dict(power=100)}))
		self.assertEqual([r.get("distance") for r in rows], [0,5,None,5,12,12,16])
		self.assertEqual(rows[1]["power"], 0)
		self.assertNotIn("altitude", rows[2])
		self.assertNotEqual(rows[4]["segment"], rows[5]["segment"])
		with self.assertRaises(ValueError):
			list(combine([[point(5,0,0), point(4,2,0)]], {}))

	@unittest.skipUnless(find_spec("garmin_fit_sdk"), "FIT SDK")
	def test_three_hours_and_interrupted_tail(self):
		with tempfile.TemporaryDirectory() as folder:
			rec = Recorder(Path(folder), [(0,0,1), (1,0,1)])
			for second in range(10801):
				if second == 1900:
					rec.pause()
				rec.sample(1700000000 + second, second, 200 if second % 2 else 0, 80, 1, 0)
			with rec.path.open("ab") as stream:
				stream.write(b'{"utc":')
			before = rec.path.read_bytes()
			result = export(rec.path, recover_tail=True)
			session = verify(result.read_bytes(), 10801)["session_mesgs"][0]
			self.assertEqual(session["total_elapsed_time"], 10800)
			self.assertEqual(session["total_timer_time"], 10799)
			self.assertEqual(session["total_work"], 1080000)
			self.assertEqual(session["total_calories"], 1076)
			self.assertEqual(rec.path.read_bytes(), before)

import tempfile
import unittest
from pathlib import Path
from importlib.util import find_spec
from experiments.ride_fit import Recorder


class RideFileTest(unittest.TestCase):
	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.root = Path(folder.name)
		self.ride = Recorder(self.root, [[0,0,i] for i in range(20)])
		self.ride.sample(1760000000, 0, 0, 70, 2, 0)
		self.ride.sample(1760000001, 2, None, None, 2, 1)

	def test_confirm_only_after_pause_and_keep_local_data(self):
		self.ride.panel(self.root)
		panel = self.root / "finish.txt"
		self.assertFalse(panel.exists())
		self.ride.pause(True)
		self.ride.panel(self.root)
		self.assertIn("Route complete", panel.read_text())
		(self.root / "save-fit.txt").write_text("wrong-ride")
		self.ride.panel(self.root)
		self.assertFalse(list(self.root.glob("*.fit")))
		self.assertTrue(self.ride.path.exists())

	@unittest.skipUnless(find_spec("garmin_fit_sdk") and find_spec("fitdecode"), "Optional FIT dependencies")
	def test_round_trip_with_pause_and_missing_power(self):
		import fitdecode
		self.ride.pause()
		self.ride.sample(1760000010, 8, 190, 82, 4, 1)
		self.ride.sample(1760000011, 10, 200, 84, 4, 2)
		self.ride.pause(True)
		self.ride.panel(self.root)
		source = self.ride.path
		(self.root / "save-fit.txt").write_text(source.stem)
		self.ride.panel(self.root)
		self.assertTrue(source.exists())
		with fitdecode.FitReader(source.with_suffix(".fit"), check_crc=fitdecode.CrcCheck.RAISE) as stream:
			messages = [m for m in stream if isinstance(m, fitdecode.FitDataMessage)]
		records = [m for m in messages if m.name == "record"]
		self.assertEqual([m.get_value("power", fallback=None) for m in records], [0, None, 190, 200])
		self.assertTrue(all(not m.has_field("position_lat") and not m.has_field("position_long") for m in records))
		session = next(m for m in messages if m.name == "session")
		self.assertEqual(session.get_value("total_distance"), 4)
		self.assertEqual(session.get_value("total_ascent"), 4)
		self.assertEqual(session.get_value("total_timer_time"), 2)
		self.assertEqual(session.get_value("total_elapsed_time"), 11)
		self.assertEqual(session.get_value("sub_sport"), "virtual_activity")

	def test_navigator_projection_uses_world_meters(self):
		from experiments.ride_fit import virtual_position
		point = virtual_position(182.2672, -2521.2869)
		self.assertAlmostEqual(point["position_lat"] * 180 / 2**31, -.0226491, places=6)
		self.assertAlmostEqual(point["position_long"] * 180 / 2**31, .0016373, places=6)
		self.assertEqual(virtual_position(0, 0), {"position_lat": 0, "position_long": 0})

	@unittest.skipUnless(find_spec("garmin_fit_sdk") and find_spec("fitdecode"), "Optional FIT dependencies")
	def test_virtual_track_round_trip(self):
		import fitdecode
		from experiments.ride_fit import export
		self.ride.sample(1760000002, 3, 125, 82, 3, 2, (182.2672, -2521.2869))
		with fitdecode.FitReader(export(self.ride.path), check_crc=fitdecode.CrcCheck.RAISE) as stream:
			messages = [m for m in stream if isinstance(m, fitdecode.FitDataMessage)]
		identity = next(m for m in messages if m.name == "file_id")
		self.assertEqual(identity.get_value("product_name"), "CyberCycle")
		records = [m for m in messages if m.name == "record"]
		self.assertFalse(records[0].has_field("position_lat"))
		self.assertAlmostEqual(records[-1].get_value("position_lat") * 180 / 2**31, -.0226491, places=6)
		self.assertAlmostEqual(records[-1].get_value("position_long") * 180 / 2**31, .0016373, places=6)

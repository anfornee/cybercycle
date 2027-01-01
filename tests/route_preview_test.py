import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments import route_preview, route_trial


class SelectorTest(unittest.TestCase):
	def setUp(self):
		temp = tempfile.TemporaryDirectory()
		self.addCleanup(temp.cleanup)
		self.directory = Path(temp.name)
		self.road = [[i, 0, i * 0.1] for i in range(21)]
		self.original = self.directory / "original.json"
		self.target = self.directory / "next course.json"
		self.original.write_text(json.dumps({"version": 1, "path": self.road}))
		self.target.write_text(json.dumps({"version": 1, "path": self.road[::-1]}))
		folders = patch.object(route_preview, "folders", return_value=[self.directory])
		folders.start()
		self.addCleanup(folders.stop)

	def send(self, command, current=True, riding=False):
		(self.directory / "selector-request.txt").write_text("42 " + command + "\n")
		result = route_trial.process_ui_request(self.directory, self.original if current else None,
			self.road, riding=riding)
		self.reply = (self.directory / "selector-response.txt").read_text().splitlines()
		self.assertTrue(self.reply[0].startswith("42 "))
		return result

	def test_save_latest_while_parked(self):
		with patch.object(route_trial, "Path", side_effect=lambda name: self.directory / name):
			self.send("save Bridge")
			self.assertIn("captures.txt not found", self.reply[0])
			(self.directory / "captures.txt").write_text("".join(
				f"CCPose {i/10} {i*6} 0 0 1 0 0\n" for i in range(3)))
			self.send("save ../other")
			self.assertIn("Invalid route name", self.reply[0])
			self.send("save Bridge", riding=True)
			self.assertIn("End the route trial", self.reply[0])
			self.assertEqual(self.send("save Bridge-1", current=False), (None, self.road))
			self.assertIn("42 saved Saved route Bridge-1.json", self.reply[0])
			dest = self.directory / "exports" / "Bridge-1.json"
			self.assertTrue(json.loads(dest.read_text())["path"])
			self.send("save Bridge-1")
			self.assertIn("already exists", self.reply[0])
			self.assertEqual(self.send("save Hill"), (self.original, self.road))
			self.assertIn("42 saved Saved route Hill.json", self.reply[0])

	def test_browse_then_confirm(self):
		self.assertEqual(self.send("browse"), (self.original, self.road))
		self.assertEqual(self.reply[0], "42 ride 2")
		name, key, length, gain, *samples = self.reply[1].split("\t")
		self.assertEqual(name, self.target.name)
		self.assertEqual(float(length), 20)
		self.assertEqual(float(gain), 0)
		self.assertEqual(samples[-1], "20.000,-2.000,-20.000,0.000")
		self.assertEqual(self.send(f"select {key} {name}"), (self.target, self.road[::-1]))
		self.assertEqual(self.reply[0], f"42 ok {name}")

	def test_capture_only_does_not_start_trial(self):
		self.send("browse", current=False)
		self.assertEqual(self.reply[0], "42 capture 2")
		name, key = self.reply[1].split("\t")[:2]
		self.assertEqual(self.send(f"select {key} {name}", current=False), (None, self.road))
		self.assertIn("ok", self.reply[0])

	def test_cannot_promote_a_capture_confirmation_to_a_ride(self):
		self.send("browse", current=False)
		name, key = self.reply[1].split("\t")[:2]
		self.assertEqual(self.send(f"select {key} {name}"), (self.original, self.road))
		self.assertIn("error", self.reply[0])

	def test_stale_active_and_changed_requests(self):
		key = route_preview.fingerprint(self.target)
		request = f"select {key} {self.target.name}"
		with patch.object(route_preview.time, "time", return_value=9999999999):
			self.assertEqual(self.send(request), (self.original, self.road))
			self.assertIn("error", self.reply[0])
		self.assertEqual(self.send(request, riding=True), (self.original, self.road))
		self.assertIn("error", self.reply[0])
		self.target.write_text("{}")
		self.assertEqual(self.send(request), (self.original, self.road))
		self.assertIn("error", self.reply[0])
		self.send("browse")
		self.assertEqual(self.reply[0], "42 ride 1")

	def test_bounded_samples_preserve_endpoint_and_extrema(self):
		points = [(i, 0, math.sin(i / 12)) for i in range(30001)]
		row = route_preview.preview_row(self.target, points)
		name, key, distance, gain, *samples = row.split("\t")
		self.assertEqual(float(distance), 30000)
		self.assertLessEqual(len(samples), 578)
		self.assertEqual(samples[0], "0.000,0.000,0.000,0.000")
		self.assertEqual(float(samples[-1].split(",")[0]), 30000)
		self.assertAlmostEqual(float(gain), route_trial.route_totals(points)[1], places=3)
		self.assertEqual(max(float(row.split(",")[1]) for row in samples), 1.0)

	def test_no_idle_library_scan(self):
		with patch.object(route_trial, "_route_library", side_effect=AssertionError):
			self.assertEqual(route_trial.process_ui_request(self.directory, None, []), (None, []))

	def test_lap_choice_is_parked_verified_and_remembered(self):
		points = [[30*math.cos(i*math.tau/200), 30*math.sin(i*math.tau/200), 0] for i in range(200)]
		points.append(points[0])
		self.target.write_text(json.dumps(dict(version=1, path=points, loop=dict(closed=True))))
		with patch.object(route_trial.run_trial, "loop_forever", False, create=True):
			self.send("browse")
			name, key = self.reply[1].split("\t")[:2]
			self.assertTrue(self.reply[1].endswith("laps=off"))
			self.assertNotIn("laps=",self.reply[2])
			self.send(f"repeat {key} {name}", riding=True)
			self.assertIn("error",self.reply[0])
			self.assertFalse(route_trial.run_trial.loop_forever)
			self.assertEqual(self.send(f"repeat {key} {name}")[0],self.target)
			self.assertIn("Infinite laps ON",self.reply[0])
			self.assertTrue(route_trial.run_trial.loop_forever)
			self.send("browse")
			self.assertTrue(self.reply[1].endswith("laps=on"))
			self.send(f"once {key} {name}")
			self.assertFalse(route_trial.run_trial.loop_forever)
			self.assertEqual((self.directory/"ui-lap-mode.txt").read_text().strip(),"off")
			self.send("browse", current=False)
			self.assertNotIn("laps=",self.reply[1])
			self.send(f"repeat {route_preview.fingerprint(self.target,'capture')} {name}", current=False)
			self.assertIn("error",self.reply[0])
			self.send(f"repeat {route_preview.fingerprint(self.original)} original.json")
			self.assertIn("error",self.reply[0])

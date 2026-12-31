import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from experiments.ride_fit import Recorder
from experiments.ride_history import action, catalog, summary


class HistoryTest(unittest.TestCase):
	def setUp(self):
		temp = tempfile.TemporaryDirectory()
		self.addCleanup(temp.cleanup)
		self.root = Path(temp.name)
		self.folder = self.root / "rides"
		self.folder.mkdir()
		self.messages = []

	def ride(self, complete=None):
		recorder = Recorder(self.folder, [[0, 0, 10]] * 10, "Hill")
		recorder.sample(1760000000, 0, None, 72, 3, 1)
		recorder.sample(1760000001, 3, 100, 71, 3, 1)
		path = recorder.path
		if complete is not None:
			recorder.pause(complete)
			(self.root / "save-fit.txt").write_text(path.stem + " local")
			recorder.panel(self.root)
			self.assertEqual((self.root / "finish-job.txt").read_text(), path.stem + " local!")
		return path

	@patch("experiments.ride_history.upload")
	def test_finish_and_interruption(self, send):
		for mode, expected in ((True, "completed"), (False, "partial"), (None, "interrupted")):
			path = self.ride(mode)
			self.assertIn(expected, summary(path))
			if mode is None:
				with path.open("a") as stream:
					stream.write('{"utc":')
			before = path.read_bytes()
			action(path, "local", self.messages.append)
			self.assertTrue(path.with_suffix(".fit").exists(), self.messages)
			self.assertEqual(before, path.read_bytes())
		send.assert_not_called()

	@patch("experiments.ride_history.upload")
	def test_timeout_and_restart(self, send):
		path = self.ride(False)
		send.side_effect = [TimeoutError(), "https://example.org/rides/123"]
		action(path, "upload", self.messages.append)
		self.assertIn("retry", self.messages[-1])
		data = path.with_suffix(".fit").read_bytes()
		action(path, "upload", self.messages.append)
		self.assertEqual([call.args[0] for call in send.call_args_list], [data, data])
		self.assertIn("uploaded", summary(path))
		action(path, "view", self.messages.append)
		self.assertIn("/rides/123", self.messages[-1])
		action(path, "upload", self.messages.append)
		self.assertEqual(send.call_count, 2)

	@patch("experiments.ride_history.upload")
	def test_restore_finish_without_replaying_jobs(self, send):
		from experiments.ride_fit import finish_status
		from experiments.ride_history import restore_finish
		path = self.ride(False)
		panel = self.root / "finish.txt"

		def show(message):
			finish_status(self.root, path, message)

		def restart(expected):
			panel.write_text("stale")
			restore_finish(self.root, self.folder)
			self.assertIn(expected, panel.read_text())

		restart("Export failed")
		from experiments.ride_fit import retry_panel
		with patch("experiments.ride_fit.write_panel", side_effect=PermissionError()):
			action(path, "local", show)
		retry_panel(self.root)
		self.assertIn("FIT saved locally", panel.read_text())
		restart("FIT saved locally | Tudo upload not requested")
		show("FIT saved locally | Uploading to Tudo...")
		restart("unconfirmed")
		send.assert_not_called()
		send.side_effect = [TimeoutError(), "https://example.org/rides/123"]
		action(path, "upload", show)
		restart("Tudo unconfirmed (TimeoutError)")
		action(path, "upload", show)
		restart("Tudo uploaded")
		self.assertEqual(send.call_count, 2)
		newer = self.ride(False)
		show("Late result")
		self.assertIn(newer.stem, panel.read_text())
		restart("Export failed")

	def test_legacy_and_bad_original(self):
		capture = self.root / "old-captures.txt"
		capture.write_text("CCPose 2.5 unmounted")
		self.assertIn("summary only", summary(capture))
		path = self.ride()
		fit = path.with_suffix(".fit")
		fit.write_bytes(b"bad")
		action(path, "upload", self.messages.append)
		self.assertEqual(fit.read_bytes(), b"bad")
		self.assertTrue(path.exists())
		self.assertTrue(any(source == capture for source, _ in catalog(self.folder).values()))

	def test_legacy_file_clock_and_last_trial(self):
		import os
		from experiments.ride_history import reconstruct
		path = self.root / "old-route-results.txt"
		path.write_text("Trial earlier\n2 900\nTrial live=True | t progress\n1 2\n3 10\n")
		os.utime(path, (1760000000, 1760000000))
		rows = reconstruct(path)
		self.assertEqual([row["utc"] for row in rows], [1759999998, 1760000000])
		self.assertEqual([row["distance"] for row in rows], [2, 10])
		self.assertTrue(all("power" not in row and "cadence" not in row for row in rows))
		action(path, "local", self.messages.append)
		self.assertTrue(path.with_suffix(".fit").exists(), self.messages)

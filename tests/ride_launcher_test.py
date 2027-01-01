import json
from contextlib import chdir
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from experiments import ride_launcher as launcher, route_trial


class PickerTest(unittest.TestCase):
	def test_restart(self):
		with tempfile.TemporaryDirectory() as temp, chdir(temp):
			root = Path(temp)
			private = root / "local-data"
			private.mkdir()
			exports = root / "exports"
			for folder, height in [(exports, 1), (private, 0), (private, 0)]:
				folder.mkdir(exist_ok=True)
				target = folder / "6th-street.json"
				points = [[i, 0, height] for i in range(13)]
				target.write_text(json.dumps({"version": 1, "path": points}))
				with (
					patch.multiple(launcher, repo=root, private=private, tk=Mock(), ctypes=Mock(),
						prepare_mode=Mock(return_value=True), check=Mock(return_value=route_trial.load_route), game_pid=Mock(return_value=123),
						choose_mode=Mock(return_value="ride")),
					patch.object(launcher.sys, "argv", ["ride_launcher.py"]),
					patch.object(launcher.filedialog, "askopenfilename", return_value=str(target)) as picker,
					patch.object(launcher.simpledialog, "askstring", return_value=None),
					patch.object(route_trial, "load_route", wraps=route_trial.load_route) as load,
				):
					launcher.check.return_value = load
					launcher.main()
					if folder == private:
						picker.assert_not_called()
					else:
						picker.assert_called_once()
					load.assert_called_once_with(target)
					for command in launcher.commands(target, "123", "", root / "test.log", 456):
						self.assertIn(target, command)
					self.assertEqual(route_trial.load_route(target), points)


class PeacefulTest(unittest.TestCase):
	def setUp(self):
		temp = tempfile.TemporaryDirectory()
		self.addCleanup(temp.cleanup)
		root = Path(temp.name)
		mods = root / "bin/x64/plugins/cyber_engine_tweaks/mods"
		self.state = mods / "NightCityGhostMode/ghost_mode_state.dat"
		self.active = root / "r6/tweaks/disablecarchasesrandom.yaml"
		for path in (self.state, self.active):
			path.parent.mkdir(parents=True)
		self.state.write_bytes(b"OFF\n")
		self.active.write_bytes(b"example")
		self.enterContext(patch.object(launcher, "mods", mods))
		self.game = self.enterContext(patch.object(launcher, "running_game", return_value=""))

	def test_mixed_and_roundtrip(self):
		self.assertEqual(launcher.peaceful_status(), "Mixed")
		for enabled in (False, False, True, True):
			launcher.apply_peaceful(enabled)
			self.assertEqual(launcher.peaceful_status(), "On" if enabled else "Off")
		self.assertEqual(self.active.read_bytes(), b"example")

	def test_busy_and_failed_write(self):
		launcher.apply_peaceful(False)
		self.game.return_value = "123"
		with self.assertRaises(RuntimeError):
			launcher.apply_peaceful(True)
		self.assertEqual(launcher.peaceful_status(), "Off")
		self.game.return_value = ""
		with patch.object(launcher, "save_ghost", side_effect=PermissionError), self.assertRaises(PermissionError):
			launcher.apply_peaceful(True)
		self.assertEqual(launcher.peaceful_status(), "Off")

	def test_pre_game_modes_and_running_game(self):
		with patch.object(launcher, "messagebox") as dialogs:
			for mode in ("capture", "ride"):
				self.game.return_value = ""
				self.assertFalse(launcher.prepare_mode(None, "play"))
				self.assertEqual(launcher.peaceful_status(), "Off")
				self.game.return_value = "123"
				self.assertFalse(launcher.prepare_mode(None, mode))
				self.assertEqual(launcher.peaceful_status(), "Off")
				self.game.return_value = ""
				self.assertFalse(launcher.prepare_mode(None, mode))
				self.assertEqual(launcher.peaceful_status(), "On")
				self.game.return_value = "123"
				self.assertFalse(launcher.prepare_mode(None, "play"))
				self.assertTrue(launcher.prepare_mode(None, mode))
			dialogs.showerror.assert_not_called()

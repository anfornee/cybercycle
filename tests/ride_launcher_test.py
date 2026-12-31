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
			for folder, height in [(private, 0), (exports, 1), (private, 0)]:
				folder.mkdir(exist_ok=True)
				target = folder / "6th-street.json"
				points = [[i, 0, height] for i in range(13)]
				target.write_text(json.dumps({"version": 1, "path": points}))
				with (
					patch.multiple(launcher, repo=root, private=private, tk=Mock(), ctypes=Mock(),
						check=Mock(return_value=route_trial.load_route), game_pid=Mock(return_value=123),
						choose_mode=Mock(return_value="ride")),
					patch.object(launcher.sys, "argv", ["ride_launcher.py"]),
					patch.object(launcher.filedialog, "askopenfilename", return_value=str(target)) as picker,
					patch.object(launcher.simpledialog, "askstring", return_value=None),
					patch.object(route_trial, "load_route", wraps=route_trial.load_route) as load,
				):
					launcher.check.return_value = load
					launcher.main()
					self.assertEqual(picker.call_args.kwargs["initialdir"], private)
					self.assertEqual(picker.call_args.kwargs["initialfile"], "6th-street.json")
					load.assert_called_once_with(target)
					for command in launcher.commands(target, "123", "", root / "test.log", 456):
						self.assertIn(target, command)
					self.assertEqual(route_trial.load_route(target), points)

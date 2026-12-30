"""Foreground-only Cyberpunk steering trial. Pair mode permits one opposing tap."""

import ctypes
from ctypes import wintypes
from pathlib import Path
import math
import sys
import time

def pulse(send, focused, wait, steer, ticks=12):
	if not focused():
		return False
	try:
		send(steer)
		for _ in range(ticks):
			wait(0.01)
			if not focused():
				return False
	finally:
		send(0.0)
	return True


def stamp(path):
	try:
		return path.stat().st_mtime_ns
	except FileNotFoundError:
		return 0


def valid_request(message, direction):
	fields = message.split()
	if len(fields) != 2 or fields[0] not in ("left", "right"):
		return False
	if direction != "route" and fields[0] != direction:
		return False
	try:
		if direction == "route":
			return 4 <= float(fields[1]) <= 9
		return 1 <= float(fields[1]) <= 12
	except ValueError:
		return False


def recovery_ticks(speed, inward, remaining):
	"""Use the V13 fit only near the measured speed and approach angles."""
	if not (3 <= speed <= 11 and 0.035 <= inward <= 0.12 and 0 < remaining < 2):
		raise ValueError("Invalid recovery geometry")
	if not 8 <= speed <= 9:
		return 10
	# Aim to close the remaining gap over the 2.58 s comparison horizon.
	# Both V13 runs together removed about 0.30 degrees per 10 ms tick.
	target = math.atan(remaining / (speed * 2.58))
	turn = math.degrees(math.atan(inward) - target)
	return min(14, max(10, round(turn / 0.30)))


def game_window(pid, *, connect_pad=False):
	if pid <= 0:
		raise ValueError("Expected the running game PID")
	user = ctypes.WinDLL("user32", use_last_error=True)
	user.GetForegroundWindow.restype = wintypes.HWND
	user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
	user.GetAsyncKeyState.restype = ctypes.c_short
	try:
		import vgamepad as vg
	except ImportError:
		vg = None
	if connect_pad and not vg:
		raise RuntimeError("Live QZ requires vgamepad")
	gamepad = vg.VX360Gamepad() if connect_pad else None
	pressed = {"left": False, "right": False}

	def focused():
		owner = wintypes.DWORD()
		user.GetWindowThreadProcessId(user.GetForegroundWindow(), ctypes.byref(owner))
		return owner.value == pid

	def held(key):
		if key == 0x1B:
			return bool(user.GetAsyncKeyState(key) & 0x8000)
		if key not in (0x41, 0x44):
			return False
		return bool(user.GetAsyncKeyState(key) & 0x8000)

	def send(steer, throttle=None, brake=None):
		nonlocal gamepad
		value = max(-1.0, min(1.0, float(steer)))
		trigger = 0.0 if throttle is None else max(0.0, min(1.0, float(throttle)))
		left_trigger = 0.0 if brake is None else max(0.0, min(1.0, float(brake)))
		if vg:
			if (abs(value) > 0.01 or trigger > 0.01) and gamepad is None:
				gamepad = vg.VX360Gamepad()
			if gamepad:
				gamepad.left_joystick_float(x_value_float=value, y_value_float=0.0)
				gamepad.right_trigger_float(trigger)
				gamepad.left_trigger_float(left_trigger)
				gamepad.update()
				return
		left_down = value <= -0.08
		right_down = value >= 0.08
		if left_down != pressed["left"]:
			user.keybd_event(0x41, 0x1e, 0 if left_down else 2, 0)
			pressed["left"] = left_down
		if right_down != pressed["right"]:
			user.keybd_event(0x44, 0x20, 0 if right_down else 2, 0)
			pressed["right"] = right_down

	def reset():
		send(0.0, 0.0, 0.0)

	return focused, held, send, reset


def run(pid, path, direction, check_only=False):
	focused, held, send_key, reset = game_window(pid)
	deadline = time.monotonic() + 300
	started = time.time_ns()
	old = stamp(path)
	print("Trigger check only" if check_only else f"{direction} steering pulse armed", flush=True)
	opposite = None
	while time.monotonic() < deadline:
		if opposite and (not focused() or any(held(k) for k in (0x41, 0x44, 0x53, 0x20))):
			print("Recovery cancelled: focus or manual override.")
			reset()
			return
		modified = stamp(path)
		if modified > max(old, started):
			try:
				message = path.read_text(encoding="ascii")
			except PermissionError:
				time.sleep(0.01)
				continue
			if not message and time.time_ns() - modified < 200_000_000:
				time.sleep(0.01)
				continue
			if direction == "pair":
				prefix = "return-" if opposite else "start-"
				if not message.startswith(prefix):
					print("Cancelled: unexpected pulse phase.")
					reset()
					return
				message = message.removeprefix(prefix)
				expected = opposite or "route"
			else:
				expected = direction
			fields = message.split()
			ticks = 12
			if opposite:
				if len(fields) != 4:
					print("Cancelled: missing recovery geometry.")
					reset()
					return
				try:
					ticks = recovery_ticks(*map(float, fields[1:]))
				except ValueError:
					print("Cancelled: invalid recovery geometry.")
					reset()
					return
				message = " ".join(fields[:2])
			if not valid_request(message, expected) or not 0 <= time.time_ns() - modified <= 200_000_000:
				print("Cancelled: invalid or stale request.")
				reset()
				return
			if not focused():
				print("Cancelled: game out of focus.")
				reset()
				return
			if check_only:
				print("Trigger verified. No steering sent.")
				reset()
				return
			if held(0x41) or held(0x44):
				print("Cancelled: keyboard steering or braking active.")
				reset()
				return
			selected = message.split()[0]
			steer = 1.0 if selected == "right" else -1.0

			if not pulse(send_key, focused, time.sleep, steer, ticks):
				print("Cancelled: game focus changed.")
				reset()
				return
			print(f"{selected} pulse released ({ticks * 10} ms requested).", flush=True)
			if direction != "pair" or opposite:
				reset()
				return
			opposite = "right" if selected == "left" else "left"
			old = modified
			deadline = time.monotonic() + 2.1
		time.sleep(0.01)
	reset()
	print("Recovery window closed." if opposite else "Expired without a pulse.")


if __name__ == "__main__":
	if len(sys.argv) != 5 or sys.argv[3] not in ("--check", "--pulse") or sys.argv[4] not in ("left", "right", "route", "pair"):
		raise SystemExit("Usage: steering_pulse.py GAME_PID MOD_DIRECTORY --check|--pulse left|right|route|pair")
	request = Path(sys.argv[2]) / "pulse-request.txt"
	run(int(sys.argv[1]), request, sys.argv[4], check_only=sys.argv[3] == "--check")

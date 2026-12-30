"""Distance-based motorcycle steering. Offline simulation by default."""

from collections import deque
from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import math
import socket
import struct
import threading
import sys
import time
from urllib.parse import urlparse

import websocket

if __package__:
	from . import steering_pulse
else:
	import steering_pulse


FIRST_SECTION = 225
PARKED_CLOCK_RESYNC_MAX = 30
MAX_SAMPLE_AGE = 0.3
TELEMETRY_TIMEOUT = 0.8

# Hybrid steering controller tuning (live-edit friendly)
BASE_LOOKAHEAD = 4.0
SPEED_LOOKAHEAD_MULTIPLIER = 0.45
MIN_LOOKAHEAD = 4.0
MAX_LOOKAHEAD = 25.0

BASE_GRACE_ANGLE = 0.03
SPEED_GRACE_SCALE = 0.0015

KP = 5.2
KD = 0.6
HIGH_SPEED_DAMPING = 0.05

MAX_STICK_RATE = 2.5
STICK_SMOOTHNESS = 8.0

STICK_DEADBAND = 0.06
MAX_TICKS = 22
HARD_SIDE = 1.9
GAMEPAD_X_SIGN = -1.0

LATERAL_ASSIST_STRENGTH = 5.5
YAW_ASSIST_STRENGTH = 4.4
MAX_ALLOWED_DRIFT = 0.5
ENABLE_CORNER_SPEED_CAP = False
MAX_CORNER_SPEED = 12.5

QZ_GRADE_DEADBAND = 0.5
QZ_GRADE_RATE_LIMIT = 1.0
CRUISE_TRIGGER = 0.22
QZ_STALE_SECONDS = 2.0
QZ_MIN_PEDAL_SPEED_KPH = 0.8
QZ_MIN_PEDAL_WATTS = 8.0
SPEED_CTRL_THROTTLE_BASE = 0.15
SPEED_CTRL_THROTTLE_KP = 0.12
SPEED_CTRL_BRAKE_GAIN = 0.35
SPEED_CTRL_BRAKE_MAX = 0.8

DIRCON_BIKE_UUID = bytes.fromhex("00002ad200001000800000805f9b34fb")
DIRCON_SIM_UUID = bytes.fromhex("00002ad900001000800000805f9b34fb")


def clamp(value, low, high):
	return max(low, min(high, value))


class StopTrial(Exception):
	pass


@dataclass
class Pose:
	x: float
	y: float
	z: float
	yaw: float
	speed: float


@dataclass
class TelemetryState:
	route_distance: float
	current_elevation: float
	smoothed_grade_percent: float
	ground_speed_mps: float


class QZBridge:
	def __init__(self, url):
		self.url = url
		self.scheme = ""
		self.host = ""
		self.port = 0
		self.ws = None
		self.sock = None
		self.thread = None
		self.lock = threading.Lock()
		self.latest = None
		self.last_grade = None
		self.last_grade_at = 0.0
		self._parse_url()

	def _parse_url(self):
		parsed = urlparse(self.url)
		self.scheme = (parsed.scheme or "").lower()
		self.host = parsed.hostname or ""
		if self.scheme == "dircon":
			self.port = parsed.port or 36866

	def start(self):
		if not self.url:
			return
		if self.scheme == "dircon":
			self.thread = threading.Thread(target=self._run_dircon, daemon=True)
			self.thread.start()
			return
		def on_message(_, message):
			try:
				data = json.loads(message)
			except ValueError:
				return
			workout = data.get("content") if data.get("msg") == "workout" else data
			if isinstance(workout, dict):
				with self.lock:
					self.latest = {"t": time.monotonic(), "speed": workout.get("speed"), "watts": workout.get("watts")}
		def on_open(ws):
			self.ws = ws
		app = websocket.WebSocketApp(self.url, on_open=on_open, on_message=on_message)
		self.thread = threading.Thread(target=app.run_forever, daemon=True)
		self.thread.start()

	def _run_dircon(self):
		if not self.host:
			return
		try:
			sock = socket.create_connection((self.host, self.port), timeout=3)
		except OSError as error:
			print(f"DirCon connect failed: {error}", flush=True)
			return
		sock.settimeout(1.0)
		self.sock = sock
		print(f"DirCon connected {self.host}:{self.port}", flush=True)
		pending = b""
		try:
			sock.sendall(bytes([1, 5, 1, 0, 0, 17]) + DIRCON_BIKE_UUID + bytes([1]))
			while True:
				try:
					chunk = sock.recv(4096)
				except socket.timeout:
					continue
				if not chunk:
					break
				pending += chunk
				while len(pending) >= 6:
					end = 6 + int.from_bytes(pending[4:6], "big")
					if len(pending) < end:
						break
					frame, pending = pending[:end], pending[end:]
					if frame[0] != 1 or frame[1] != 6 or frame[3] != 0 or frame[6:22] != DIRCON_BIKE_UUID:
						continue
					if end < 34 or int.from_bytes(frame[22:24], "little") != 0x264:
						continue
					with self.lock:
						self.latest = {
							"t": time.monotonic(),
							"speed": int.from_bytes(frame[24:26], "little") / 100.0,
							"cadence": int.from_bytes(frame[26:28], "little") / 2.0,
							"watts": struct.unpack("<h", frame[30:32])[0],
						}
		except OSError as error:
			print(f"DirCon stream error: {error}", flush=True)
		finally:
			try:
				sock.close()
			except OSError:
				pass
			if self.sock is sock:
				self.sock = None
			print("DirCon disconnected", flush=True)

	def throttle(self):
		sample = self.sample()
		if not sample or not sample["fresh"]:
			return None
		speed = sample["speed_kph"] if sample["speed_kph"] is not None else 0.0
		watts = sample["watts"] if sample["watts"] is not None else 0.0
		return clamp(max(speed / 40.0, watts / 320.0), 0.0, 1.0)

	def sample(self):
		with self.lock:
			row = self.latest
		if not row:
			return None
		age = time.monotonic() - row["t"]
		speed_kph = row["speed"] if isinstance(row.get("speed"), (int, float)) and row.get("speed") >= 0 else None
		watts = row["watts"] if isinstance(row.get("watts"), (int, float)) and row.get("watts") >= 0 else None
		cadence = row["cadence"] if isinstance(row.get("cadence"), (int, float)) and row.get("cadence") >= 0 else None
		pedaling = (speed_kph is not None and speed_kph >= QZ_MIN_PEDAL_SPEED_KPH) or (watts is not None and watts >= QZ_MIN_PEDAL_WATTS)
		if speed_kph is not None:
			target_speed_mps = speed_kph / 3.6
		elif watts is not None:
			target_speed_mps = clamp(watts * 0.03, 0.0, 12.0)
		else:
			target_speed_mps = 0.0
		return {
			"fresh": age <= QZ_STALE_SECONDS,
			"age": age,
			"speed_kph": speed_kph,
			"watts": watts,
			"cadence": cadence,
			"pedaling": pedaling,
			"target_speed_mps": target_speed_mps,
		}

	def push_grade(self, grade):
		now = time.monotonic()
		if self.last_grade is not None and abs(grade - self.last_grade) < QZ_GRADE_DEADBAND:
			return
		if now - self.last_grade_at < QZ_GRADE_RATE_LIMIT:
			return
		self.last_grade = grade
		self.last_grade_at = now
		if self.scheme == "dircon":
			if not self.sock:
				return
			encoded = int(clamp(round(grade * 100), -2000, 2000))
			payload = struct.pack("<hhBB", 0, encoded, 0, 0)
			frame = bytes([1, 5, 1, 0, 0, 16 + len(payload)]) + DIRCON_SIM_UUID + payload
			try:
				self.sock.sendall(frame)
			except OSError:
				pass
			return
		if not self.ws:
			return
		try:
			self.ws.send(json.dumps({"msg": "change_resistance", "content": {"grade": round(grade, 2)}}))
		except Exception:
			pass


def load_route(file):
	data = json.loads(Path(file).read_text(encoding="utf8"))
	points = data["path"]
	if data["version"] != 1 or not 13 <= len(points) <= 30001:
		raise ValueError("Expected a distance-sampled V1 course")
	for i, point in enumerate(points):
		if len(point) != 3 or not all(math.isfinite(x) for x in point):
			raise ValueError("Invalid route position")
		if i and not (0.75 <= math.dist(point[:2], points[i-1][:2]) <= 1.01
				and abs(point[2] - points[i-1][2]) < 0.6):
			raise ValueError(f"Gap or tight reversal near {i}")
	return points


def at(points, distance):
	i = min(int(distance), len(points) - 2)
	return tuple(a + (distance - i) * (b - a) for a, b in zip(points[i], points[i + 1]))


class Follower:
	"""Project locally and aim ahead. Positive XY headings are left."""
	def __init__(self, points):
		self.points = points
		self.progress = 0
		self.started = False
		self.last_side = None
		self.last_time = None
		self.prev_effective_error = 0
		self.current_stick = 0
		self.telemetry = None

	def step(self, pose, now):
		if not (pose.speed >= 0.5 and all(math.isfinite(v) for v in vars(pose).values())):
			raise StopTrial("Speed outside trial range")
		fx, fy = math.cos(pose.yaw), math.sin(pose.yaw)
		best = None
		base = int(self.progress)
		# A local search prevents shortcuts to another leg at a crossing.
		limit = base + 6 if self.started else 60
		for i in range(max(0, base - 2), min(limit, len(self.points) - 1)):
			x, y, z = self.points[i]
			bx, by, bz = self.points[i + 1]
			ux, uy = bx - x, by - y
			length = math.hypot(ux, uy)
			tx, ty = ux / length, uy / length
			dot = (ux * fx + uy * fy) / length
			if dot < 0.94:
				continue
			dx, dy = pose.x - x, pose.y - y
			fraction = min(1, max(0, (dx * ux + dy * uy) / length**2))
			cx, cy = x + fraction * ux, y + fraction * uy
			height = abs(pose.z - z - fraction * (bz - z))
			if height > 1.5:
				continue
			error = math.hypot(dx - fraction * ux, dy - fraction * uy)
			if best is None or error < best[0]:
				best = error, i + fraction, (dy * ux - dx * uy) / length, dot, tx, ty, cx, cy
		if best is None or best[0] > 2:
			raise StopTrial("Lost reference line")
		error, progress, side, alignment, route_tx, route_ty, _, _ = best
		if abs(side) > HARD_SIDE:
			raise StopTrial("Outside route guardrail")
		if not self.started and (error > 1.5 or alignment < 0.99):
			raise StopTrial("Start nearer the first point and face along the route")
		if self.started and (progress < self.progress - 0.75 or progress > self.progress + 4):
			raise StopTrial("Route progress discontinuity")
		self.started = True
		self.progress = max(self.progress, progress)
		left = len(self.points) - 1 - self.progress
		if left <= 3:
			raise StopTrial("End of steering section")
		dt = 0.1 if self.last_time is None else max(0.05, min(0.25, now - self.last_time))

		# Zwift-style rail assist: elastic zone + hard clamp against guardrail overshoot.
		assisted_side = side
		if abs(assisted_side) > MAX_ALLOWED_DRIFT:
			pull = min(abs(assisted_side) - MAX_ALLOWED_DRIFT, LATERAL_ASSIST_STRENGTH * dt)
			assisted_side -= math.copysign(pull, assisted_side)
		assisted_side = clamp(assisted_side, -0.75 * HARD_SIDE, 0.75 * HARD_SIDE)

		effective_speed = min(pose.speed, MAX_CORNER_SPEED) if ENABLE_CORNER_SPEED_CAP else pose.speed
		lookahead_distance = clamp(
			BASE_LOOKAHEAD + pose.speed * SPEED_LOOKAHEAD_MULTIPLIER,
			MIN_LOOKAHEAD,
			MAX_LOOKAHEAD,
		)
		i0 = max(0, min(len(self.points) - 2, int(self.progress)))
		i1 = max(0, i0 - 3)
		i2 = min(len(self.points) - 1, i0 + 3)
		h1 = math.atan2(self.points[i0][1] - self.points[i1][1], self.points[i0][0] - self.points[i1][0])
		h2 = math.atan2(self.points[i2][1] - self.points[i0][1], self.points[i2][0] - self.points[i0][0])
		curvature = min(1.0, abs(math.remainder(h2 - h1, math.tau)) / math.radians(35))
		lookahead_distance = MIN_LOOKAHEAD + (lookahead_distance - MIN_LOOKAHEAD) * (1.0 - curvature)
		lookahead = min(left, lookahead_distance)
		x, y, _ = at(self.points, self.progress + lookahead)
		dx, dy = x - pose.x, y - pose.y
		if fx * dx + fy * dy <= 0:
			raise StopTrial("Target behind bike")
		side_rate = 0 if self.last_side is None else (assisted_side - self.last_side) / dt

		# 1) Speed-scaled pure-pursuit angle error
		signed_angle_error = math.atan2(fx * dy - fy * dx, fx * dx + fy * dy)
		route_yaw_error = math.atan2(fx * route_ty - fy * route_tx, fx * route_tx + fy * route_ty)
		signed_angle_error += route_yaw_error * YAW_ASSIST_STRENGTH * dt

		# 2) Elastic grace zone with cubic soft-knee
		grace_angle = BASE_GRACE_ANGLE + pose.speed * SPEED_GRACE_SCALE
		r = abs(signed_angle_error) / max(1e-5, grace_angle)
		effective_error = signed_angle_error * (r * r) if r < 1.0 else signed_angle_error

		# 3) Speed-damped PD controller
		dynamic_kp = KP / (1.0 + effective_speed * HIGH_SPEED_DAMPING)
		derivative = (effective_error - self.prev_effective_error) / dt
		raw_steer = clamp(dynamic_kp * effective_error + KD * derivative - 0.06 * side_rate, -1.0, 1.0)

		# 4) Rate-limited and smoothed virtual stick
		delta = clamp(raw_steer - self.current_stick, -MAX_STICK_RATE * dt, MAX_STICK_RATE * dt)
		clamped_target = self.current_stick + delta
		alpha = 1.0 - math.exp(-STICK_SMOOTHNESS * dt)
		self.current_stick += (clamped_target - self.current_stick) * alpha

		self.last_side = assisted_side
		self.last_time = now
		self.prev_effective_error = effective_error

		e0 = at(self.points, self.progress)
		e8 = at(self.points, min(len(self.points) - 1, self.progress + 8))
		horizontal = max(1e-5, math.hypot(e8[0] - e0[0], e8[1] - e0[1]))
		grade = ((e8[2] - e0[2]) / horizontal) * 100
		ground_speed = max(0.0, (fx * route_tx + fy * route_ty) * pose.speed)
		self.telemetry = TelemetryState(
			route_distance=self.progress,
			current_elevation=e0[2],
			smoothed_grade_percent=grade,
			ground_speed_mps=ground_speed,
		)

		return assisted_side, self.current_stick


class SpeedController:
	def __init__(self):
		self.last_t = None

	def step(self, target_speed_mps, current_speed_mps, now, pedaling):
		self.last_t = now
		target = max(0.0, float(target_speed_mps))
		current = max(0.0, float(current_speed_mps))
		if target <= 0.1:
			throttle = 0.0
		else:
			throttle = clamp(SPEED_CTRL_THROTTLE_BASE + (target - current) * SPEED_CTRL_THROTTLE_KP, 0.0, 1.0)
		brake = 0.0
		if current > 1.0 and current > target + 0.5:
			brake = clamp((current - target - 0.5) * SPEED_CTRL_BRAKE_GAIN, 0.0, SPEED_CTRL_BRAKE_MAX)
		if current <= 1.0 or (target <= 0.1 and current <= 1.0):
			brake = 0.0
		return throttle, brake


def pace_plan(points, cruise):
	"""Offline only. Limit yaw demand and anticipate bends without changing the path."""
	plan = [cruise] * len(points)
	for i in range(4, len(points) - 4):
		a, b, c = points[i-4], points[i], points[i+4]
		first = math.atan2(b[1]-a[1], b[0]-a[0])
		second = math.atan2(c[1]-b[1], c[0]-b[0])
		bend = abs(math.remainder(second - first, math.tau)) / 4
		if bend > 0:
			plan[i] = min(cruise, math.radians(14) / bend)
	for i in range(len(plan) - 2, -1, -1):
		plan[i] = min(plan[i], math.sqrt(plan[i+1] ** 2 + 4))
	for i in range(1, len(plan)):
		plan[i] = min(plan[i], math.sqrt(plan[i-1] ** 2 + 3))
	return plan


def simulate(points, speed, offset, gain=0.38, ease=False):
	"""Approximate delayed response. No game input, throttle, or collision model."""
	follower = Follower(points)
	x, y, z = points[0]
	ax, ay, _ = at(points, 3)
	yaw = math.atan2(ay - y, ax - x)
	pose = Pose(x - offset * math.sin(yaw), y + offset * math.cos(yaw), z, yaw, speed)
	errors = []
	taps = []
	lag = deque([0.0] * 3)
	plan = pace_plan(points, speed) if ease else [speed] * len(points)
	for frame in range(math.ceil(sum(1 / s for s in plan) * 30)):
		pose.speed = plan[int(follower.progress)]
		try:
			side, steer = follower.step(pose, frame * 0.05)
		except StopTrial as stop:
			result = str(stop)
			break
		errors.append(abs(side))
		if abs(steer) > STICK_DEADBAND:
			taps.append(1 if steer > 0 else -1)
		# Spread the response across four frames after an initial input delay.
		lag.append(math.radians(steer * gain * MAX_TICKS))
		pose.yaw += sum(lag) / 4
		lag.popleft()
		pose.x += pose.speed * 0.05 * math.cos(pose.yaw)
		pose.y += pose.speed * 0.05 * math.sin(pose.yaw)
		pose.z = at(points, follower.progress)[2]
	else:
		result = "Timed out"
	return dict(speed=speed, offset=offset, gain=gain, result=result, progress=round(follower.progress, 1),
		peak=round(max(errors, default=0), 3), mean=round(sum(errors)/max(1, len(errors)), 3),
		left=sum(t > 0 for t in taps), right=sum(t < 0 for t in taps))


def parse_pose(message):
	if message.strip() == "stop":
		raise StopTrial("Rider ended telemetry")
	fields = message.split()
	if len(fields) != 7:
		raise StopTrial("Invalid telemetry row")
	try:
		t, x, y, z, fx, fy, speed = map(float, fields)
	except ValueError as error:
		raise StopTrial("Unreadable pose") from error
	if -0.2 < speed < 0:
		speed = 0.0
	if not all(math.isfinite(q) for q in (t, x, y, z, fx, fy, speed)) or not 0.8 < math.hypot(fx, fy) < 1.01:
		raise StopTrial("Invalid pose")
	return t, Pose(x, y, z, math.atan2(fy, fx), speed)


def follow(points, path, focused, held, send_key, live, display=None, qz=None, cruise_trigger=CRUISE_TRIGGER):
	"""One session only. The rider owns acceleration and braking."""
	follower = Follower(points[:FIRST_SECTION + 1])
	started = time.time_ns()
	previous = steering_pulse.stamp(path)
	past = None
	past_pose = None
	last_message = None
	last_speed = None
	deadline = time.monotonic() + 300
	last_seen = time.monotonic()
	trace = []
	next_display = 0
	plan = pace_plan(follower.points, 8)
	speed_ctrl = SpeedController()
	next_qz_log = 0.0

	def live_drive(now, speed_mps):
		nonlocal next_qz_log
		if not qz:
			return cruise_trigger, 0.0, cruise_trigger * 12.0
		sample = qz.sample()
		if sample and now >= next_qz_log:
			next_qz_log = now + 1.0
			speed_label = "n/a" if sample["speed_kph"] is None else f"{sample['speed_kph']:.2f}"
			watts_label = "n/a" if sample["watts"] is None else f"{sample['watts']:.0f}"
			cadence_label = "n/a" if sample.get("cadence") is None else f"{sample['cadence']:.1f}"
			print(f"QZ speed={speed_label} kph cadence={cadence_label} rpm watts={watts_label} age={sample['age']:.2f}s", flush=True)
		if not sample or not sample["fresh"]:
			return 0.0, 0.0, 0.0
		target_speed_mps = sample["target_speed_mps"]
		throttle, brake = speed_ctrl.step(target_speed_mps, speed_mps, now, sample["pedaling"])
		return throttle, brake, target_speed_mps

	def show(t, label):
		if not display:
			return
		for _ in range(4):
			try:
				display(t, label)
				return
			except PermissionError:
				time.sleep(0.008)

	def available(allow_timeout=False):
		return (focused() and not held(0x1B)
			and not (live and (held(0x41) or held(0x44)))
			and (allow_timeout or time.monotonic() - last_seen <= TELEMETRY_TIMEOUT)
			and time.monotonic() < deadline)

	print("Live steering waiting for route toggle" if live else "Shadow mode: no keys", flush=True)
	try:
		while time.monotonic() < deadline:
			now = time.monotonic()
			if past is not None and not available():
				raise StopTrial("Override, focus loss or telemetry timeout")
			stamp = steering_pulse.stamp(path)
			if stamp <= max(previous, started):
				time.sleep(0.008)
				continue
			try:
				message = path.read_text(encoding="ascii")
			except PermissionError:
				time.sleep(0.008)
				continue
			if not message.endswith("\n"):
				time.sleep(0.008)
				continue
			# Windows can expose a fresh modification time for an already-read row.
			# Ignore it without refreshing the watchdog or issuing another command.
			if message == last_message:
				previous = stamp
				continue
			age = (time.time_ns() - stamp) / 1e9
			if not 0 <= age < MAX_SAMPLE_AGE or not available():
				raise StopTrial("Stale sample or override")
			if message.endswith(" preview\n"):
				if live:
					raise StopTrial("Preview-only telemetry")
				message = message.removesuffix(" preview\n")
			t, pose = parse_pose(message)
			control_speed = pose.speed
			if past is not None and past_pose is not None and t - past >= 0.05:
				derived = math.hypot(pose.x - past_pose.x, pose.y - past_pose.y) / (t - past)
				if control_speed < 0.5 <= derived:
					control_speed = derived
			if past is None:
				deadline = now + 120
			elif not 0 < t - past <= 0.2:
				parked = (not follower.started and 0 < t - past <= PARKED_CLOCK_RESYNC_MAX
					and abs(last_speed) < 0.1 and abs(pose.speed) < 0.1)
				print(f"Pose clock {past:.4f} -> {t:.4f}, speed {pose.speed:.3f}, parked={parked}", flush=True)
				if not parked:
					raise StopTrial("Pose clock gap")
				# Resync at rest only. Do not steer on the discontinuous sample.
				next_display = 0
			last_message, last_speed = message, pose.speed
			previous, past, past_pose = stamp, t, pose
			last_seen = now
			if not follower.started and -0.1 <= control_speed < 0.5:
				if live:
					throttle, brake, _ = live_drive(now, 0.0)
					try:
						send_key(0.0, throttle, brake)
					except TypeError:
						try:
							send_key(0.0, throttle)
						except TypeError:
							send_key(0.0)
				if now >= next_display:
					show(t, "Waiting for manual throttle")
					next_display = now + 0.15
				continue
			if control_speed < 0.5:
				raise StopTrial("Need manual throttle")
			control_pose = Pose(pose.x, pose.y, pose.z, pose.yaw, control_speed)
			side, steer = follower.step(control_pose, now)
			tspeed = follower.telemetry.ground_speed_mps if follower.telemetry else control_speed
			target_speed_mps = 0.0
			throttle = 0.0
			brake = 0.0
			if live:
				throttle, brake, target_speed_mps = live_drive(now, tspeed)
			trace.append((t, follower.progress, side, tspeed, steer, target_speed_mps))
			if now >= next_display:
				target = plan[int(follower.progress)]
				label = "Ease off" if pose.speed > target + 0.75 else "Manual pace"
				line = "On line" if abs(side) <= 0.25 else f"Line {abs(side):.1f} to {'RIGHT' if side > 0 else 'LEFT'}"
				turn = ""
				if live and abs(steer) > STICK_DEADBAND:
					turn = f"   |   Steer {'LEFT' if steer < 0 else 'RIGHT'} {abs(steer):.2f}"
				show(t, f"{follower.progress:.0f} / {FIRST_SECTION}   |   {line}   |   {label}{turn}")
				next_display = now + 0.15
			if live:
				if qz and follower.telemetry:
					qz.push_grade(follower.telemetry.smoothed_grade_percent)
				try:
					send_key(GAMEPAD_X_SIGN * steer, throttle, brake)
				except TypeError:
					try:
						send_key(GAMEPAD_X_SIGN * steer, throttle)
					except TypeError:
						send_key(GAMEPAD_X_SIGN * steer)
		raise StopTrial("Trial expired")
	except StopTrial as stop:
		print(stop, flush=True)
		if past is not None:
			show(past, "OFF | " + str(stop))
		return trace, str(stop)


def run_trial(points, pid, directory, live):
	if pid <= 0 or not directory.is_dir() or len(points) < FIRST_SECTION + 1:
		raise ValueError("Check game PID, mod directory and route length")
	focused, held, send, reset = steering_pulse.game_window(pid)
	def display(t, label):
		mode = "Steering" if live else "Preview"
		(directory / "route-status.txt").write_text(f"{t:.4f} {mode} | {label}\n", encoding="ascii")
	qz = None
	if live and getattr(run_trial, "qz_url", None):
		qz = QZBridge(run_trial.qz_url)
		qz.start()

	try:
		trace, reason = follow(points, directory / "route-pose.txt", focused, held, send, live, display, qz, getattr(run_trial, "cruise_trigger", CRUISE_TRIGGER))
	finally:
		reset()
	if trace:
		print("Last progress, peak error, decisions:", trace[-1][1], max(abs(r[2]) for r in trace), len(trace))
		with (directory / "route-results.txt").open("a", encoding="ascii") as file:
			file.write(f"Trial live={live} {reason}\n")
			for row in trace:
				file.write("%.3f %.2f %.3f %.2f %.3f %.2f\n" % row)


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("route", type=Path)
	parser.add_argument("--speeds", type=float, nargs="+", default=[5, 8, 11])
	parser.add_argument("--ease", action="store_true", help="Slow simulated pace on bends")
	parser.add_argument("--first", action="store_true", help="Simulate just the initial steering section")
	mode = parser.add_mutually_exclusive_group()
	mode.add_argument("--shadow", type=int, help="Game PID, observe steering decisions only")
	mode.add_argument("--live", type=int, help="Game PID, allow steering on the first section after rider toggle")
	parser.add_argument("--mod", type=Path, help="CyberCyclePose directory")
	parser.add_argument("--qz", help="QZ WebSocket URL for speed/power input and resistance output")
	parser.add_argument("--cruise-trigger", type=float, default=CRUISE_TRIGGER,
		help="Fallback right trigger when QZ is unavailable")
	args = parser.parse_args()
	points = load_route(args.route)
	if args.live is not None or args.shadow is not None:
		if not args.mod:
			parser.error("Supply --mod for an in-game trial")
		run_trial.qz_url = args.qz
		run_trial.cruise_trigger = clamp(args.cruise_trigger, 0.0, 1.0)
		run_trial(points, args.live if args.live is not None else args.shadow, args.mod, args.live is not None)
		sys.exit(0)
	if args.first:
		points = points[:FIRST_SECTION + 1]
	for speed in args.speeds:
		if not 0.5 <= speed <= 12:
			parser.error("Choose raw speeds between 0.5 and 12")
		for offset in (-1, 0, 1):
			print(simulate(points, speed, offset, ease=args.ease))

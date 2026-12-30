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


RIDER_WEIGHT_LBS = 200.0
RIDER_HEIGHT_IN = 70.0
BIKE_MASS_KG = 8.5
AERO_CD = 0.74
CRR = 0.004
DRIVETRAIN_EFFICIENCY = 0.975

BASE_FLAT_RESISTANCE = 5
GRADE_SCALE = 0.60
UPHILL_LEVELS_PER_PERCENT = 0.61
DOWNHILL_LEVELS_PER_PERCENT = 0.47
MIN_RESISTANCE_LEVEL = 1
MAX_RESISTANCE_LEVEL = 12
ENABLE_RESISTANCE_WRITES = False
RESISTANCE_DEADBAND = 0.5
RESISTANCE_INTERVAL = 1.0
DIRCON_CONTROL_UUID = bytes.fromhex("00002ad900001000800000805f9b34fb")

FIRST_SECTION = 225
TRIAL_SECONDS = 30 * 60
PARKED_CLOCK_RESYNC_MAX = 30
MAX_SAMPLE_AGE = 0.3
TELEMETRY_TIMEOUT = 2.0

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
EXIT_RELEASE_SECONDS = 0.35
STICK_SMOOTHNESS = 8.0

STICK_DEADBAND = 0.06
MAX_TICKS = 22
HARD_SIDE = 1.9
REJOIN_RADIUS = 1.85
REJOIN_ALIGNMENT = math.cos(math.radians(10))
GUIDANCE_RADIUS = 12.0
GAMEPAD_X_SIGN = -1.0

LATERAL_ASSIST_STRENGTH = 5.5
YAW_ASSIST_STRENGTH = 4.4
MAX_ALLOWED_DRIFT = 0.5
ENABLE_CORNER_SPEED_CAP = False
MAX_CORNER_SPEED = 12.5

CRUISE_TRIGGER = 0.22
QZ_STALE_SECONDS = 2.0
MAX_RIDE_SPEED_MPS = 30 * 0.44704
SPEED_CTRL_THROTTLE_BASE = 0.15
SPEED_CTRL_THROTTLE_KP = 0.12
CORNER_BRAKE_GAIN = 0.20
CORNER_BRAKE_MAX = 0.35

DIRCON_BIKE_UUID = bytes.fromhex("00002ad200001000800000805f9b34fb")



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
	@staticmethod
	def target_level(grade_percent):
		scale = UPHILL_LEVELS_PER_PERCENT if grade_percent >= 0 else DOWNHILL_LEVELS_PER_PERCENT
		level = round(BASE_FLAT_RESISTANCE + grade_percent * scale)
		return clamp(level, MIN_RESISTANCE_LEVEL, MAX_RESISTANCE_LEVEL)

	def _send_level(self, level):
		# Level 13 encodes as 130. Signed-char QZ builds may decode it as negative.
		self.sequence = self.sequence % 255 + 1
		payload = DIRCON_CONTROL_UUID + struct.pack("<Bh", 4, level * 10)
		self.sock.sendall(struct.pack(">BBBBH", 1, 4, self.sequence, 0, len(payload)) + payload)
		self.pending_write = self.sequence
		self.sent_at = time.monotonic()
		print(f"DirCon sent seq={self.sequence} target_level={level}", flush=True)

	def update_resistance(self, grade, now):
		if not self.enabled:
			return
		with self.lock:
			if not self.enabled or self.scheme != "dircon" or not self.sock:
				return
			if now - self.last_write < RESISTANCE_INTERVAL:
				return
			if self.pending_write is not None:
				if now - self.sent_at <= 2.0:
					return
				raise StopTrial("Unconfirmed QZ resistance")
			level = self.target_level(grade)
			if abs(grade - self.last_grade) < RESISTANCE_DEADBAND or level == self.last_level:
				return
			self.dirty = True
			try:
				self._send_level(level)
			except OSError as error:
				raise StopTrial("QZ resistance write failed") from error
			self.last_grade, self.last_level, self.last_write = grade, level, now

	def end_segment(self, reason):
		if reason.startswith("Parked alignment | ") and not self.dirty:
			return
		self.reset_resistance(fault=reason not in ("Rider ended telemetry", "End of steering section", "Need manual throttle"))
		if not self.enabled:
			print("Resistance disarmed | Restart helper to rearm", flush=True)

	def reset_resistance(self, fault=False):
		with self.lock:
			if fault:
				self.enabled = False
			if not self.dirty or self.scheme != "dircon":
				return
			# A release takes priority over the ordinary grade update interval.
			try:
				if not self.sock:
					raise ConnectionError("link down")
				self._send_level(BASE_FLAT_RESISTANCE)
				print("QZ flat reset requested", flush=True)
			except OSError as error:
				self.enabled = False
				print(f"QZ load unknown: {error}. Set resistance manually.", flush=True)
			self.dirty = False
			self.last_level = BASE_FLAT_RESISTANCE
			self.last_grade = 0.0
			self.last_write = time.monotonic()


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
		self.enabled = ENABLE_RESISTANCE_WRITES
		self.sequence = 1
		self.pending_write = None
		self.sent_at = 0.0
		self.last_grade = -math.inf
		self.last_level = None
		self.last_write = -math.inf
		self.dirty = False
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
			self.thread = threading.Thread(target=self._reconnect_dircon, daemon=True)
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

	def _reconnect_dircon(self):
		while True:
			self._run_dircon()
			with self.lock:
				self.latest = None
			time.sleep(2)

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
		last_packet = time.monotonic()
		try:
			sock.sendall(bytes([1, 5, 1, 0, 0, 17]) + DIRCON_BIKE_UUID + bytes([1]))
			while True:
				with self.lock:
					if self.pending_write is not None and time.monotonic() - self.sent_at > 2:
						raise ConnectionError("Unconfirmed QZ write. Check resistance manually.")
				try:
					chunk = sock.recv(4096)
				except socket.timeout:
					if time.monotonic() - last_packet > 5:
						break
					continue
				if not chunk:
					break
				last_packet = time.monotonic()
				pending += chunk
				while len(pending) >= 6:
					end = 6 + int.from_bytes(pending[4:6], "big")
					if len(pending) < end:
						break
					frame, pending = pending[:end], pending[end:]
					if len(frame) >= 6 and frame[:2] == bytes([1, 4]):
						with self.lock:
							if frame[2] == self.pending_write:
								print(f"DirCon write reply seq={frame[2]} status={frame[3]}", flush=True)
								self.pending_write = None
								if frame[3]:
									raise ConnectionError("QZ rejected resistance, check load manually")
						continue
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
			self.reset_resistance(fault=True)
			with self.lock:
				unconfirmed = self.pending_write is not None
				self.pending_write = None
				self.latest = None
				self.sock = None
			if unconfirmed:
				print("QZ disconnected, load unknown. Check resistance manually.", flush=True)
			try:
				sock.close()
			except OSError:
				pass
			print("DirCon disconnected", flush=True)

	def sample(self):
		with self.lock:
			row = self.latest
		if not row:
			return None
		age = time.monotonic() - row["t"]
		speed_kph = row["speed"] if isinstance(row.get("speed"), (int, float)) and math.isfinite(row["speed"]) and row["speed"] >= 0 else None
		watts = row["watts"] if isinstance(row.get("watts"), (int, float)) and math.isfinite(row["watts"]) and row["watts"] >= 0 else None
		cadence = row["cadence"] if isinstance(row.get("cadence"), (int, float)) and row.get("cadence") >= 0 else None
		return {
			"fresh": age <= QZ_STALE_SECONDS,
			"age": age,
			"speed_kph": speed_kph,
			"watts": watts,
			"cadence": cadence,
		}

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
		self.rejoined = False
		self.recovery_since = None
		self.last_side = None
		self.last_time = None
		self.prev_effective_error = 0
		self.current_stick = 0
		self.telemetry = None

	def rejoin(self, pose):
		if self.started:
			raise StopTrial("Cannot rejoin an active ride")
		try:
			if abs(pose.speed) >= 0.1:
				raise StopTrial("Park before rejoining")
			self.progress = self.project(pose, search_route=True)[1]
		except StopTrial as rejection:
			raise StopTrial("Parked alignment | " + str(rejection)) from rejection
		self.rejoined = True

	def bend(self, progress):
		"""Signed heading change across six metres of the sampled route."""
		i0 = max(0, min(len(self.points) - 2, int(progress)))
		i1 = max(0, i0 - 3)
		i2 = min(len(self.points) - 1, i0 + 3)
		h1 = math.atan2(self.points[i0][1] - self.points[i1][1], self.points[i0][0] - self.points[i1][0])
		h2 = math.atan2(self.points[i2][1] - self.points[i0][1], self.points[i2][0] - self.points[i0][0])
		return math.remainder(h2 - h1, math.tau)

	def project(self, pose, *, search_route=False):
		if not all(math.isfinite(v) for v in vars(pose).values()):
			raise StopTrial("Speed outside trial range")
		fx, fy = math.cos(pose.yaw), math.sin(pose.yaw)
		best = None
		base = int(self.progress)
		# A local search prevents shortcuts to another leg at a crossing.
		limit = base + 6 if self.started or self.progress else 60
		if search_route:
			limit = len(self.points) - 1
			match = None
			nearest = None
		for i in range(0 if search_route else max(0, base - 2), min(limit, len(self.points) - 1)):
			x, y, z = self.points[i]
			bx, by, bz = self.points[i + 1]
			ux, uy = bx - x, by - y
			length = math.hypot(ux, uy)
			tx, ty = ux / length, uy / length
			dot = (ux * fx + uy * fy) / length
			if not search_route and not self.started and dot < 0.94:
				continue
			dx, dy = pose.x - x, pose.y - y
			fraction = min(1, max(0, (dx * ux + dy * uy) / length**2))
			cx, cy = x + fraction * ux, y + fraction * uy
			height = abs(pose.z - z - fraction * (bz - z))
			if height > 1.5:
				continue
			error = math.hypot(dx - fraction * ux, dy - fraction * uy)
			if search_route:
				if error <= GUIDANCE_RADIUS and (nearest is None or error < nearest[0]):
					nearest = error, cx, cy, tx, ty
				if error > REJOIN_RADIUS or dot < REJOIN_ALIGNMENT:
					continue
				if match is None:
					match = i + fraction
				elif i + fraction - match > 4:
					raise StopTrial("Ambiguous rejoin, move away from crossing")
			if best is None or error < best[0]:
				best = error, i + fraction, (dy * ux - dx * uy) / length, dot, tx, ty, cx, cy
		if search_route and best is None:
			if nearest is None:
				raise StopTrial("No route within 12 m at this height")
			_, cx, cy, tx, ty = nearest
			dx, dy = cx - pose.x, cy - pose.y
			side = tx * dy - ty * dx
			along = tx * dx + ty * dy
			angle = math.degrees(math.remainder(math.atan2(ty, tx) - pose.yaw, math.tau))
			hints = []
			if abs(side) >= 0.1:
				hints.append(f"Move {'left' if side > 0 else 'right'} {abs(side):.1f} m")
			if abs(along) >= 0.5:
				hints.append(f"{'Ahead' if along > 0 else 'Back'} {abs(along):.1f} m along route")
			if abs(angle) >= 1:
				hints.append(f"Turn {'left' if angle > 0 else 'right'} {abs(angle):.0f} deg")
			raise StopTrial(" | ".join(hints) or "Park closer to route")
		# During a fast turn, project onto the nearest segment even if yaw lags.
		# Keep the steering target tight and bound the time spent outside normal limits.
		margin = clamp((pose.speed - 8) / 6, 0.0, 1.0) if self.started else 0.0
		if best is None or best[0] > 2 + margin:
			raise StopTrial("Lost reference line")
		min_alignment = 0.94 - 0.20 * margin
		if self.started and best[3] < min_alignment and pose.speed <= 8:
			# Allow heading lag only toward a sharp bend, never on a straight or wrong-way exit.
			turn = self.bend(best[1])
			yaw_error = fx * best[5] - fy * best[4]
			if abs(turn) >= math.radians(15) and turn * yaw_error > 0:
				min_alignment = math.cos(math.radians(30))
		if best[3] < min_alignment:
			raise StopTrial("Lost reference line")
		error, progress, side, alignment, route_tx, route_ty, _, _ = best
		if abs(side) > HARD_SIDE + margin:
			raise StopTrial("Outside route guardrail")
		if not self.started and (search_route or self.rejoined):
			if error > REJOIN_RADIUS or alignment < REJOIN_ALIGNMENT:
				raise StopTrial("Recheck parked alignment")
		elif not self.started and (error > 1.5 or alignment < 0.99):
			raise StopTrial("Start nearer the first point and face along the route")
		if self.started and (progress < self.progress - 0.75 or progress > self.progress + 4):
			raise StopTrial("Route progress discontinuity")
		return best

	def step(self, pose, now):
		if pose.speed < 0.5:
			raise StopTrial("Speed outside trial range")
		error, progress, side, alignment, route_tx, route_ty, _, _ = self.project(pose)
		if error > 2 or abs(side) > HARD_SIDE or alignment < 0.94:
			if self.recovery_since is None:
				self.recovery_since = now
			elif now - self.recovery_since >= 0.8:
				raise StopTrial("Corner recovery timed out")
		else:
			self.recovery_since = None
		fx, fy = math.cos(pose.yaw), math.sin(pose.yaw)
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
		# Start winding the stick earlier on fast approaches despite input lag.
		fast = clamp((pose.speed - 8) / 3, 0.0, 1.0)
		preview_floor = MIN_LOOKAHEAD + 4 * fast
		lookahead_distance = clamp(
			BASE_LOOKAHEAD + pose.speed * SPEED_LOOKAHEAD_MULTIPLIER,
			MIN_LOOKAHEAD,
			MAX_LOOKAHEAD,
		)
		curvature = min(1.0, abs(self.bend(self.progress)) / math.radians(35))
		lookahead_distance = preview_floor + (lookahead_distance - preview_floor) * (1.0 - curvature)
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
		# Release into neutral sooner when closing on the line after a strong turn.
		# Keep the original slew limit for building stick in either direction.
		rate = MAX_STICK_RATE + 3.5 * fast
		# Give the stick time to reverse through a tight S-bend at moderate speed.
		rate += 4.0 * curvature * clamp((pose.speed - 4) / 2, 0.0, 1.0) * (1.0 - fast)
		if (abs(self.current_stick) > 0.1 and self.current_stick * side_rate > 0
				and abs(assisted_side) <= abs(side_rate) * EXIT_RELEASE_SECONDS
				and self.current_stick * raw_steer <= 0):
			rate *= 1.8
			raw_steer = 0.0
		delta = clamp(raw_steer - self.current_stick, -rate * dt, rate * dt)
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


class CyclingPhysics:
	def __init__(self):
		rider_kg = RIDER_WEIGHT_LBS * 0.45359237
		height_m = RIDER_HEIGHT_IN * 0.0254
		self.mass = rider_kg + BIKE_MASS_KG
		self.cda = AERO_CD * (0.0276 * height_m ** 0.725 * rider_kg ** 0.425 + 0.1647)
		self.v_mps = 0.0

	def step(self, watts, grade_percent, dt):
		theta = math.atan(grade_percent / 100.0)
		gravity = self.mass * 9.8067
		drive = min(450.0, DRIVETRAIN_EFFICIENCY * max(0.0, watts) / max(self.v_mps, 0.4))
		opposing = (gravity * math.sin(theta) + CRR * gravity * math.cos(theta)
			+ 0.5 * 1.225 * self.cda * self.v_mps ** 2)
		self.v_mps = max(0.0, self.v_mps + (drive - opposing) / self.mass * dt)
		return self.v_mps


class SpeedController:
	def __init__(self):
		self.last_t = None
		self.model = CyclingPhysics()

	def step(self, watts, grade_percent, current_speed_mps, now, speed_kph=None, limit=MAX_RIDE_SPEED_MPS, braking=False):
		if self.last_t is None:
			self.model.v_mps = current_speed_mps
			dt = 0.05
		else:
			dt = clamp(now - self.last_t, 0.0, 0.25)
		self.last_t = now
		if watts is None:
			self.model.v_mps = speed_kph / 3.6
		else:
			self.model.step(watts, grade_percent, dt)
		if braking:
			self.model.v_mps = min(self.model.v_mps, max(0.0, current_speed_mps))
		self.model.v_mps = min(self.model.v_mps, limit)
		target = self.model.v_mps
		current = max(0.0, float(current_speed_mps))
		if braking or target <= 0.0 or current >= limit:
			throttle = 0.0
		else:
			throttle = clamp(SPEED_CTRL_THROTTLE_BASE + (target - current) * SPEED_CTRL_THROTTLE_KP, 0.0, 1.0)
		brake = 0.0
		# Ordinary overspeed coasts. Only apply the game brake for corner overspeed.
		if limit < MAX_RIDE_SPEED_MPS and current > limit + 0.3:
			brake = min(CORNER_BRAKE_MAX, (current - limit - 0.3) * CORNER_BRAKE_GAIN)
		return throttle, brake, target


def route_curvature(points, i):
	"""Heading change in radians per metre over two adjacent four-metre chords."""
	a, b, c = points[i-4], points[i], points[i+4]
	entry = math.atan2(b[1] - a[1], b[0] - a[0])
	exit_yaw = math.atan2(c[1] - b[1], c[0] - b[0])
	return abs(math.remainder(exit_yaw - entry, math.tau)) / 4


def corner_limits(points):
	"""One-metre path. Leave broad bends alone and preview sharp turns in both directions."""
	limits = [MAX_RIDE_SPEED_MPS] * len(points)
	for i in range(4, len(points) - 4):
		curvature = route_curvature(points, i)
		# Smoothly lower the target between 4.5 and 5.5 degrees per metre.
		severity = clamp(math.degrees(curvature) - 4.5, 0.0, 1.0)
		limits[i] -= severity * (MAX_RIDE_SPEED_MPS - 17 * 0.44704)
	# v² = exit_speed² + 2 * deceleration * distance. Allow 1.35 m/s².
	for i in range(len(limits) - 2, -1, -1):
		limits[i] = min(limits[i], math.sqrt(limits[i+1] ** 2 + 2 * 1.35))
	for i in range(1, len(limits)):
		limits[i] = min(limits[i], math.sqrt(limits[i-1] ** 2 + 2 * 1.5))
	return limits


def pace_plan(points, cruise):
	"""Offline only. Limit yaw demand and anticipate bends without changing the path."""
	plan = [cruise] * len(points)
	for i in range(4, len(points) - 4):
		bend = route_curvature(points, i)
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


def follow(points, path, focused, held, send_key, live, display=None, qz=None, cruise_trigger=CRUISE_TRIGGER, checkpoint=None):
	"""One explicitly armed segment, with fresh control state on resume."""
	follower = Follower(points)
	started = time.time_ns()
	previous = steering_pulse.stamp(path)
	past = None
	sample_time = None
	past_pose = None
	last_message = None
	last_speed = None
	deadline = math.inf
	last_seen = time.monotonic()
	neutralized = False
	trace = []
	next_display = 0
	plan = pace_plan(follower.points, 8)
	limits = corner_limits(follower.points)
	speed_ctrl = SpeedController()
	next_qz_log = 0.0
	watts = None
	grade = 0.0

	def live_drive(now, speed_mps):
		nonlocal next_qz_log, watts, grade
		if not qz:
			return (0.0 if braking else cruise_trigger), 0.0, cruise_trigger * 12.0
		sample = qz.sample()
		watts = sample["watts"] if sample else None
		speed_kph = sample.get("speed_kph") if sample else None
		if not sample or not sample["fresh"] or (watts is None and speed_kph is None):
			if follower.started or speed_ctrl.last_t is not None:
				raise StopTrial("Lost QZ power")
			return 0.0, 0.0, 0.0
		grade = GRADE_SCALE * follower.telemetry.smoothed_grade_percent if follower.telemetry else 0.0
		limit = limits[int(follower.progress)]
		throttle, brake, target = speed_ctrl.step(watts, grade, speed_mps, now, speed_kph, limit, braking)
		if ENABLE_RESISTANCE_WRITES and follower.started and watts is not None:
			qz.update_resistance(grade, now)
		elif ENABLE_RESISTANCE_WRITES and watts is None:
			qz.reset_resistance(fault=True)
		if now >= next_qz_log:
			next_qz_log = now + 1.0
			print(f"QZ watts={watts} effective_grade_percent={grade:.2f} target_speed_mps={target:.2f} "
				f"tspeed={speed_mps:.2f} target_level={QZBridge.target_level(grade)}", flush=True)
		return (0.0 if speed_mps > target + 0.5 else throttle), brake, target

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
			# Keep the session alive through a hitch without holding the previous trigger.
			if live and past is not None and now - last_seen >= MAX_SAMPLE_AGE and not neutralized:
				send_key(0.0, 0.0, 0.0)
				neutralized = True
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
			# The moving watchdog starts with the first fresh pose after the rider toggle.
			if past is not None and MAX_SAMPLE_AGE <= age < TELEMETRY_TIMEOUT:
				previous = stamp
				continue
			if not 0 <= age < MAX_SAMPLE_AGE or not available(allow_timeout=past is None):
				raise StopTrial("Stale sample or override")
			if message.endswith(" preview\n"):
				if live:
					raise StopTrial("Preview-only telemetry")
				message = message.removesuffix(" preview\n")
			braking = message.endswith(" braking\n")
			if braking:
				message = message.removesuffix(" braking\n") + "\n"
			resuming = message.startswith("resume ")
			t, pose = parse_pose(message.removeprefix("resume "))
			sample_time = t
			if past is not None and resuming != last_message.startswith("resume "):
				raise StopTrial("Session changed")
			if past is None and not resuming and getattr(run_trial, "rejoin", False):
				follower.rejoin(pose)
				print(f"Parked rejoin at {follower.progress:.1f} m", flush=True)
			if past is None and resuming:
				if checkpoint is None:
					raise StopTrial("No saved position")
				follower.progress = checkpoint
			if resuming and not follower.started:
				# Validate even at rest, before sending a launch trigger.
				_, along, _, _, _, _, _, _ = follower.project(pose)
				if not checkpoint - 0.75 <= along <= checkpoint + 4:
					raise StopTrial("Outside paused segment")
			control_speed = pose.speed
			if past is not None and past_pose is not None and t - past >= 0.05:
				derived = math.hypot(pose.x - past_pose.x, pose.y - past_pose.y) / (t - past)
				if control_speed < 0.5 <= derived:
					control_speed = derived
			if past is None:
				deadline = now + TRIAL_SECONDS
			elif not 0 < t - past <= (TELEMETRY_TIMEOUT if follower.started else 0.2):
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
			neutralized = False
			if -0.1 <= control_speed < 0.5 and (not follower.started or (live and qz)):
				# The bike can dip below steering speed while the trainer spins up.
				# Keep the power model running without steering or advancing the route.
				if follower.started:
					follower.project(pose)
				if live:
					throttle, brake, _ = live_drive(now, max(0.0, control_speed) if follower.started else 0.0)
					try:
						send_key(0.0, throttle, brake)
					except TypeError:
						try:
							send_key(0.0, throttle)
						except TypeError:
							send_key(0.0)
				if now >= next_display:
					show(t, "Waiting for QZ power" if live and qz else "Waiting for manual throttle")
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
			trace.append((t, follower.progress, side, tspeed, steer, target_speed_mps, watts, grade, QZBridge.target_level(grade)))
			if now >= next_display:
				target = plan[int(follower.progress)]
				label = "Ease off" if pose.speed > target + 0.75 else "Manual pace"
				if live and qz:
					label = f"Target {target_speed_mps * 2.237:.1f} mph | Actual {tspeed * 2.237:.1f} mph"
					if ENABLE_RESISTANCE_WRITES and not qz.enabled:
						label = "Resistance OFF | " + label
					if limits[int(follower.progress)] < MAX_RIDE_SPEED_MPS:
						label += f" | Bend {limits[int(follower.progress)] * 2.237:.0f} mph"
					if braking:
						label += " | Brake input"
				line = "On line" if abs(side) <= 0.25 else f"Line {abs(side):.1f} to {'RIGHT' if side > 0 else 'LEFT'}"
				turn = ""
				if live and abs(steer) > STICK_DEADBAND:
					turn = f"   |   Steer {'LEFT' if steer < 0 else 'RIGHT'} {abs(steer):.2f}"
				show(t, f"{follower.progress:.0f} / {len(follower.points) - 1}   |   {line}   |   {label}{turn}")
				next_display = now + 0.15
			if live:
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
		if sample_time is not None:
			show(sample_time, "OFF | " + str(stop))
		return trace, str(stop)


def run_trial(points, pid, directory, live):
	if pid <= 0 or not directory.is_dir() or len(points) < 13:
		raise ValueError("Check game PID, mod directory and route length")
	persistent = live and bool(getattr(run_trial, "qz_url", None))
	focused, held, send, reset = steering_pulse.game_window(pid, connect_pad=persistent)
	def display(t, label):
		mode = "Steering" if live else "Preview"
		(directory / "route-status.txt").write_text(f"{t:.4f} {mode} | {label}\n", encoding="ascii")
	qz = None
	if live and getattr(run_trial, "qz_url", None):
		qz = QZBridge(run_trial.qz_url)
		qz.start()

	checkpoint = None
	while True:
		# Keep the same controller and power connection, but require a new
		# rider toggle after release. Never re-arm on the previous pose file.
		reason = "Fault"
		try:
			trace, reason = follow(points, directory / "route-pose.txt", focused, held, send, live, display, qz, getattr(run_trial, "cruise_trigger", CRUISE_TRIGGER), checkpoint)
		finally:
			try:
				reset()
			finally:
				if qz and ENABLE_RESISTANCE_WRITES:
					qz.end_segment(reason)
		if trace:
			checkpoint = trace[-1][1]
			print("Last progress, peak error, decisions:", trace[-1][1], max(abs(r[2]) for r in trace), len(trace))
			with (directory / "route-results.txt").open("a", encoding="ascii") as file:
				file.write(f"Trial live={live} {reason} | t progress side tspeed steer target_speed_mps watts effective_grade_percent target_level\n")
				for row in trace:
					file.write("%.3f %.2f %.3f %.2f %.3f %.2f %s %.3f %d\n" % row)
		if not persistent:
			return
		path = directory / "route-pose.txt"
		while path.exists():
			try:
				if path.read_text(encoding="ascii").strip() == "stop":
					break
			except PermissionError:
				pass
			time.sleep(0.1)


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("route", type=Path)
	parser.add_argument("--speeds", type=float, nargs="+", default=[5, 8, 11])
	parser.add_argument("--ease", action="store_true", help="Slow simulated pace on bends")
	parser.add_argument("--first", action="store_true", help="Limit the route to the first 225 m in any mode")
	mode = parser.add_mutually_exclusive_group()
	mode.add_argument("--shadow", type=int, help="Game PID, observe steering decisions only")
	mode.add_argument("--live", type=int, help="Game PID, allow steering on the loaded route after rider toggle")
	parser.add_argument("--mod", type=Path, help="CyberCyclePose directory")
	parser.add_argument("--qz", help="QZ DirCon or WebSocket telemetry URL")
	parser.add_argument("--cruise-trigger", type=float, default=CRUISE_TRIGGER,
		help="Fallback right trigger when QZ is unavailable")
	parser.add_argument("--qz-unsigned-resistance", action="store_true",
		help="Allow level 13 only with verified unsigned QZ resistance decoding")
	parser.add_argument("--enable-resistance", action="store_true", help="Arm S29 resistance on live QZ DirCon")
	parser.add_argument("--rejoin", action="store_true",
		help="Locate a stationary bike anywhere on the course on fresh route toggles")
	args = parser.parse_args()
	run_trial.rejoin = args.rejoin
	if args.enable_resistance:
		if not args.live or not args.qz or urlparse(args.qz).scheme != "dircon" or not urlparse(args.qz).hostname:
			parser.error("--enable-resistance requires --live and --qz dircon://host:port")
		ENABLE_RESISTANCE_WRITES = True
	if args.qz_unsigned_resistance:
		if not args.enable_resistance:
			parser.error("--qz-unsigned-resistance requires --enable-resistance")
		MAX_RESISTANCE_LEVEL = 13
	points = load_route(args.route)
	if args.first:
		points = points[:FIRST_SECTION + 1]
	if args.live is not None or args.shadow is not None:
		if not args.mod:
			parser.error("Supply --mod for an in-game trial")
		run_trial.qz_url = args.qz
		run_trial.cruise_trigger = clamp(args.cruise_trigger, 0.0, 1.0)
		run_trial(points, args.live if args.live is not None else args.shadow, args.mod, args.live is not None)
		sys.exit(0)
	for speed in args.speeds:
		if not 0.5 <= speed <= 12:
			parser.error("Choose raw speeds between 0.5 and 12")
		for offset in (-1, 0, 1):
			print(simulate(points, speed, offset, ease=args.ease))

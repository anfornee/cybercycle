"""Local cycling activity export. No game, bike or network access."""
from pathlib import Path
from datetime import datetime, timezone
import json
import bisect
import math
import time
import uuid
import threading


# The script and history worker must use the same panel lock.
if __name__ == "__main__":
	import sys
	sys.modules["ride_fit"] = sys.modules[__name__]

panel_lock = threading.RLock()
pending_result = None


def virtual_position(x, y):
	"""Navigator maps world X east and Y north as Web Mercator metres."""
	radius = 6378137
	scale = 2**31 / math.pi
	return {
		"position_lat": round(math.atan(math.sinh(y / radius)) * scale),
		"position_long": round(x / radius * scale),
	}


def encode(rows):
	from garmin_fit_sdk import Encoder, Profile

	encoder = Encoder()

	def put(name, **fields):
		for key in ("timestamp", "time_created", "start_time"):
			if key in fields:
				fields[key] = datetime.fromtimestamp(fields[key], timezone.utc)
		encoder.write_mesg(dict(mesg_num=Profile["mesg_num"][name], **fields))

	start = rows[0]["utc"]
	end = rows[-1]["utc"]
	put("FILE_ID", type="activity", manufacturer="development", product=1,
		product_name="CyberCycle", time_created=start)
	timer = 0
	ascent = descent = 0
	last = None
	for row in rows:
		t = row["utc"]
		if last is None or row["segment"] != last["segment"]:
			if last:
				put("EVENT", timestamp=last["utc"], event="timer", event_type="stop_all")
			put("EVENT", timestamp=t, event="timer", event_type="start")
		else:
			timer += t - last["utc"]
			change = row["altitude"] - last["altitude"] if "altitude" in row and "altitude" in last else 0
			ascent += max(0, change)
			descent += max(0, -change)
		put("RECORD", timestamp=t, **{k: row[k] for k in
			("position_lat", "position_long", "distance", "power", "cadence", "speed", "altitude", "grade") if k in row})
		last = row
	if timer <= 0:
		raise ValueError("Need two seconds of ride data")
	put("EVENT", timestamp=end, event="timer", event_type="stop_all")
	summary = dict(timestamp=end, start_time=start, total_elapsed_time=end-start,
		total_timer_time=timer,
		sport="cycling",
		sub_sport="virtual_activity", event_type="stop", message_index=0)
	if "distance" in last:
		summary["total_distance"] = last["distance"]
	if all("power" in row for row in rows) and all(b["utc"] == a["utc"] + 1 for a,b in zip(rows, rows[1:])):
		work = sum(row["power"] for row in rows[:-1])
		summary.update(total_work=work, total_calories=round(work / (4184 * .24)))
	if all("altitude" in row or row.get("telemetry_only") for row in rows) and any("altitude" in row for row in rows):
		summary.update(total_ascent=round(ascent), total_descent=round(descent))
	put("LAP", event="lap", **summary)
	put("SESSION", event="session", first_lap_index=0, num_laps=1, **summary)
	put("ACTIVITY", timestamp=end, total_timer_time=timer, num_sessions=1,
		type="manual", event="activity", event_type="stop")
	return encoder.close()


def verify(content, count=None):
	from garmin_fit_sdk import Decoder, Stream

	decoder = Decoder(Stream.from_byte_array(bytearray(content)))
	if not decoder.check_integrity():
		raise ValueError("Invalid FIT checksum")
	messages, errors = Decoder(Stream.from_byte_array(bytearray(content))).read()
	if errors or not messages.get("record_mesgs") or (count and len(messages["record_mesgs"]) != count) or not messages.get("activity_mesgs"):
		raise ValueError("FIT verification failed")
	return messages


def combine(segments, backup):
	"""Merge chronological, independently clocked world tracks and UTC bike readings."""
	world = {}
	distance = 0.
	number = 0
	for track in segments:
		previous = None
		for row in track:
			t = row["utc"]
			if previous is not None and t <= previous["utc"]:
				raise ValueError("Clock reset inside capture")
			if world and t <= next(reversed(world)):
				continue
			if previous is None or t != previous["utc"] + 1:
				number += 1
			else:
				step = row["distance"] - previous["distance"]
				if step < 0:
					raise ValueError("Distance reset")
				distance += step
			world[t] = dict(row, distance=distance, segment=number)
			previous = row
	if not world:
		raise ValueError("No world samples")
	for t in range(min(world), max(world)+1):
		row = world.get(t, dict(utc=t, segment=-t, telemetry_only=True))
		for field in ("power", "cadence"):
			if field not in row and field in backup.get(t, {}):
				row[field] = backup[t][field]
		if not row.get("telemetry_only") or "power" in row or "cadence" in row:
			yield row


def export(source, recover_tail=False):
	dest = source.with_suffix(".fit")
	if dest.exists():
		verify(dest.read_bytes())
		return dest
	lines = source.read_bytes().splitlines()
	rows = []
	for index, line in enumerate(lines):
		try:
			rows.append(json.loads(line))
		except ValueError:
			if not recover_tail or index != len(lines) - 1:
				raise
	return save_verified(dest, rows)


def save_verified(dest, rows):
	content = encode(rows)
	verify(content, len(rows))
	if dest.exists():
		if dest.read_bytes() != content:
			raise FileExistsError(dest)
	else:
		tmp = dest.with_suffix("." + uuid.uuid4().hex + ".part")
		tmp.write_bytes(content)
		tmp.rename(dest)
	return dest


def valid_name(name):
	import re
	return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 -]{0,39}", name))


class Recorder:
	def __init__(self, folder, points, route=None):
		self.route = route
		self.folder = folder
		self.points = points
		self.path = None
		self.last = None
		self.segment = 0
		self.distance = 0
		self.axis_points = None
		self.position = None
		self.reason = "Paused"
		self.pending = []
		self.error = False
		self.shown = None

	def pause(self, complete=False):
		self.position = None
		if complete:
			self.reason = "Route complete"

	def altitude(self, position):
		if self.axis_points is not self.points:
			self.axis_points = self.points
			self.axis = [0.]
			for a, b in zip(self.points, self.points[1:]):
				self.axis.append(self.axis[-1] + math.dist(a[:2], b[:2]))
		if not self.axis[-1]:
			return self.points[min(round(position),len(self.points)-1)][2]
		if self.points[0] == self.points[-1]:
			position %= self.axis[-1]
		return self.points[min(bisect.bisect_left(self.axis, position),len(self.points)-1)][2]

	def sample(self, t, position, watts, rpm, speed, grade, xy=None):
		if self.last is not None and t <= self.last:
			return
		if self.path is None:
			stamp = datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%d-%H%M%S")
			self.path = self.folder / f"CyberCycle-{stamp}-{uuid.uuid4().hex[:8]}.jsonl"
		if self.position is None or t - self.last > 2:
			self.segment += 1
		else:
			position = max(position, self.position)
			self.distance += position - self.position
		self.position = position
		self.last = t
		self.reason = "Paused"
		row = dict(utc=t, segment=self.segment, distance=self.distance,
			altitude=self.altitude(position))
		if self.route:
			row["route"] = self.route
		if xy is not None:
			row.update(virtual_position(*xy))
		for key, value in (("power", watts), ("cadence", rpm), ("speed", speed), ("grade", grade)):
			if value is not None:
				row[key] = value
		self.pending.append(json.dumps(row) + chr(10))
		self.flush()

	def flush(self):
		if self.pending:
			with self.path.open("a", encoding="ascii") as stream:
				stream.writelines(self.pending)
			self.pending.clear()

	def panel(self, pose):
		if not self.path or self.position is not None:
			return
		key = self.path.stem
		request = pose / "save-fit.txt"
		if request.exists() and not (pose / "finish-job.txt").exists():
			raw = request.read_text().strip()
			if raw.startswith("@"):
				if not raw.endswith("!"):
					return
				raw = raw[1:-1]
			command = raw.split(maxsplit=2)
			if command and command[0] != key:
				request.unlink()
				notify(pose, f"ready {key} Ride changed - review before saving")
				return
			if len(command) == 3 and command[:2] in ([key, "local"], [key, "upload"]):
				name = command.pop()
				if not valid_name(name):
					request.unlink()
					notify(pose, f"ready {key} Invalid name - use 1-40 letters, numbers, spaces or hyphens")
					return
				self.path.with_suffix(".name").write_text(name)
			if command in ([key], [key, "upload"], [key, "local"]):
				self.flush()
				if len(command) == 1:
					request.unlink()
					export(self.path)
					notify(pose, f"saved {key} Saved {key}.fit")
				else:
					mode = "completed" if self.reason == "Route complete" else "partial"
					status = "Saving and checking FIT..." if command[1] == "upload" else "Saving and checking FIT... | Tudo upload not requested"
					finish_status(pose, self.path, status, start=True)
					self.path.with_suffix(".end").write_text(mode)
					request.unlink()
					source = self.path
					self.__init__(self.folder, self.points, self.route)
					try:
						(pose / "finish-job.txt").write_text(f"{key} {command[1]}!")
					except OSError:
						finish_status(pose, source, "Export failed - cannot queue FIT. Retry local export.")
					return
				self.__init__(self.folder, self.points, self.route)
				return
		title = "Save failed - retry" if self.error else self.reason
		line = f"ready {key} {title}  /  {self.distance/1609.344:.2f} mi"
		if self.shown != line:
			notify(pose, line)
			self.shown = line


def finish_status(pose, source, message, start=False):
	"""Keep the latest finish result even when CET cannot read the live file."""
	with panel_lock:
		state = source.parent / "last-finish.txt"
		key = source.stem
		label = source.with_suffix(".name")
		if label.exists():
			try:
				name = label.read_text().strip()
				if valid_name(name):
					message = message.split(" | Ride: ")[0] + " | Ride: " + name
			except (OSError, UnicodeError):
				print("Could not read ride name", flush=True)
		if not start:
			try:
				if not state.exists() or not state.read_text().startswith(key + " "):
					return
			except OSError:
				# An unavailable checkpoint must not stop the history worker.
				print("Cannot read last-finish", flush=True)
				return
		tmp = state.with_suffix(".tmp")
		try:
			tmp.write_text(key + " " + message)
			tmp.replace(state)
		except OSError:
			if start:
				raise
			# A status checkpoint failure must not interrupt a verified export.
			print("Could not update last-finish", flush=True)
		global pending_result
		pending_result = (key, message, start)
		retry_panel(pose)


def retry_panel(pose):
	global pending_result
	with panel_lock:
		if pending_result is None:
			return
		key, message, start = pending_result
		panel = pose / "finish.txt"
		try:
			if start or not panel.exists() or panel.read_text().startswith((f"result {key} ", f"working {key} ")):
				write_panel(pose, f"result {key} {message}")
			pending_result = None
		except OSError:
			# A busy CET file must not abort a save or an explicit upload.
			pass


def notify(pose, line):
	global pending_result
	with panel_lock:
		write_panel(pose, line)
		pending_result = None


def write_panel(pose, line):
	tmp = pose / "finish.tmp"
	tmp.write_text(line + chr(10), encoding="utf8")
	tmp.replace(pose / "finish.txt")

def observe(pose, hud, recorder):
	"""Watch the local HUD and steering status without issuing game commands."""
	panel = pose / "finish.txt"
	(pose / "save-fit.txt").unlink(missing_ok=True)
	started = time.time()
	last_seq = None
	seen = None
	route_file = hud / "ride-route.txt"
	route_revision = None
	while True:
		try:
			status = pose / "route-status.txt"
			pose_file = pose / "route-pose.txt"
			row = status.read_text().strip() if status.exists() else ""
			now = time.time()
			modified = status.stat().st_mtime if row else 0
			age = now - modified
			message = pose_file.read_text().strip() if pose_file.exists() else "stop"
			if modified >= started and "Steering | OFF | End of steering section" in row:
				recorder.pause(complete=True)
			elif message == "stop":
				recorder.pause()
			elif 0 <= age < .55 and "Steering | " in row and "Steering | OFF" not in row:
				if route_file.exists():
					revision = route_file.stat().st_mtime_ns
					if revision >= int(started * 1e9) and revision != route_revision:
						selected = Path(route_file.read_text(encoding="utf8").splitlines()[0])
						if selected.suffix.lower() != ".json":
							raise ValueError("Unexpected HUD route")
						if selected.stem != recorder.route or route_revision is None:
							points = json.loads(selected.read_text(encoding="utf8"))["path"]
							if recorder.path and selected.stem != recorder.route:
								recorder.flush()
								recorder.path.with_suffix(".end").write_text("partial")
								recorder.__init__(recorder.folder, points, selected.stem)
							else:
								recorder.points, recorder.route = points, selected.stem
						route_revision = revision
				feed = hud / "ride.txt"
				v = feed.read_text().split() if feed.exists() else []
				if len(v) in (18,19) and v[0] != last_seq and 0 <= now - feed.stat().st_mtime < .65:
					last_seq = v[0]
					if v[4] != "--" or ("Waiting for QZ power" in row and recorder.position is not None):
						if recorder.position is None:
							with panel_lock:
								panel.unlink(missing_ok=True)
							recorder.shown = None
						def read(i):
							return None if v[i] == "--" else float(v[i])
						speed = read(1)
						fields = message.removeprefix("resume ").split()
						xy = None
						if len(fields) >= 7 and 0 <= now - pose_file.stat().st_mtime < .55:
							xy = float(fields[1]), float(fields[2])
						recorder.sample(int(now), read(18 if len(v) == 19 else 4) if v[4] != "--" else recorder.position,
							read(2), read(9), speed / 2.23694 if speed is not None else None, read(3), xy)
						seen = time.monotonic()
			if seen is not None and time.monotonic() - seen > 2:
				recorder.pause()
		except (OSError, ValueError) as error:
			print("Ride feed:", type(error).__name__, flush=True)
		try:
			recorder.panel(pose)
		except (OSError, ValueError) as error:
			if recorder.path and recorder.position is None:
				try:
					notify(pose, f"ready {recorder.path.stem} Journal save failed - check disk and retry")
				except OSError:
					pass
			print("Ride recorder:", error, flush=True)
		time.sleep(.2)


if __name__ == "__main__":
	import argparse
	parser = argparse.ArgumentParser(description="Record local CyberCycle rides or recover a saved journal")
	parser.add_argument("--history", action="store_true")
	parser.add_argument("--recover", type=Path)
	parser.add_argument("--pose", type=Path)
	parser.add_argument("--hud", type=Path)
	parser.add_argument("--route", type=Path)
	parser.add_argument("--folder", type=Path, default=Path("local-data/rides"))
	args = parser.parse_args()
	if args.recover:
		print(export(args.recover))
	else:
		from ride_history import serve, restore_finish
		if args.history and args.pose:
			restore_finish(args.pose, args.folder)
			serve(args.pose, args.folder)
		if not all((args.pose, args.hud, args.route)):
			parser.error("Supply --pose, --hud and --route")
		args.folder.mkdir(parents=True, exist_ok=True)
		points = json.loads(args.route.read_text())["path"]
		restore_finish(args.pose, args.folder)
		recorder = Recorder(args.folder, points, args.route.stem)
		threading.Thread(target=serve, args=(args.pose, args.folder, recorder), daemon=True).start()
		observe(args.pose, args.hud, recorder)

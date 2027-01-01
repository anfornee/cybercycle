import hashlib
import math
from pathlib import Path
import re
import time


def preview_row(file, points, mode="ride"):
	# Keep distance, height and XY together, even where the route crosses itself.
	distance = gain = 0.0
	samples = []
	for i, point in enumerate(points):
		if i:
			previous = points[i - 1]
			distance += math.dist(previous[:2], point[:2])
			gain += max(0, point[2] - previous[2])
		samples.append((distance, point[2] - points[0][2], point[0] - points[0][0], point[1] - points[0][1]))

	# Preserve crests, valleys and endpoints with bounded draw cost.
	indices = {0, len(samples) - 1}
	width = math.ceil(len(samples) / 192)
	for start in range(0, len(samples), width):
		bucket = range(start, min(start + width, len(samples)))
		indices.add(min(bucket, key=lambda i: samples[i][1]))
		indices.add(max(bucket, key=lambda i: samples[i][1]))
		indices.add(start + len(bucket) // 2)
	fields = [file.name, fingerprint(file, mode), f"{distance:.3f}", f"{gain:.3f}"]
	fields.extend("%.3f,%.3f,%.3f,%.3f" % samples[i] for i in sorted(indices))
	return "\t".join(fields)


def fingerprint(file, mode="ride"):
	stat = file.stat()
	key = f"{mode}|{file.resolve()}|{stat.st_size}|{stat.st_mtime_ns}"
	return hashlib.sha256(key.encode()).hexdigest()[:24]


def respond(directory, row):
	reply = directory / "selector-response.txt"
	temp = reply.with_suffix(".tmp")
	temp.write_text(row + "\n", encoding="ascii", errors="replace")
	temp.replace(reply)


def folders(current):
	return ([current.parent] if current else []) + [Path("exports"), Path("local-data")]


def process(directory, current, points, load, library, save_route, *, riding=False, lap_choice=None, set_laps=None):
	request = directory / "selector-request.txt"
	try:
		stamp = request.stat().st_mtime
		parts = request.read_text(encoding="ascii").strip().split(" ", 3)
		if not parts[0]:
			if time.time() - stamp > 5:
				request.unlink()
			return current, points
		request.unlink()
		if len(parts) < 2 or not parts[0].isdigit():
			return current, points
		token, action = parts[:2]
	except (OSError, UnicodeError):
		return current, points

	try:
		if not -1 <= time.time() - stamp <= 5:
			raise ValueError("Expired request - try again")
		if riding:
			raise ValueError("End the route trial before browsing")
		if action == "browse":
			mode = "ride" if current else "capture"
			rows = []
			for file, path in library(current):
				row = preview_row(file, path, mode)
				choice = lap_choice(path) if current and lap_choice else None
				if choice is not None:
					row += "\tlaps=" + ("on" if choice else "off")
				rows.append(row)
			respond(directory, "\n".join([f"{token} {mode} {len(rows)}", *rows]))
		elif action == "save" and len(parts) == 3:
			if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,79}", parts[2]):
				raise ValueError("Invalid route name")
			result = save_route(directory, current, parts[2])
			respond(directory, f"{token} saved {result}")
		elif action in ("select", "once", "repeat") and len(parts) == 4:
			mode = "ride" if current else "capture"
			key, name = parts[2:]
			if not re.fullmatch(r"[a-zA-Z0-9_. -]+\.json", name):
				raise ValueError("Invalid route name")
			for folder in folders(current):
				file = folder / name
				if file.is_file() and fingerprint(file, mode) == key:
					loaded = load(file)
					if fingerprint(file, mode) != key:
						break
					suffix = ""
					if action != "select":
						if not current or not set_laps or not lap_choice or lap_choice(loaded) is None:
							raise ValueError("Select a verified loop in full ride mode")
						enabled = set_laps(loaded, action == "repeat")
						suffix = " / Infinite laps " + ("ON" if enabled else "OFF")
					respond(directory, f"{token} ok {name}{suffix}")
					if current:
						print("UI route loaded:", file, flush=True)
						return file, loaded
					return current, points
			raise ValueError("Route or mode changed - refresh the library")
		else:
			raise ValueError("Invalid selector request")
	except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
		try:
			respond(directory, f"{token} error {str(error)[:90]}")
		except OSError as failure:
			print("Selector reply unavailable:", failure, flush=True)
	return current, points

"""Private, parked ride bridge. Only explicit upload jobs read the key."""
import hashlib
import re
import json
import os
import time
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler

if __package__:
	from .ride_fit import valid_name, export, verify, retry_panel, finish_status, save_verified, virtual_position
else:
	from ride_fit import valid_name, export, verify, retry_panel, finish_status, save_verified, virtual_position


class NoRedirect(HTTPRedirectHandler):
	def redirect_request(self, *args):
		return None


def upload(data, name=None):
	filename = name if name and valid_name(name) else "CyberCycle"
	base = os.environ["TUDO_URL"].rstrip("/")
	url = urlsplit(base)
	if not re.fullmatch(r"https?://[a-zA-Z0-9.-]+(:[0-9]+)?", base):
		raise ValueError("Use a bare origin")
	if url.scheme != "https" and not (url.scheme == "http" and url.hostname == "127.0.0.1"):
		raise ValueError("HTTPS required")
	token = (Path.home() / ".cybercycle" / "import.key").read_text().strip()
	boundary = uuid.uuid4().hex
	header = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}.fit"\r\nContent-Type: application/octet-stream\r\n\r\n'
	body = header.encode() + data + f"\r\n--{boundary}--\r\n".encode()
	request = Request(base + "/api/rides/import", body, {
		"Content-Type": "multipart/form-data; boundary=" + boundary,
		"Authorization": "Bearer " + token,
	})
	with build_opener(NoRedirect).open(request, timeout=45) as response:
		result = json.load(response)
	expected = "cybercycle-" + hashlib.sha256(data).hexdigest()
	if result["id"] != expected:
		raise ValueError("Unexpected receipt")
	return base + "/rides/" + expected


def publish(path, value):
	tmp = path.with_suffix(".tmp")
	tmp.write_text(value, encoding="utf8")
	tmp.replace(path)


def edges(path):
	with path.open("rb") as stream:
		first = stream.readline()
		stream.seek(max(0, path.stat().st_size - 8192))
		return first.decode(), stream.read().decode().strip().splitlines()[-1]


def legacy_clock(path, elapsed):
	# Archives retain the original write time even when copied much later.
	write = path.stat().st_mtime
	start = write - elapsed
	stamp = re.search(r"(\d{8}-\d{6})", path.stem)
	if stamp:
		launch = datetime.strptime(stamp.group(), "%Y%m%d-%H%M%S").timestamp()
		if start < launch - 5 or start > launch + 3600:
			raise ValueError("File time disagrees with session name")
	return start


def reconstruct(path):
	# Appended snapshots repeat earlier trials. Isolate just the last block.
	samples = {}
	previous = None
	header = ""
	content = path.read_text()
	if path.name.endswith("route-results.txt"):
		content = content[content.rindex("Trial "):]
	if path.suffix == ".jsonl":
		first_tick = json.loads(content.splitlines()[0])["t"]
	for line in content.splitlines():
		fields = line.split()
		if not fields:
			continue
		if line.startswith("Trial "):
			header = line
			samples.clear()
			previous = None
			continue
		if path.suffix == ".jsonl":
			raw = json.loads(line)
			t = raw["t"] - first_tick
			row = {}
			if raw.get("watts") is not None:
				row["power"] = raw["watts"]
			if raw.get("cadence") is not None:
				row["cadence"] = round(raw["cadence"])
			if raw.get("speed") is not None:
				row["speed"] = raw["speed"] / 3.6
		elif fields[0] == "CCPose":
			t = float(fields[1])
			if previous is not None and t < previous:
				samples.clear()
				previous = None
			if len(fields) < 5 or fields[2] in ("unmounted", "error"):
				previous = t
				continue
			row = virtual_position(float(fields[2]), float(fields[3]))
			row["altitude"] = float(fields[4])
		elif header.startswith("Trial live=True") and "progress" in header:
			t = float(fields[0])
			row = {"distance": float(fields[1])}
			if "watts" in header and fields[6] != "None":
				row["power"] = int(float(fields[6]))
		else:
			raise ValueError("Unknown legacy format")
		if previous is not None and t < previous:
			raise ValueError("Ambiguous time reset")
		previous = t
		samples[round(t)] = row
	if len(samples) < 2:
		raise ValueError("Insufficient timed readings")
	start = legacy_clock(path, previous)
	rows = []
	segment = 0
	for second, row in samples.items():
		utc = round(start) + second
		if rows and utc - rows[-1]["utc"] > 2:
			segment += 1
		rows.append(dict(row, utc=utc, segment=segment))
	return rows


def ride_name(source):
	label = source.with_suffix(".name")
	if label.exists():
		value = label.read_text().strip()
		if valid_name(value):
			return value
	return source.stem


def confirmed(fit, data=None):
	receipt = fit.with_suffix(".receipt")
	if not receipt.exists():
		receipt = fit.with_suffix(".failed")
		if not receipt.exists() or not receipt.stat().st_size:
			return False
	try:
		link = receipt.read_text().strip()
	except (OSError, UnicodeError):
		return False
	if not re.fullmatch(r"https?://[^/]+/rides/[\w-]+", link):
		return False
	if "/rides/cybercycle-" in link:
		content = data if data is not None else fit.read_bytes()
		return link.endswith("/rides/cybercycle-" + hashlib.sha256(content).hexdigest())
	# Legacy paired imports used opaque ride IDs.
	return receipt.suffix == ".receipt"


def summary(path):
	fit = path.with_suffix(".fit")
	end = path.with_suffix(".end")
	state = end.read_text() if end.exists() else "interrupted"
	name = path.stem
	date = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
	stats = "duration / distance unknown"
	if path.suffix == ".jsonl":
		first, last = edges(path)
		start = json.loads(first)
		if "utc" in start:
			name = start.get("route", "Unknown route")
			date = datetime.fromtimestamp(start["utc"]).strftime("%Y-%m-%d %H:%M:%S")
			try:
				row = json.loads(last)
				stats = f'{row["utc"]-start["utc"]}s elapsed / {row["distance"]/1000:.2f} km'
			except (KeyError, ValueError):
				state = "interrupted - damaged tail"
		else:
			span = json.loads(last)["t"] - start["t"]
			date = datetime.fromtimestamp(legacy_clock(path, span)).strftime("%Y-%m-%d %H:%M:%S")
			state = "reconstructed (file time)"
			stats = f"{span:.0f}s, no GPS or distance; " + ", ".join(k for k in ("watts", "cadence", "speed") if k in start)
	elif path.suffix == ".log":
		state = "legacy"
		stats = "helper log only - inspect for readings, no sample clock"
	elif path.suffix == ".fit":
		state = "unknown finish"
		cache = path.with_suffix(".metadata")
		if cache.exists() and cache.stat().st_mtime >= path.stat().st_mtime:
			date, stats = json.loads(cache.read_text())
	else:
		state = "legacy"
		first, last = edges(path)
		fields = last.split()
		if fields[0] == "CCPose" and len(fields) >= 5 or name.endswith("route-results"):
			elapsed = float(fields[1] if fields[0] == "CCPose" else fields[0])
			date = datetime.fromtimestamp(legacy_clock(path, elapsed)).strftime("%Y-%m-%d %H:%M:%S")
			state = "reconstructed (file time)"
		if name.endswith("route-results"):
			row = last.split()
			power = "power column" if len(row) >= 9 else "no power"
			stats = f"{row[0]}s / {row[1]} m progress; {power}, no GPS or RPM"
			if "Trial " in last:
				raise ValueError("No recorded progress")
		else:
			fields = last.split()
			stats = (fields[1] + "s elapsed; " if fields and fields[0] == "CCPose" else "") + "pose capture; no watts or RPM"
	status = "journal"
	if fit.exists():
		status = "FIT on disk"
		if fit.with_suffix(".failed").exists():
			status = "upload unconfirmed - check Tudo before retry"
		if confirmed(fit):
			status = "uploaded"
		elif fit.with_suffix(".receipt").exists():
			status = "receipt mismatch - check Tudo"
	elif state == "legacy":
		status = "summary only"
	if path.with_suffix(".name").exists():
		name = ride_name(path)
	return f"{date} | {name} | {stats} | {state} | {status}"


def catalog(folder):
	found = {}
	for root in (folder, folder.parent, Path("exports")):
		for pattern in ("*.jsonl", "*.fit", "*-route-results.txt", "*-captures.txt", "capture-*.txt", "*-poses.txt", "captures.txt", "route-results.txt", "*.log"):
			for path in root.glob(pattern):
				if path.suffix == ".log":
					if not re.search(r"\d{8}-\d{6}$", path.stem) or path.with_suffix(".jsonl").exists():
						continue
				if path.is_symlink() or not path.is_file():
					continue
				if path.suffix == ".fit" and any(path.with_suffix(ext).exists() for ext in (".jsonl", ".txt")):
					continue
				key = hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:20]
				try:
					label = summary(path)
				except (OSError, ValueError, IndexError, KeyError, TypeError, OverflowError):
					label = path.name + " | unreadable summary"
				found[key] = (path, label)
	return found


def action(source, command, show):
	fit = source.with_suffix(".fit")
	receipt = fit.with_suffix(".receipt")
	if command == "view":
		if fit.exists():
			messages = verify(fit.read_bytes())
			session = messages["session_mesgs"][0]
			if source.suffix == ".fit":
				date = session["start_time"].astimezone().strftime("%Y-%m-%d %H:%M:%S")
				stats = f'{session["total_timer_time"]}s / {session.get("total_distance", "?")} m'
				publish(fit.with_suffix(".metadata"), json.dumps([date, stats]))
			show(f'{fit} | {session["start_time"].astimezone()} | {session["total_timer_time"]}s / {session.get("total_distance", "unknown")} m'
				+ (" | " + receipt.read_text() if receipt.exists() else ""))
		else:
			info = summary(source)
			if " | reconstructed" in info:
				stat = source.stat()
				info += " | Last write " + str(datetime.fromtimestamp(stat.st_mtime).astimezone())
				if hasattr(stat, "st_birthtime"):
					info += " | Created " + str(datetime.fromtimestamp(stat.st_birthtime).astimezone())
				try:
					rows = reconstruct(source)
				except ValueError:
					show(str(source) + " | " + info + " | Too few or ambiguous readings")
					return
				info += " | Last block, estimated from last write minus elapsed. Missing: " + ", ".join(
					key for key in ("power", "cadence", "position_lat", "distance", "speed") if not any(key in row for row in rows))
				if source.suffix == ".jsonl":
					info += " | Helper duration " + str(rows[-1]["utc"] - rows[0]["utc"]) + " s"
			elif source.suffix == ".jsonl":
				keys = set()
				for line in source.read_bytes().splitlines():
					try:
						keys.update(json.loads(line))
					except ValueError:
						info += " | Incomplete last line may be skipped on recovery"
						break
				missing = [key for key in ("power", "cadence", "position_lat", "speed", "grade") if key not in keys]
				if missing and "utc" in keys:
					info += " | Missing: " + ", ".join(missing)
			show(str(source) + " | " + info)
		return
	show("Saving and checking FIT..." + (" | Tudo upload not requested" if command == "local" else ""))
	try:
		if not fit.exists():
			if receipt.exists() or fit.with_suffix(".failed").exists():
				raise ValueError("Missing original")
			if " | reconstructed" in summary(source):
				save_verified(fit, reconstruct(source))
			else:
				export(source, recover_tail=not source.with_suffix(".end").exists())
		data = fit.read_bytes()
		verify(data)
	except Exception:
		step = "verify existing FIT" if fit.exists() else "export journal"
		show(f"Export failed - cannot {step}. Check History and SDK | {source}")
		return
	accepted = confirmed(fit, data)
	if receipt.exists() and not accepted:
		show("FIT saved locally | Receipt mismatch - check Tudo and original FIT")
	elif accepted:
		show(f"FIT saved locally | Tudo uploaded | {fit}")
	elif command == "upload":
		failure = fit.with_suffix(".failed")
		try:
			failure.touch()
		except OSError:
			show("FIT saved locally | Tudo not attempted - cannot mark upload, retry")
			return
		show(f"FIT saved locally | Uploading to Tudo... | {fit}")
		try:
			link = upload(data, ride_name(source)) if source.with_suffix(".name").exists() else upload(data)
		except HTTPError as error:
			show(f"FIT saved locally | Tudo HTTP {error.code} - check Tudo before retry | {fit}")
		except KeyError:
			show(f"FIT saved locally | Check Tudo pairing - retry | {fit}")
		except Exception as error:
			show(f"FIT saved locally | Tudo unconfirmed ({type(error).__name__}) - check Tudo before retry | {fit}")
		else:
			try:
				publish(receipt, link)
			except OSError:
				# Keep a second durable acknowledgement if receipt replacement is busy.
				try:
					failure.write_text(link)
				except OSError:
					pass
				show("FIT saved locally | Tudo confirmed, local receipt missing - check Tudo")
				return
			show(f"FIT saved locally | Tudo uploaded | {fit} | {link}")
			try:
				failure.unlink(missing_ok=True)
			except OSError:
				print("Could not clear upload marker", flush=True)
	elif fit.with_suffix(".failed").exists():
		show("FIT saved locally | Tudo unconfirmed - check Tudo before retry")
	else:
		show(f"FIT saved locally | Tudo upload not requested | {fit}")


def restore_finish(pose, folder):
	"""Reconcile the last request locally. Never replay a network job."""
	panel = pose / "finish.txt"
	try:
		previous = panel.read_text() if panel.exists() else ""
	except OSError:
		previous = ""
	# Discard stale commands before publishing a recovered ride for fresh input.
	for filename in ("finish-job.txt", "history-job.txt", "save-fit.txt"):
		(pose / filename).unlink(missing_ok=True)
	if previous.startswith("ready "):
		key = previous.split(" ")[1]
		if re.fullmatch(r"[\w-]+", key) and (folder / (key + ".jsonl")).exists() and not (folder / (key + ".end")).exists():
			finish_status(pose, folder / (key + ".jsonl"), "Export failed - interrupted journal. Recover via History.", start=True)
			return
	state = folder / "last-finish.txt"
	if not state.exists():
		# Pre-checkpoint helpers left the ride identity only in the live panel.
		if not previous.startswith(("result ", "working ")):
			panel.unlink(missing_ok=True)
			return
		key, space, message = previous.split(" ", 1)[1].partition(" ")
		if not re.fullmatch(r"[\w-]+", key) or not (folder / (key + ".end")).exists():
			panel.unlink(missing_ok=True)
			return
		finish_status(pose, folder / (key + ".jsonl"), message, start=True)
	key, space, message = state.read_text().partition(" ")
	if not space or not re.fullmatch(r"[\w-]+", key):
		panel.unlink(missing_ok=True)
		return
	source = folder / (key + ".jsonl")
	fit = source.with_suffix(".fit")
	try:
		verify(fit.read_bytes())
	except Exception:
		local_only = "upload not requested" in message
		message = "Export failed - FIT missing or invalid, check History"
		if local_only:
			message += " | Tudo upload not requested"
	else:
		if confirmed(fit):
			message = "FIT saved locally | Tudo uploaded"
		elif fit.with_suffix(".receipt").exists():
			message = "FIT saved locally | Receipt mismatch - check Tudo and original FIT"
		elif "Tudo uploaded" in message:
			message = "FIT saved locally | Tudo receipt missing - check Tudo before retry"
		elif "upload not requested" in message and not fit.with_suffix(".failed").exists():
			message = "FIT saved locally | Tudo upload not requested"
		elif "Uploading to Tudo" in message or "Saving and checking" in message or "Export failed" in message:
			message = "FIT saved locally | Tudo unconfirmed - check Tudo before retry"
	finish_status(pose, source, message, start=True)


def serve(pose, folder, recorder=None):
	folder = folder.resolve()
	folder.mkdir(parents=True, exist_ok=True)
	items = {}
	refresh = 0
	jobs = [pose / "finish-job.txt", pose / "history-job.txt"]
	while True:
		try:
			retry_panel(pose)
			if time.monotonic() >= refresh:
				items = catalog(folder)
				lines = [key + " " + label.replace("\n", " ") for key, (_, label) in items.items()]
				try:
					publish(pose / "history.txt", "\n".join(sorted(lines, key=lambda line: line[21:], reverse=True)))
				except OSError:
					print("History list busy", flush=True)
				refresh = time.monotonic() + 8
			for job in jobs:
				if not job.exists():
					continue
				value = job.read_text().strip()
				if not value.endswith("!"):
					continue
				job.unlink()
				parts = value[:-1].split()
				if len(parts) not in (2, 3):
					continue
				key, command, *request = parts
				result_key = key
				if request and job == jobs[1] and re.fullmatch(r"[0-9]+", request[0]):
					result_key += "-" + request[0]
				if command not in ("view", "local", "upload"):
					continue
				if job == jobs[0]:
					source = folder / (key + ".jsonl")
					state = folder / "last-finish.txt"
					if source.parent != folder or not state.exists():
						continue
					if not state.read_text().startswith(key + " "):
						continue
					if not source.with_suffix(".end").exists():
						finish_status(pose, source, "Export failed - journal interrupted. Use History.")
						continue
					def show(message):
						finish_status(pose, source, message)
				else:
					if key not in items:
						publish(pose / "history-result.txt", result_key + " Ride unavailable. Reopen History.")
						continue
					source, label = items[key]
					if label.endswith(("summary only", "unreadable summary")):
						command = "view"
					def show(message):
						if command != "view" and source.parent == folder and source.suffix == ".jsonl":
							finish_status(pose, source, message)
						try:
							publish(pose / "history-result.txt", result_key + " " + message)
						except OSError:
							print("History result busy", flush=True)
				if recorder and recorder.path and source == recorder.path.resolve():
					show("Active ride - finish via Save Ride first")
					continue
				try:
					action(source, command, show)
				except Exception:
					show(f"Could not confirm save or upload - check History | {source}")
				refresh = 0
		except Exception as error:
			print("History bridge:", type(error).__name__, flush=True)
		time.sleep(.25)

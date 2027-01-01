"""Read-only mirror for the existing climb helper's text output."""
if __package__:
	from . import route_trial
	from .ride_stats import RideStats
else:
	import route_trial
	from ride_stats import RideStats
import ctypes
import re
import sys
import time
from pathlib import Path

class WorkoutFeed:
	"""Keep fresh power independent of brief CET file rewrites."""
	def __init__(self, stats):
		self.stats = stats
		self.last_active = None

	def update(self, now, distance, watts, stopped=False):
		if stopped:
			self.last_active = None
			distance = None
		elif distance is not None:
			self.last_active = now
		elif self.last_active is not None and 0 <= now - self.last_active < .55:
			# Keep the last route position only for accounting. No input or
			# power is synthesized and the on-screen steering state stays blank.
			distance = self.stats.progress
		self.stats.update(now, distance, watts)
		return self.stats.fields(watts)


def read_progress(row):
	"""Read metres with either the original prefix or the lap-aware prefix."""
	return re.search(r"(?:Steering|Preview)\s*\|\s*(?:Lap\s+\d+\s*\|\s*)?([0-9.]+) / ([0-9.]+)", row)


def mirror(log, pose, out):
	handle = ctypes.windll.kernel32.OpenProcess(0x100000, False, int(sys.argv[5]))
	if not handle:
		raise RuntimeError("Helper unavailable")
	route = Path(sys.argv[6])
	stats = RideStats(route_trial.load_route(route))
	feed = WorkoutFeed(stats)
	bridge = route_trial.QZBridge(sys.argv[4])
	assert not bridge.enabled
	bridge.start()
	level = "--"
	armed = "--enable-resistance" in sys.argv[7:]
	grade = "--"
	last = 0
	seq = 0
	with log.open() as stream:
		published = None
		while ctypes.windll.kernel32.WaitForSingleObject(handle, 0) == 258:
			now = time.time()
			for line in stream:
				if line.startswith("UI route loaded: "):
					route = Path(line.partition(": ")[2].strip())
					stats = RideStats(route_trial.load_route(route))
					feed = WorkoutFeed(stats)
					grade, last = "--", 0
				if line.startswith("Parked rejoin at "):
					stats.reset()
				if line.startswith("DirCon sent "):
					level = line.strip().split("=")[-1]
				if line.startswith(("Resistance disarmed", "QZ disconnected", "QZ load unknown", "QZ rejected", "Unconfirmed", "DirCon disconnected", "DirCon connect failed")):
					armed = False
				if line.startswith("QZ watts="):
					fields = dict(item.split("=") for item in line.split()[1:])

					grade = fields["effective_grade_percent"]
					last = min(now, log.stat().st_mtime)
			try:
				status = pose / "route-status.txt"
				row = status.read_text().strip()
				message = (pose / "route-pose.txt").read_text().strip()
				active = message not in ("", "stop") and 0 <= now - status.stat().st_mtime < .55
				speed = re.search(r"Actual ([0-9.]+) mph", row)
				progress = read_progress(row)
				if active and "Resistance OFF |" in row:
					armed = False
				sample = bridge.sample()
				if sample and seq % 50 == 0:
					print("QZ fresh", sample["fresh"], "RPM", sample["cadence"], flush=True)
				fresh = sample and sample["fresh"]
				moving = active and speed and progress and "Steering | OFF" not in row
				bend = re.search(r"Bend ([0-9.]+)", row) if moving else None
				seq += 1
				values = [seq, speed[1] if moving else "--", sample["watts"] if fresh and sample["watts"] is not None else "--", grade if moving and now-last < 1.6 else "--", progress[1] if moving else "--", progress[2] if moving else "--",
					"ARMED" if armed else "OFF", level if armed else "--", bend[1] if bend else "--",
					sample["cadence"] if fresh and sample["cadence"] is not None and sample["cadence"] < 32767 else "--", "LEFT" if "to LEFT" in row else "RIGHT" if "to RIGHT" in row else "CENTER"]
				# A stopped bike still has a live session and real zero-watt samples.
				waiting = active and "Waiting for QZ power" in row
				total = re.search(r"\| Total ([0-9.]+)", row)
				distance = float(total[1] if total else progress[1]) if moving else stats.progress if waiting else None
				stopped = message == "stop" or "Steering | OFF" in row
				values.extend(feed.update(time.monotonic(), distance,
					sample["watts"] if fresh else None, stopped))
				# Preserve fields 1-18. Field 19 carries absolute route metres while moving.
				meta = (str(route.resolve()), len(stats.ascent) - 1, armed)
				if meta != published:
					sidecar = out.with_name("ride-route.txt")
					temp = sidecar.with_suffix(".tmp")
					temp.write_text(f"{meta[0]}\n{meta[1]}\n", encoding="utf8")
					temp.replace(sidecar)
					published = meta
				tmp = out.with_suffix(".tmp")
				if moving and total:
					values.append(total[1])
				tmp.write_text(" ".join(map(str, values)) + chr(10), encoding="ascii")
				tmp.replace(out)
			except OSError:
				pass
			time.sleep(.1)

if __name__ == "__main__":
	mirror(*map(Path, sys.argv[1:4]))

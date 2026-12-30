"""Offline comparison of a recorded V1 route and a gently smoothed private copy."""

import argparse
import json
import math
from pathlib import Path

if __package__:
	from . import route_trial as trial
else:
	import route_trial as trial


def smooth(points):
	"""Reduce changes in curvature using adjacent samples only, never nearby roads."""
	path = points[:]
	for _ in range(100):
		updated = path[:]
		for i in range(2, len(path) - 2):
			# Descend the squared second-difference penalty. The fourth difference
			# vanishes on straight lines and constant second differences.
			a, b, c, d, e = path[i-2:i+3]
			x, y, z = points[i]
			dx = c[0] - x + (4 * (b[0] + d[0]) - (a[0] + e[0]) - 6 * c[0]) / 9
			dy = c[1] - y + (4 * (b[1] + d[1]) - (a[1] + e[1]) - 6 * c[1]) / 9
			scale = 0.10 / max(0.10, math.hypot(dx, dy))
			updated[i] = (x + dx * scale, y + dy * scale, z)
		path = updated
	return path


def geometry(points):
	headings = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(points, points[1:])]
	turns = [math.degrees(math.remainder(b - a, math.tau)) for a, b in zip(headings, headings[1:])]
	return {
		"total_turn_change_deg": sum(abs(b - a) for a, b in zip(turns, turns[1:])),
		"peak_turn_deg_per_sample": max(map(abs, turns)),
		"minimum_preview_mph": min(trial.corner_limits(points)) / 0.44704,
	}


def compare(points, candidate):
	print(f"Maximum movement: {max(math.dist(a, b) for a, b in zip(points, candidate)):.3f} m")
	for name, path in (("recorded", points), ("smoothed", candidate)):
		print(name, geometry(path))
		for direction, road in (("forward", path), ("reverse", path[::-1])):
			for mph in (17, 20, 25, 30):
				runs = [trial.simulate(road, mph * 0.44704, offset) for offset in (-0.5, 0, 0.5)]
				finished = [run for run in runs if run["result"] == "End of steering section"]
				stops = [(run["progress"], run["result"]) for run in runs if run not in finished]
				mean = sum(run["mean"] for run in finished) / len(finished) if finished else None
				print(direction, mph, "mph", len(finished), "/ 3 finished, mean error (m)", mean, "stops", stops)


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("route", type=Path)
	parser.add_argument("output", type=Path, help="New local route, never overwritten")
	args = parser.parse_args()
	original = trial.load_route(args.route)
	candidate = smooth(original)
	for a, b in zip(candidate, candidate[1:]):
		if not 0.75 <= math.dist(a[:2], b[:2]) <= 1.01:
			parser.error("Smoothed spacing outside V1 bounds. Keep the recorded path.")
	compare(original, candidate)
	with args.output.open("x", encoding="utf8") as output:
		json.dump({"version": 1, "path": candidate}, output, separators=(",", ":"))
		output.write("\n")

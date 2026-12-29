import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export function lastRide(log) {
	const points = [];
	let previous = -1;
	for (const line of log.trim().split(/\r?\n/)) {
		const [label, time, ...fields] = line.trim().split(/\s+/);
		const t = Number(time);
		if (label !== 'CCPose' || !Number.isFinite(t)) throw Error('Invalid pose row');
		if (t <= previous) points.length = 0;
		previous = t;
		if (fields[0] === 'unmounted' || fields[0] === 'no-player') continue;
		const [x, y, z, fx, fy] = fields.map(Number);
		if (fields.length !== 6 || !fields.map(Number).every(Number.isFinite) || Math.hypot(fx, fy) < 0.1) {
			throw Error('Invalid mounted pose at ' + t);
		}
		const last = points.at(-1);
		const step = last ? Math.hypot(x - last.x, y - last.y) : 0;
		if (last && (t - last.t > 0.5 || step > 10)) throw Error('Trace gap at ' + t);
		points.push({ t, x, y, z, heading: Math.atan2(fy, fx), distance: (last?.distance ?? 0) + step });
	}
	return points;
}

// Evaluate steering geometry only. Positive curvature points left in XY.
export function preview(points, lookahead = 8) {
	if (!(lookahead > 0)) throw Error('Expected a positive lookahead');
	const rows = [];
	let j = 1;
	for (const point of points) {
		const goal = point.distance + lookahead;
		while (j < points.length && points[j].distance < goal) j++;
		if (j >= points.length) break;
		const a = points[j - 1];
		const b = points[j];
		const fraction = (goal - a.distance) / (b.distance - a.distance);
		const dx = a.x + fraction * (b.x - a.x) - point.x;
		const dy = a.y + fraction * (b.y - a.y) - point.y;
		const forward = dx * Math.cos(point.heading) + dy * Math.sin(point.heading);
		if (forward <= 0) throw Error('Target behind motorcycle at ' + point.t);
		const lateral = dy * Math.cos(point.heading) - dx * Math.sin(point.heading);
		rows.push({ t: point.t, curvature: 2 * lateral / (dx * dx + dy * dy) });
	}
	return rows;
}

// A fixed spatial grid separates the rider's line from their throttle history.
export function distancePath(points) {
	const length = points.at(-1)?.distance ?? 0;
	if (length < 12) throw Error('Need at least 12 units of travel');
	const path = [];
	let j = 1;
	for (let s = 0; s <= Math.floor(length); s++) {
		while (j < points.length - 1 && (points[j].distance < s ||
			points[j].distance === points[j - 1].distance)) j++;
		const a = points[j - 1], b = points[j];
		if (b.distance === a.distance) break;
		const fraction = (s - a.distance) / (b.distance - a.distance);
		path.push(['x', 'y', 'z'].map(key => a[key] + fraction * (b[key] - a[key])));
	}
	// Smooth over five distance samples without shifting either endpoint.
	return path.map((point, i) => {
		if (i < 2 || i + 2 >= path.length) return point;
		return point.map((value, k) => (path[i-2][k] + 2 * path[i-1][k] + 3 * value
			+ 2 * path[i+1][k] + path[i+2][k]) / 9);
	});
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
	const points = lastRide(readFileSync(process.argv[2], 'utf8'));
	const rows = preview(points);
	if (!rows.length) throw Error('Need more than eight horizontal units of path');
	const values = rows.map(row => row.curvature);
	if (process.argv[3]) {
		const path = distancePath(points);
		writeFileSync(process.argv[3], JSON.stringify({ version: 1, path }) + '\n', { flag: 'wx' });
		console.log('Saved distance samples:', path.length);
	}
	console.log({ samples: points.length, horizontalLength: points.at(-1).distance,
		previews: rows.length, minCurvature: Math.min(...values), maxCurvature: Math.max(...values) });
}

import { performance } from 'node:perf_hooks';
import { pathToFileURL } from 'node:url';

export function sample(frame, elapsedMs) {
	const data = JSON.parse(frame);
	const workout = data?.msg === 'workout' ? data.content : data;
	if (!workout || typeof workout !== 'object') return null;
	const row = { elapsedMs };
	for (const key of ['deviceConnected', 'devicePaused', 'watts', 'cadence', 'rpm', 'speed', 'heart']) {
		const value = workout[key];
		if (typeof value === 'boolean' || Number.isFinite(value)) row[key] = value;
	}
	return Object.keys(row).length > 1 ? row : null;
}

export function observe(url, seconds) {
	const endpoint = new URL(url);
	if (!['ws:', 'wss:'].includes(endpoint.protocol) || endpoint.username || endpoint.password ||
		!Number.isInteger(seconds) || seconds < 1 || seconds > 600) {
		throw new Error('Expected a WebSocket URL without credentials and 1–600 seconds');
	}
	const socket = new WebSocket(endpoint);
	const start = performance.now();
	let count = 0;
	const timeout = setTimeout(() => socket.close(), seconds * 1000);
	socket.onmessage = ({ data }) => {
		if (typeof data !== 'string') return;
		try {
			const row = sample(data, Math.round(performance.now() - start));
			if (row) {
				console.log(JSON.stringify(row));
				count++;
			}
		} catch {
			console.error('Skipped invalid JSON');
		}
	};
	socket.onerror = () => {
		console.error('QZ connection failed');
		process.exitCode = 1;
	};
	socket.onclose = () => {
		clearTimeout(timeout);
		console.error('Samples received:', count);
		if (!count) process.exitCode = 1;
	};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
	observe(process.argv[2], Number(process.argv[3] ?? 90));
}

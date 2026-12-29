import test from 'node:test';
import assert from 'node:assert/strict';
import { sample } from '../experiments/qz.mjs';

test('fake bike preserves zero, drops identifiers and exposes disconnect', () => {
	for (const watts of [0, 50, 100, 0]) {
		const frame = JSON.stringify({ watts, deviceId: 'private' });
		assert.deepEqual(sample(frame, 10), { elapsedMs: 10, watts });
	}
	assert.deepEqual(sample('{"msg":"workout","content":{"deviceConnected":false}}', 20),
		{ elapsedMs: 20, deviceConnected: false });
	assert.equal(sample('{}', 30), null);
});

// Ideal planar game with direct curvature authority and fixed braking.
// Synthetic road y = 2 sin(x / 10) has bends in both directions.
function ride(cutoff) {
	let x = 0;
	let y = 0;
	let heading = Math.atan(0.2);
	let speed = 0;
	let lastCommand = 0;
	let maxError = 0;
	const road = distance => 2 * Math.sin(distance / 10);
	for (let tick = 0; tick < 2000; tick++) {
		if (tick < cutoff) lastCommand = tick;
		const expired = tick - lastCommand >= 10;
		const target = expired || x >= 60 ? 0 : 4;
		speed += Math.max(-0.2, Math.min(0.1, target - speed));
		const lateral = road(x + 3) - y;
		const offset = lateral * Math.cos(heading) - 3 * Math.sin(heading);
		const curvature = 2 * offset / (9 + lateral ** 2);
		heading += speed * curvature * 0.05;
		x += speed * Math.cos(heading) * 0.05;
		y += speed * Math.sin(heading) * 0.05;
		maxError = Math.max(maxError, Math.abs(y - road(x)));
		if (speed === 0) return { x, maxError, expired };
	}
	assert.fail('failed to stop');
}

test('fake game tracks both bends and brakes at finish', () => {
	const result = ride(Infinity);
	assert.ok(result.x >= 60 && result.x < 63);
	assert.ok(result.maxError < 0.2);
});

test('fake game stops early on sender loss', () => {
	const result = ride(100);
	assert.ok(result.expired && result.x > 15 && result.x < 22);
});

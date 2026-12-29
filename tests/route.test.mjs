import test from 'node:test';
import assert from 'node:assert/strict';
import { lastRide, preview, distancePath } from '../experiments/route.mjs';

test('uniform distance survives a pause and different recording speeds', () => {
	const ride = xs => lastRide(xs.map((x, i) => 'CCPose ' + i / 10 + ' ' + x + ' 0 ' + x / 2 + ' 1 0 0').join('\n'));
	const a = distancePath(ride([0, 0, 3, 3, 3, 7, 12, 12]));
	assert.deepEqual(a, distancePath(ride([0, 6, 12])));
	assert.equal(a.length, 13);
	assert.deepEqual(a[8], [8, 0, 4]);
});

test('latest capture ignores previous route and interpolates straight ahead', () => {
	const points = lastRide('CCPose 9 unmounted\nCCPose 0 0 0 0 1 0 0\nCCPose 0.1 3 0 1 1 0 0');
	assert.equal(points.length, 2);
	assert.equal(preview(points, 2)[0].curvature, 0);
});

test('mirrored bends reverse curvature with the same magnitude', () => {
	for (const sign of [-1, 1]) {
		const points = lastRide('CCPose 0 0 0 0 1 0 0\nCCPose 0.1 3 ' + sign * 4 + ' 0 1 0 0');
		assert.equal(preview(points, 5)[0].curvature, sign * 8 / 25);
	}
});

test('reject gaps and targets behind the bike', () => {
	assert.throws(() => lastRide('CCPose 0 0 0 0 1 0 0\nCCPose 1 1 0 0 1 0 0'), /gap/);
	assert.throws(() => preview(lastRide('CCPose 0 0 0 0 1 0 0\nCCPose 0.1 -3 0 0 1 0 0'), 2), /behind/);
});

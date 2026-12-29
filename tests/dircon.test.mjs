import test from 'node:test';
import assert from 'node:assert/strict';
import { decoder } from '../experiments/dircon.mjs';

test('fragmented and combined notifications preserve coast and signed power', () => {
	const rows = [];
	const parse = decoder(row => rows.push(row));
	const prefix = '01060000001c00002ad200001000800000805f9b34fb6402';
	const stream = Buffer.from(prefix + '1904600001001e000000' + prefix + '000000000000ffff0000', 'hex');
	parse(stream.subarray(0, 8));
	parse(stream.subarray(8));
	assert.deepEqual(rows, [
		{ speedKph: 10.49, rpm: 48, watts: 30 },
		{ speedKph: 0, rpm: 0, watts: -1 }
	]);
});

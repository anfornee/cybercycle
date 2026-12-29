import { connect } from 'node:net';
import { pathToFileURL } from 'node:url';

const bike = Buffer.from('00002ad200001000800000805f9b34fb', 'hex');

export function decoder(emit) {
	let pending = Buffer.alloc(0);
	return chunk => {
		pending = Buffer.concat([pending, chunk]);
		while (pending.length >= 6) {
			const end = 6 + pending.readUInt16BE(4);
			if (pending.length < end) return;
			const frame = pending.subarray(0, end);
			pending = pending.subarray(end);
			if (frame[0] !== 1 || frame[1] !== 6 || frame[3] !== 0 ||
				!frame.subarray(6, 22).equals(bike)) continue;
			if (end !== 34 || frame.readUInt16LE(22) !== 0x264) {
				throw new Error('Unexpected indoor bike data layout');
			}
			emit({
				speedKph: frame.readUInt16LE(24) / 100,
				rpm: frame.readUInt16LE(26) / 2,
				watts: frame.readInt16LE(30)
			});
		}
	};
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
	const start = performance.now();
	const socket = connect(Number(process.argv[3] ?? 36866), process.argv[2]);
	let count = 0;
	const parse = decoder(row => {
		console.log(JSON.stringify({ ms: Math.round(performance.now() - start), ...row }));
		count++;
	});
	socket.once('connect', () => {
		// Enable notifications only. No characteristic writes.
		socket.write(Buffer.concat([Buffer.from([1, 5, 1, 0, 0, 17]), bike, Buffer.from([1])]));
	});
	socket.on('data', chunk => {
		try {
			parse(chunk);
		} catch (error) {
			socket.destroy(error);
		}
	});
	socket.on('error', error => {
		console.error(error.message);
		process.exitCode = 1;
	});
	const timer = setTimeout(() => socket.destroy(), 30000);
	socket.on('close', () => {
		clearTimeout(timer);
		console.error('Samples:', count);
		if (!count) process.exitCode = 1;
	});
}

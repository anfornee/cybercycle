# Local ride records

Proposed session header includes schema version, start UTC, source versions, calibration and route revision. Store elapsed monotonic time, sequence, source and quality for each observation. Preserve source units alongside normalized power (W), cadence (rpm), speed (m/s) and heart rate (bpm). Distinguish missing, stale, estimated and valid zero.

Keep bike speed, modeled speed, actual game speed, game pose, grade, requested load and observed load distinct. Record pause, dropout, override and stop events. Append locally with recoverable checkpoints. Mark interrupted rides incomplete and test recovery after a truncated final record.

Plan FIT export after checking SDK terms and field semantics. Use modeled distance for virtual rides, disclose the source and omit unavailable measurements. Keep Night City coordinates out of GPS fields. Validate timing, laps, totals and gaps with an independent reader. Verify Tudo import expectations before offering opt-in transfer. Keep local originals on failure.

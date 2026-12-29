# Proposed architecture

One local companion owns session state. A hardware adapter supplies observations and eventually accepts bounded load requests. A deterministic physics step converts effort and grade into target speed. A game adapter sends intent to the mod and returns observed pose and speed. Recording and displays consume the same session samples.

React and TypeScript inside Tauri with Rust for I/O are candidates. Keep physics callable directly without UI, transport or game dependencies. Start with CET Lua. Consider RED4ext C++ only after documenting a specific missing capability. Defer process splits and transport choice until probes establish available I/O.

## Local protocol sketch

For a first version exchange major version, session ID and capabilities before enabling movement. Reject incompatible versions and unknown control modes. Use sequence numbers per stream, capture time with clock domain, units and validity. Measure expiry on a local monotonic clock and bound upstream delays before accepting remote samples. Drop reordered or expired commands. Reconnect with a new session and explicit rearm.

Companion selects a route revision and sends expiring target speeds or stop. The game side owns steering and braking locally and reports route progress, fault state, mounted state, pose and actual speed. Both ends expire control independently. Prefer loopback if supported. A QZ device on a LAN may require a separate connection. Restrict control to the paired session.

## Offline tests

A fake bike replays watts, cadence, missing heart rate and frozen packets while logging attempted writes. A fake game integrates speed along a scripted hill and can pause or dismount. Replay with a controlled clock and compare speed, release timing and command bounds. Swap one real adapter at a time.

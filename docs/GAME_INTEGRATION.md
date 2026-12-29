# Game feasibility

## Hands-free control options · Proposed

Use the [source comparison](RESEARCH.md) to choose a probe. Record build, motorcycle, mods, frame rate and road conditions. Test each operation independently. Never let two controllers issue steering simultaneously.

1. **Built-in baseline.** While mounted on the selected road, try a pin beyond both bends. Check activation and repeatability against the recorded line. Reject destination routing if it chooses a different street. Separately test whether a mod can command slow, faster, slow and zero without cancelling steering or creeping at rest. Check combat and damage cancellation. A successful sightseeing trip alone fails the effort gate.
2. **Recorded path fallback.** If native pace or path control fails, check whether the mod can apply graded steering, throttle and brake independently. Verify sign and release with short pulses. If Lua lacks a required operation, inspect script bindings before evaluating a version-specific RED4ext adapter. Block the stock bike milestone if control remains unavailable.
3. **Local tracking.** Resample the trace by distance. Project the mounted pose onto a nearby forward segment using heading and height. Aim ahead by a bounded distance that grows with speed. In vehicle coordinates estimate curvature as twice lateral target offset divided by squared planar target range. Calibrate curvature to steering on the chosen bike and limit steering rate. Test oscillation, low-speed balance and frame-time spikes. Never advance the target by wall time.
4. **Pace and stopping.** Cap effort-derived speed by bend severity and remaining braking distance. Compare actual speed with target to select throttle or brake. Keep tracking during normal coast and finish braking. On lost pose, corridor breach, obstruction or expired command, cancel propulsion and brake locally while control is valid. Avoid snapping back or teleporting. Verify actual rest and latch stopped. Test mod unload separately since an unloaded script cannot run its watchdog.

Score both approaches against the same [ride criteria](MVP.md). Traffic avoidance is unverified. Use a clear course and block unattended operation in traffic until obstacle detection is demonstrated.

CET supports Lua scripting. Mounted vehicle access, motion authority, safe input release, world scale, road slope and navigation remain open.

1. Log game and mod versions. Observe mount, position, heading, pause and dismount on an existing motorcycle. Compare stationary noise with a straight drive.
2. In a clear area use a brief low-speed synthetic request with an expiry. Verify manual brake priority, steering, collision response and release on timeout or unload. Reject persistent throttle. Test companion loss before adding live effort.
3. Compare repeated uphill and downhill traces. Estimate rise over horizontal distance only after validating axes and scale. Smooth over distance and reject jumps, airborne segments and near-zero run. Vehicle pitch may reflect acceleration. Disable terrain output when confidence drops.

Maintain a tested version matrix for game, CET, mod and any native dependency. After patches disable actuation on unvalidated combinations until mount, motion, stop and reconnect checks pass. Provide a clean mod removal path. Investigate native hooks only if a recorded Lua limitation warrants the maintenance cost.

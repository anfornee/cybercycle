# Game feasibility

CET supports Lua scripting. Mounted vehicle access, motion authority, safe input release, world scale, road slope and navigation remain open.

1. Log game and mod versions. Observe mount, position, heading, pause and dismount on an existing motorcycle. Compare stationary noise with a straight drive.
2. In a clear area use a brief low-speed synthetic request with an expiry. Verify manual brake priority, steering, collision response and release on timeout or unload. Reject persistent throttle. Test companion loss before adding live effort.
3. Compare repeated uphill and downhill traces. Estimate rise over horizontal distance only after validating axes and scale. Smooth over distance and reject jumps, airborne segments and near-zero run. Vehicle pitch may reflect acceleration. Disable terrain output when confidence drops.

Maintain a tested version matrix for game, CET, mod and any native dependency. After patches disable actuation on unvalidated combinations until mount, motion, stop and reconnect checks pass. Provide a clean mod removal path. Investigate native hooks only if a recorded Lua limitation warrants the maintenance cost.

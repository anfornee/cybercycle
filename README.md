# CyberCycle 2077

Ride through Night City on an indoor bike. The goal is a local simulator where pedaling drives a vehicle and hills change physical resistance.

**Milestone 1 complete.** Hands-free steering and power-driven riding passed rider review. [Milestone 2](docs/ROADMAP.md) is open for resistance recovery. See the [local testing guide](experiments/PHASE1.md) for ride evidence and the [hardware gate](docs/HARDWARE_INTEGRATION.md) before enabling writes.

With Cyberpunk closed, open **CyberCycle Ride**. **Regular play** turns off Ghost Mode and restores random chases, then exits. **Capture only** and **Full ride** enable both Peaceful Rides settings and exit. Start the game yourself. For capture or riding, reopen the launcher while parked and choose the mode again. If either setting is off while the game is running, close the game and prepare the mode again.

**Capture only** records or browses routes. **Full ride** loads 6th Street automatically before QZ and arming. If the file is missing, choose a route on desktop. While parked with capture stopped and the CET overlay closed, double-click the right stick or press **F7** for the [route selector and linked elevation profile](docs/ROUTE_BUILDER.md#parked-route-selector). For [Save Ride and History](docs/RIDE_TELEMETRY.md#ride-history-and-explicit-tudo-import), double-click the left stick while mounted and parked or press **F8**.

The [live HUD](docs/UI_UX.md#live-climb-hud) shows [capture and alignment messages](docs/UI_UX.md#simulator-guidance-row) below the ride metrics. **RES OFF** means resistance control is unavailable. See the [current recovery steps](docs/ROADMAP.md) before retrying.

Start with the [vision](docs/VISION.md), [milestones](docs/ROADMAP.md), [research evidence](docs/RESEARCH.md) and [decision log](docs/DECISIONS.md).

| Area | Design |
| --- | --- |
| companion/ | [Desktop controls and HUD](docs/UI_UX.md), [hardware](docs/HARDWARE_INTEGRATION.md), [ride data](docs/RIDE_TELEMETRY.md) |
| game-mod/ | [Motorcycle experiments](docs/GAME_INTEGRATION.md) |
| physics/ | [Cycling model](docs/CYCLING_PHYSICS.md) |
| protocol/ | [Adapter contracts](docs/ARCHITECTURE.md) |
| experiments/ | Isolated feasibility probes and findings |
| assets/ | Original or cleared art |
| tests/ | Simulated sessions and regression fixtures |

[Route design](docs/ROUTE_BUILDER.md) starts with recorded paths. All directories above are reserved for future work.

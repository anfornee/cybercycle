# CyberCycle 2077

Ride through Night City on an indoor bike. The goal is a local simulator where pedaling drives a vehicle and hills change physical resistance.

**Milestone 1 complete.** Hands-free steering and power-driven riding passed rider review. [Milestone 2](docs/ROADMAP.md) is open for resistance recovery. See the [local testing guide](experiments/PHASE1.md) for ride evidence and the [hardware gate](docs/HARDWARE_INTEGRATION.md) before enabling writes.

For the [live CET HUD](docs/UI_UX.md#live-climb-hud), run the read-only observer alongside the route helper. See the [climb results](experiments/PHASE1.md#live-climb-hud).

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

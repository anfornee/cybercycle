# Roadmap

Phase 1 is active. [QZ telemetry recovery and mounted pose capture verified](../experiments/PHASE1.md). Power provenance, active-effort disconnect handling and hands-free game control remain open. See the [MVP plan](MVP.md) for the first two technical gates.

| Phase | Independent work and exit criteria |
| --- | --- |
| 1 · Next probe | [Analog vgamepad auto-steer with spline rail-assist reached end-of-section on the first right](../experiments/PHASE1.md). Validate QZ-driven throttle and grade-driven resistance loop on repeated runs. |
| 1 · [AutoDrive progress](../experiments/PHASE1.md) | Stock motorcycle took two bends. Both pedal inputs on the game controller cancel automation. Independent speed control remains unverified. |
| 0 · Foundation | Documentation links resolve and reserved directories survive checkout. |
| 1 · Hands-free feasibility | Capture QZ idle, pedal, coast and disconnect timing, units and power provenance. Independently demonstrate mounted pose, hands-free tracking on one recorded road with synthetic speeds, braking to rest and sender-loss stop. Block live integration on either failure. |
| 2 · First playable ride | Pass simulated replay, then complete three consecutive hands-free S29 rides via QZ on a stock motorcycle through both bend directions with effort-driven pace and automatic finish stop. Require the [MVP fault checks](MVP.md). Physical resistance writes disabled. **Milestone 1.** |
| 3 · Terrain resistance | Validate grade on repeat passes, then test limits and faults against a fake bike. Require the hardware safety gate before supervised live trials. Demonstrate repeatable bounded uphill response, easing on level ground, override and verified loss behavior. **Milestone 2.** |
| 4 · Ride workflow | Start and stop locally from desktop, compare HUD with saved samples and validate a FIT round trip including a gap. Optional Tudo export failure leaves the ride usable. |
| 5 · Route library and editing | Expand the proven single path to saved routes with elevation. Edit a copy via waypoints. Verify [ordered checkpoint crossings](ROUTE_BUILDER.md) on bends and stacked roads, and tracking on edited paths with immediate takeover. |
| 5 · Optional turns | At a reviewed junction, follow the planned branch hands-free by default. Verify an optional rider-selected exit and a missed choice without losing the route. |
| 6 · Later extensions | Gate graph routing on lawful connectivity data and a junction test. Gate custom art separately on rights, mounting, animation and update smoke tests. |

A minimal diagnostic display and stop control belong in the first ride. Full application packaging can wait.

# Roadmap

Phase 1 core controls are complete. [DirCon KICKR telemetry with analog vgamepad steering completed the first steering section at rider speed](../experiments/PHASE1.md). See the [MVP plan](MVP.md) for the next technical gates.

| Phase | Independent work and exit criteria |
| --- | --- |
| 1 · Completed milestone | [Continuous VX360 analog steering with spline rail-assist and corner-shortened lookahead holds the first right at full rider speed](../experiments/PHASE1.md). [DirCon `dircon://192.168.0.153:36866` now drives live throttle/coast from Merach S29 telemetry via QZ](../experiments/PHASE1.md). |
| 1 · [AutoDrive progress](../experiments/PHASE1.md) | Stock motorcycle took two bends. Both pedal inputs on the game controller cancel automation. Independent speed control remains unverified. |
| 0 · Foundation | Documentation links resolve and reserved directories survive checkout. |
| 1 · Hands-free feasibility | Capture QZ idle, pedal, coast and disconnect timing, units and power provenance. Independently demonstrate mounted pose, hands-free tracking on one recorded road with synthetic speeds, braking to rest and sender-loss stop. Block live integration on either failure. |
| 2 · First playable ride | Wire the proposed SI longitudinal model so `P` watts maps to target `v` with rider mass `90.7 kg` (200 lb), rider height `1.78 m` (for `CdA`) and bike mass. Calibrate flats to current benchmarks (`165–170 W @ 18–19 mph`, `190–200 W @ 20–21 mph`) and require climbs to slow and descents to coast/accelerate from spline grade. Use Ghost Mode during repeat route validation, then complete three consecutive hands-free S29 rides. **Milestone 1.** |
| 3 · Terrain resistance | Add Merach S29 resistance mapping from spline `smoothed_grade_percent` with configurable baseline (`BASE_FLAT_RESISTANCE = 5` on a 1–16 scale), bounded rate-of-change, staleness/disconnect unload to verified low load, and explicit rider arming before writes. Require the hardware safety gate before supervised live trials. **Milestone 2.** |
| 4 · Ride workflow | Start and stop locally from desktop, compare HUD with saved samples and validate a `.FIT` round trip including a gap. Optional Tudo export failure leaves the ride usable. |
| 5 · Route library and editing | Expand the proven single path to saved routes with elevation and checkpoints/segments. Verify [ordered checkpoint crossings](ROUTE_BUILDER.md) on bends and stacked roads, and tracking on edited paths with immediate takeover. |
| 5 · Optional turns | At a reviewed junction, follow the planned branch hands-free by default. Verify an optional rider-selected exit and a missed choice without losing the route. |
| 6 · Later extensions | Add virtual gearing, custom bike/rider assets and cycling HUD after graph routing and rights gates. Gate custom art separately on rights, mounting, animation and update smoke tests. |

A minimal diagnostic display and stop control belong in the first ride. Full application packaging can wait.

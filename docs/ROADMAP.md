# Roadmap

**Milestone 1 complete by rider sign-off.** Both recent 6th Street finishes were hands-free. The rider accepted the three-ride gate. [Evidence and next loop](../experiments/PHASE1.md#6th-street-sign-off-and-next-loop)

**Milestone 2 is open.** The rider completed the switchbacks descent with corner-speed preview. A moving start rejection disabled resistance before that run. The retry fix passed offline tests. Physical reset, fault handling and rearming still need verification.

**Next session · Rider HUD.** Use the rider-provided Tour de Night City screenshot to design an [offline HUD preview](UI_UX.md#first-rider-hud-preview). Compare the riding view with a resistance-off state on simulated telemetry. Keep the accepted steering and resistance profile fixed.

**Hardware follow-up:** Replay the [moving retry](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry) with a simulated QZ connection. Verify rejection, accepted restart, grade writes and flat reset in order. Then test a stalled feed and dropped acknowledgement. Require a visible warning and explicit rearm after a fault. Follow the [hardware gate](HARDWARE_INTEGRATION.md) before physical checks.

| Phase | Independent work and exit criteria |
| --- | --- |
| 0 · Foundation | Documentation links resolve and reserved directories survive checkout. |
| 1 · Hands-free feasibility | Rider accepted [6th Street](../experiments/PHASE1.md#6th-street-sign-off-and-next-loop). [Analog steering](NATIVE_STEERING.md) and QZ power drive the motorcycle. Stock AutoDrive remains a research alternative. |
| 2 · First playable ride | Complete by rider sign-off. QZ watts and grade drive speed. Retain calibration benchmarks of 165-170 W at 18-19 mph and 190-200 W at 20-21 mph. |
| 3 · Terrain resistance | Live auto-resistance confirmed. Milestone 2 remains open for stale data, disconnect, physical unload, manual override and rearm checks under the [hardware gate](HARDWARE_INTEGRATION.md). |
| 4 · Ride workflow | Start and stop locally from desktop, compare HUD with saved samples and validate a `.FIT` round trip including a gap. Only on explicit upload choice, trigger Tudo export of the `.FIT` file; optional Tudo export failure leaves the ride usable. |
| 5 · Route library and editing | Expand the proven single path to saved routes with elevation and checkpoints/segments. Verify [ordered checkpoint crossings](ROUTE_BUILDER.md) on bends and stacked roads, and tracking on edited paths with immediate takeover. |
| 5 · Optional turns | At a reviewed junction, follow the planned branch hands-free by default. Verify an optional rider-selected exit and a missed choice without losing the route. |
| 6 · Later extensions | Add virtual gearing, custom bike/rider assets and cycling HUD after graph routing and rights gates. Gate custom art separately on rights, mounting, animation and update smoke tests. |

## Ride evidence and remaining checks

- **Downhill** · [Switchbacks baseline](../experiments/PHASE1.md#switchbacks-01--offline-baseline) and [bend preview](../experiments/PHASE1.md#switchbacks-downhill--brake-and-bend-preview). The [second pass](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry) finished. Keep the 30 mph ceiling and 17 mph tight-turn target. Verify manual brake release and takeover separately.
- **Uphill** · The [first hill comparison](../experiments/PHASE1.md#first-hill-comparison--2026-12-30) reached the descent before a traffic collision. A continuous return up Switchbacks 01 and a full uninterrupted hill loop remain unverified. Reuse the [parked rejoin](../experiments/PHASE1.md#parked-hill-rejoin) with a fresh capture.
- **Resistance** · Keep level 12 as the ceiling. The rider confirmed 12 then 5. A request for 13 showed only 5. See the [hardware profile](HARDWARE_INTEGRATION.md) and [physical recovery report](HARDWARE_INTEGRATION.md#independent-physical-recovery--2026-12-30).
- **Route editing** · Preserve the captured path as a baseline. Compare smoothed lane paths offline at switchbacks, crossings and stacked roads before a live trial. See the [reference review](TOUR_DE_NIGHT_CITY_REVIEW.md) for steering and rights constraints.

Private route files and QZ recordings stay local. Keep the helper off between tests.

[Gentle path comparison](../experiments/PHASE1.md#gentle-switchbacks-comparison) · Keep the original Switchbacks 01 line as the reference. The gentle copy is optional pending visual lane review. Reverse simulation does not establish lane direction.

Route-library workflow now includes a CET overlay request panel for save capture, save route and load route actions via the running helper. In-game validation of this UI flow remains open.

Loop handling now includes save-time loop closure attempts for near-loop captures and an in-panel infinite-laps toggle for closed routes.
Current rider sessions still show end-of-lap reference loss on loop routes. Treat loop mode as experimental and use single-lap routes for current ride sessions.

## Live HUD verification

The rider accepted the layout, full climb with stop and restart, and short retry. The [offline replay](../experiments/PHASE1.md#normalized-power-replay) restored normalized power. Confirm NP after 30 seconds of continuous watts in game. Physical resistance recovery remains open.

## Ride workflow verification

The paired recorder uploaded the Night City FIT to hosted Tudo. The rider saw
the ride. Readback confirmed one matching ID, identical bytes and 83 matching
timestamps and power values. The file had no cadence. See [setup and recovery](RIDE_TELEMETRY.md#ride-history-and-explicit-tudo-import).

Early finish and explicit CET upload passed on Climb 1419. Tudo retained one
matching original and 85 samples over 213 m. Cadence peaked at 94 RPM and
71 readings were nonzero. The updated HUD passed [offline gap replay](RIDE_TELEMETRY.md#climb-1419-verification).

Next verify automatic completion, offline history after restart and live HUD
continuity. Gear and heart rate need actual sensor data.

## Night City in Tudo

- Ride display first. Use [one FIT import](RIDE_TELEMETRY.md#night-city-virtual-gps) with a CyberCycle identifier, virtual positions and a dark Night City map. Verify signed-in rendering and tile terms.
- Later, offer Night City in the Tudo planner. Save a proposed path to the existing CET library for review. Only label it a capture once verified in game. Require known elevation, deck and direction before assisted use. Keep Earth routing separate. Defer planner work and repeat laps until route handling is ready.

## Route capture and selection backlog

- **Capture totals** � Capture totals now use miles and feet in the simulator HUD and library. Verify visibility with CET closed and disappearance at trial start. [Offline checks](../experiments/PHASE1.md#capture-hud)
- **Saved route preview** · On save and when selecting an existing route, show elevation against cumulative distance beside a Night City street map with the path, start, finish and direction overlaid. Link the profile cursor to the map so a rider can locate a climb before starting.
- **Preview UI** · Investigate the in-game CET route selector first. Check map and profile readability, controller navigation and frame time with a long route. Compare a small standalone local viewer reading the same library if the overlay cannot show enough detail. Prefer one shared preview calculation.
- **Travel to start** · Investigate whether fast travel can place the rider at the recorded start on the correct road level, facing along the first moving segment. Test position and heading separately on a stacked road with assistance off. If only nearby travel is available, show the remaining approach and required heading. Require an explicit travel action separate from route selection.

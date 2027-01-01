# Roadmap

**Milestone 1 complete by rider sign-off.** Both recent 6th Street finishes were hands-free. The rider accepted the three-ride gate. [Evidence and next loop](../experiments/PHASE1.md#6th-street-sign-off-and-next-loop)

## First full ride follow-up

The rider completed the first full ride across several captures and reported good ride data overall. The first capture saved and exported to Tudo. On the first premature stop, a steering correction took a turn too tightly, sent the motorcycle into a divider and pushed it off the recorded line.

The rider got back on course and started a fresh capture, but resistance stayed off. Recovery required restarting the helper and reloading the route. The helper showed a stale route location while the in-game route finder was current. The rider chose a different route in the helper, then loaded the intended route in game. Several more stops and restarts followed. The rider attributed most of those to route overlaps. The final capture stayed at **Saving and checking .fit**.

### Follow-up status

1. **Ride saving and FIT recovery.** Completed. The first and final partial rides each had an intact journal, a verified FIT and a matching Tudo receipt. The final display stalled. Restart recovery checks local evidence and never replays a transfer. The rider confirmed [Save Ride and History](RIDE_TELEMETRY.md#ride-history-and-explicit-tudo-import) and a short ride saved and uploaded to Tudo. Keyboard input passed offline and awaits a parked check after restarting the game.
2. **Full ride startup.** Completed. Full ride loads 6th Street automatically and prompts only if missing. The rider can replace the route while parked in F7. Starting the trial still requires a separate toggle. Rider verified direct QZ startup, parked F7 replacement and multiple laps on a test loop.
3. **Resistance recovery.** A new capture worked after the divider strike, but resistance stayed off. Trace the first fault and verify deliberate parked rearming under the hardware gate below.

### Other ride findings and requests

- **Steering and overlaps.** Review the tight correction into a divider separately from the later stops at overlapping route sections. Check that the follower stays on the intended leg through crossings. When recording, stay near the road centre and take wider turns clear of curbs and obstacles.
- **Ride naming.** Implemented. Type directly or use the controller picker. Blank uses the ride ID. Verify keyboard focus and cancellation while parked.
- **Parked route naming and refresh.** Keyboard naming, saving and automatic F7 refresh passed in Capture Only. Verify Full Ride refresh and controller entry in game. [Live check](../experiments/PHASE1.md#live-f7-save-and-refresh).
- **F7 closes while typing a route name.** The rider reported the picker closing while entering `welcome-to-night-city`. Reproduce while parked, identify which key or binding closes the picker, and check input focus. Verify that typing the full name keeps the editor open, Enter reviews and confirms, and Esc still cancels.
- **Peaceful rides.** The launcher showed Saved: On during a successful multi-lap ride. With the game closed, Capture only and Full ride enable Night City Ghost Mode and the random-only Disable Car Chases tweak. Regular play disables both and exits. A prior shootout occurred with Ghost Mode alone. Pursuit suppression, mounted targeting and crossfire remain unverified. Avoid recurring firefights and record targeting, combat state, gunfire, pursuit, impacts and segment if interrupted. [Ride check](../experiments/PHASE1.md#launcher-and-loop-ride)
- **Road visibility accepted in game.** The rider confirmed the bottom metrics and left Route stack after CET reload. [Live HUD check](../experiments/PHASE1.md#live-hud-check). Live NP timing and gap recovery still need confirmation.

## Next focus with Milestone 2: gearing and Merach S29 levels 13-16

1. Trace the [level 12 ceiling](HARDWARE_INTEGRATION.md#steep-hill-opt-in) offline. Compare CyberCycle DirCon targets 120, 130, 140, 150 and 160 with decoding in the matching QZ build and its Merach output. Determine where the value changes. The signed byte explanation is a hypothesis. Acknowledgement alone cannot establish applied load.
2. Develop selectable virtual gears with a neutral default. Replay shifts on a fixed hill and verify predictable load steps, stable steering and unchanged recorded power, route and gradient. Show the selected gear and when the bike reaches its verified ceiling.
3. Under the [hardware gate](HARDWARE_INTEGRATION.md), verify recovery and reset first. With explicit live authorization verify one level at a time from 13 through 16, including actual bike display, felt load and return to 5. Stop at the first mismatch. Keep the default ceiling at 12 until verified.

## Milestone status

**Milestone 2 is open.** The rider completed the switchbacks descent with corner-speed preview. A moving start rejection disabled resistance before that run. The retry fix passed offline tests. Physical reset, fault handling and rearming still need verification.

**Resistance recovery remains open.** The rider still reports **RES OFF** with no way to rearm in-session. For now, park, end the trial and capture, check physical load, then restart the full ride helper and explicitly arm again. Switching routes cannot clear an existing fault. [Rider report](../experiments/PHASE1.md#parked-selector-and-hud-rider-review)

**Hardware follow-up:** Reproduce the remaining disarm with simulated telemetry. Record the first fault, pending load request and acknowledgement state. Verify the idle switch sends no load command and a real fault stays latched after switching. Test stale data, disconnect, reset and deliberate rider rearm under the [hardware gate](HARDWARE_INTEGRATION.md). Verify actual unload separately.

| Phase | Independent work and exit criteria |
| --- | --- |
| 0 · Foundation | Documentation links resolve and reserved directories survive checkout. |
| 1 · Hands-free feasibility | Rider accepted [6th Street](../experiments/PHASE1.md#6th-street-sign-off-and-next-loop). [Analog steering](NATIVE_STEERING.md) and QZ power drive the motorcycle. Stock AutoDrive remains a research alternative. |
| 2 · First playable ride | Complete by rider sign-off. QZ watts and grade drive speed. Retain calibration benchmarks of 165-170 W at 18-19 mph and 190-200 W at 20-21 mph. |
| 3 · Terrain resistance | Live auto-resistance confirmed. Milestone 2 remains open for stale data, disconnect, physical unload, manual override and rearm checks under the [hardware gate](HARDWARE_INTEGRATION.md). |
| 4 · Ride workflow | Start and stop locally from desktop, compare HUD with saved samples and validate a `.FIT` round trip including a gap. Only on explicit upload choice, trigger Tudo export of the `.FIT` file; optional Tudo export failure leaves the ride usable. |
| 5 · Route library and editing | Expand the proven single path to saved routes with elevation and checkpoints/segments. Verify [ordered checkpoint crossings](ROUTE_BUILDER.md) on bends and stacked roads, and tracking on edited paths with immediate takeover. |
| 5 · Optional turns | At a reviewed junction, follow the planned branch hands-free by default. Verify an optional rider-selected exit and a missed choice without losing the route. |
| 6 · Later extensions | Add custom bike/rider assets and cycling HUD after graph routing and rights gates. Gate custom art separately on rights, mounting, animation and update smoke tests. |

## Ride evidence and remaining checks

- **Downhill** · [Switchbacks baseline](../experiments/PHASE1.md#switchbacks-01--offline-baseline) and [bend preview](../experiments/PHASE1.md#switchbacks-downhill--brake-and-bend-preview). The [second pass](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry) finished. Keep the 30 mph ceiling and 17 mph tight-turn target. Verify manual brake release and takeover separately.
- **Uphill** · The [first hill comparison](../experiments/PHASE1.md#first-hill-comparison--2026-12-30) reached the descent before a traffic collision. A continuous return up Switchbacks 01 and a full uninterrupted hill loop remain unverified. Reuse the [parked rejoin](../experiments/PHASE1.md#parked-hill-rejoin) with a fresh capture.
- **Resistance** · Keep level 12 as the ceiling. The rider confirmed 12 then 5. A request for 13 showed only 5. See the [hardware profile](HARDWARE_INTEGRATION.md) and [physical recovery report](HARDWARE_INTEGRATION.md#independent-physical-recovery--2026-12-30).
- **Route editing** · Preserve the captured path as a baseline. Compare smoothed lane paths offline at switchbacks, crossings and stacked roads before a live trial. See the [reference review](TOUR_DE_NIGHT_CITY_REVIEW.md) for steering and rights constraints.

Private route files and QZ recordings stay local. Keep the helper off between tests.

[Gentle path comparison](../experiments/PHASE1.md#gentle-switchbacks-comparison) · Keep the original Switchbacks 01 line as the reference. The gentle copy is optional pending visual lane review. Reverse simulation does not establish lane direction.

The rider confirmed capture-only saving, library availability and lap toggle feedback in CET. The [parked selector](ROUTE_BUILDER.md#parked-route-selector) now supports controller browsing and linked previews with the CET overlay closed. Keep the CET panel for saving captures and routes.

**Experimental laps · four live crossings passed.** The rider reported end-of-lap reference loss. The old helper also counted on exceptions and requested a parked rejoin while moving. The [recorded seam prototype](ROUTE_BUILDER.md#recorded-seams) uses local projection through the join. Keep single rides as the accepted baseline. A future separately authorized trial should confirm three outbound crossings with continued steering, lap display, continuous workout and saved totals, and fault retention. Use the [offline evidence](../experiments/PHASE1.md#recorded-seam-replay) to distinguish a failed projection from a later stop.

## Live HUD verification

The rider accepted the layout, full climb with stop and restart, and short retry. The [offline replay](../experiments/PHASE1.md#normalized-power-replay) restored normalized power. Confirm NP after 30 seconds of continuous watts in game. Physical resistance recovery remains open.

## Ride workflow verification

The paired recorder uploaded the Night City FIT to hosted Tudo. The rider saw
the ride. Readback confirmed one matching ID, identical bytes and 83 matching
timestamps and power values. The file had no cadence. See [setup and recovery](RIDE_TELEMETRY.md#ride-history-and-explicit-tudo-import).

Early finish and explicit CET upload passed on Climb 1419. Tudo retained one
matching original and 85 samples over 213 m. Cadence peaked at 94 RPM and
71 readings were nonzero. The updated HUD passed [offline gap replay](RIDE_TELEMETRY.md#climb-1419-verification).

Next verify automatic completion, the restored save result after a live helper restart and HUD continuity. Gear and heart rate need actual sensor data.

## Night City in Tudo

- Ride display first. Use [one FIT import](RIDE_TELEMETRY.md#night-city-virtual-gps) with a CyberCycle identifier, virtual positions and a dark Night City map. Verify signed-in rendering and tile terms.
- Later, offer Night City in the Tudo planner. Save a proposed path to the existing CET library for review. Only label it a capture once verified in game. Require known elevation, deck and direction before assisted use. Keep Earth routing separate. Defer planner work and repeat laps until route handling is ready.

## Route capture and selection backlog

- **Simulator guidance** · Rider confirmed the [integrated status row](../experiments/PHASE1.md#parked-selector-and-hud-rider-review) works in game.
- **Capture totals** · Capture totals now use miles and feet in the simulator HUD and library. Verify visibility with CET closed and disappearance at trial start. [Offline checks](../experiments/PHASE1.md#capture-hud)
- **Saved route preview** · The selector links the recorded path to the elevation profile. Street context, direction arrows and an immediate preview after saving remain future work.
- **Parked route changes** · [Offline replay](../experiments/PHASE1.md#parked-switch-and-first-steering-row) preserved existing arming on a clean switch and accepted a steering row containing RES OFF. Check the remaining resistance issue under Milestone 2.
- **Preview UI** · Rider confirmed the native selector works. Measure [long-course frame time](../experiments/PHASE1.md#parked-route-selector), check controller focus after closing and verify ultrawide layout.
- **Travel to start and minimap waypoint · Deferred.** A nearby mounted move passed. After distant recall and remount, the bike faced about 170° off course. The waypoint command worked in CET but no marker appeared on the minimap. [Parked test results](../experiments/PHASE1.md#route-start-travel-and-waypoint)

### Full ride after restart

The mocked restart test covers 6th Street with an empty or populated exports folder. Check the desktop default on the next launch. The rider restored QZ connectivity after reopening QZ. Whether that resolved the earlier refusal remains uncertain. The separate resistance recovery gate stays open.

Second live attempt still used single-pass mode after an acknowledged ON. Route-specific preference restoration passed offline. The next live ride reached lap five.

Live follow-up on the short loop passed four crossings into lap five. Rider ended telemetry. FIT distance accumulated across laps. See [live evidence](../experiments/PHASE1.md#live-loop-replay-confirmation). Longer routes and fault recovery remain separate checks.

Parked F7 loop confirmation passed helper and mock Lua checks. Verify the prompt, saved preference and CET display together in game.

Rider confirmed F7 Infinite laps ON through a lap and a half. **Verified in game.** After reloading both mods, the rider confirmed the top-left lap count and the steering toggle. [Live HUD check](../experiments/PHASE1.md#opt-in-steering-display)

## Long ride recording
Source updated for continuous progress, checkpointed capture and offline segment recovery. See RIDE_TELEMETRY.md. Live multi-hour game validation and installed Lua refresh pending.

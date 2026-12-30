# Tour de Night City 1.1.2 review

Local scan for CyberCycle. The first download contained a README and screenshots. The separately extracted manual package contained the readable mod files. Paths below are relative to that manual package. The installer and save were not run.

## Rights

`LICENSE.txt` grants personal, non-commercial use of the released mod. It reserves redistribution and modification for redistribution to written permission from the author. Treat code, route data and assets as reference material until the author clarifies reuse and distribution rights. The package also has third-party dependencies and notices. The bridge in this package is a compiled executable, with no bridge source found in the extracted manual package.

## What the author reports

The README describes self-steering routes, power-based speed and coasting, FTMS hill resistance, simulated watts, FIT export, a HUD and 26 routes. These are author claims, not observations on the S29 or this PC. QZ DirCon compatibility, S29 power provenance and resistance behavior remain unverified.

## Code map

Under `bin/x64/plugins/cyber_engine_tweaks/mods/cyberpunk_cycling/`:

- `follower.lua` computes a look-ahead point with corner shortening, route progress and a single drive owner.
- `engine_drive.lua` wraps drive-to-point commands. Review its command lifetime and stop behavior against our tested analog steering.
- `cycling_model.lua` implements fixed-step power physics. Compare units, coasting, grade and calibration with our game-independent model.
- `grade_estimator.lua` estimates grade from world position. Compare it with spline grade and reject jumps, pauses and bad samples.
- `power_source.lua` distinguishes simulated and trainer-file power and applies a stale threshold.
- `bridge_link.lua` describes request/status JSON files and `trainer.json`. `bridge/bridge.exe` owns device I/O; its actual transports and write semantics require separate verification.
- `ride_session.lua` coordinates route, physics, drive and ride lifecycle. `activity_log.lua`, `ride_log_writer.lua` and the bridge are starting points for tracing recording and FIT export.
- `route_library.lua`, `route_switch.lua`, `route_reverse.lua`, `route_mappin.lua` and `routes/*.json` are starting points for route format and junction research.
- `ride_brake.lua`, `stale_ride.lua` and `lane_clear.lua` merit focused review for stop and traffic behavior.

Under `r6/scripts/cyberpunk_cycling/`, inspect `engine_course_native.reds`, `engine_course_lane_driver.reds` and `ride_cursor.reds`. The lane driver declares a bare `AIVehicleDriveToPointCommand`; its comment attributes the approach to another mod. Verify the full provenance before considering reuse. The game-version maintenance cost and behavior of this command are untested here.

## Implications for CyberCycle

Prioritize a side-by-side local feasibility study of the existing product. Compare a stock route on the same game build, including start, curves, stops and disconnects. Investigate whether QZ's virtual FTMS device can pair concurrently and whether grade control reaches the S29. Avoid sending resistance commands until the existing hardware safety gate is satisfied.

Our distinct requirements remain a local desktop companion, adapter-independent physics and hardware interfaces, optional turn choices, route recording and editing, optional Tudo integration and no drafting. Verify each against the actual package before claiming a gap. The roadmap's first ride and terrain resistance milestones still apply. A product comparison or interoperability experiment can accelerate them without assuming access to bridge source or permission to redistribute assets.

## Follow-up

### Rider fit, animation and bicycle · Phase 6 handoff

**Recommendation.** Start a small fit experiment when the stock motorcycle completes the first playable route. Build an original frame and a few visible contact markers first. Keep the stock motorcycle available as the comparison vehicle. The manual release illustrates how the pieces fit together. Its packaged meshes and animation archives require separate rights review.

Use the Lua directory above for these line references. The evidence comes from local release files and developer comments. Runtime appearance on our game build is unverified.

| Local source | Finding | CyberCycle implication |
| --- | --- | --- |
| `r6/tweaks/tdnc_bicycle.yaml:1` and `record_visuals.lua:1` | A separate vehicle record inherits the player Kusanagi and points to a custom entity. The appearance includes frame, steering, two wheels, crank and two pedals. | Keep the steering adapter and swap the visual vehicle behind it. Verify wheelbase, collision, ground contact and steering response again on the new entity. |
| `bicycle_fit_tt.lua:1` and `bicycle_grips.lua:162` | The fit table associates parts with slots and transforms. Chassis height affects the seat and wheel positions together. Grip offsets depend on the anchor's coordinate frame. | Define one bike-local frame and document the saddle, bar and crank pivots. Draw contact markers and check them at full handlebar lock. Calibrate per body and frame using our own measurements. |
| `archive/pc/mod/cyberpunk_cycling_anims.archive.xl:1` and `init.lua:1095–1127` | The animation registration lists pose variants. The configured A18G pose includes a baked grip. Runtime hand targeting defaults off for that pose while foot tracking continues. | First choose a seated posture that reaches the bars with bent elbows. Give each hand one positioning owner. Explore separate climbing poses after seated contact works. |
| `bicycle_rider.lua:59,86,114,195,539,586,711` | The game’s limb chains can follow component targets. The module checks mounted identity, releases targets and measures grip error. | Attach foot targets to opposite crank positions. Measure ankle and wrist errors in bike coordinates. Clear targets on dismount, respawn, reload and vehicle change. |
| `init.lua:4039–4060` and `record_visuals.lua:695` | The update passes cadence, pause state and actual road speed separately. A foot-down state suppresses crank animation. | Drive the crank from fresh QZ rpm and wheel spin from traveled distance. Coasting should leave wheels turning while the feet stop. Verify the bike's actual cadence field before wiring it. |
| `pose_guard.lua:1–16` and `record_visuals.lua:1939,2263,2305` | The author's notes describe a third-person rest pose after reload and a camera-switch recovery. | Test perspective switches, reload while mounted, pause and remount. Log the failed contact and allow manual recovery before trying a forced camera switch. |

**Asset inventory.** Under `archive/pc/mod/` the vehicle, visuals, TT visuals, animation and spine gate archives ship separately. The fit and animation headers mention Blender and generation scripts. Those comments document a build workflow. Reproducing it requires independent source art and tooling. Keep the rider's physical height for the cycling model separate from in-game skeletal fit.

**First measurable check.** On an original placeholder frame, use simulated 60 rpm for ten seconds, then coast for five seconds. Expect ten crank revolutions, opposite pedals, continued wheel rotation on coast, and no attached targets after dismount. Review a side view for saddle contact and a front view for elbow lock or knees clipping the bars. Repeat in both camera views before adding polish. The current route and power milestones can use the stock vehicle throughout.

The riding update can add extra watts before integration. It can hold the model at zero, cap the game target for a turn, and omit the rider-watts stop hint during those overrides. For CyberCycle keep raw effort, model speed, corner limit and applied speed distinct in the log. Test zero-power coasting separately from an explicit stop. See ride_session.lua:1927–1982.

The drive wrapper derives a minimum speed as a fraction of the current maximum and passes both to BuildV4. A useful experiment compares the steady-speed floor with a deliberate braking request at the same corner. Also inspect follower.lua:932–1078 for selective centripetal Catmull-Rom smoothing and sparse-segment handling. Validate clearance against the recorded road before accepting smoothed corners.

### Sol handoff · Focused route and QZ scan

Start with CyberCycle's current ROADMAP and PHASE1. The installed logger is V17, steering off. The first live long-route experiment stopped on its own synthetic key and the retry exited while parked. Python now ignores repeated identical telemetry without renewing the moving watchdog and publishes early exits to the HUD. The dedicated steering tests need the virtual controller dependency isolated from test imports. The rider wants fewer manual repeats.

**Priority decision.** Keep our recorded spline, QZ reader and analog input as the working baseline. Compare a native drive adapter using synthetic effort and the same first right. Only adopt it after confirming that changing target pace preserves the selected road, allows coasting, and releases on brake, stale pose and dismount. If the game substitutes its own route or pace, keep our controller. One owner must issue motion at a time.

| Trace in manual package | Finding and CyberCycle action |
| --- | --- |
| ride_session.lua:1927,1955,1982 | Power sampling, model step and follower update are separate operations. Trace the transformation from measured power to model watts and target, including caps. Replace the provisional throttle mapping in experiments/route_trial.py:189–209 with a tested target-speed model after confirming watts. |
| follower.lua:1–23,2802,4674,5010 | Look ahead along the road and shorten at corners. Compare the actual aim and sent speed with our replay around each turn. Test an arrival radius smaller than the waypoint capture radius to avoid parking before progress advances. Keep ordered, height-aware progress and manual branch choices. |
| engine_drive.lua:393,465 and engine_course_native.reds:224–257,273 | Trace driveTo, stop, command dispatch and cancellation. The implementation converts speedInTraffic to km/h while keeping command maxSpeed in m/s. Verify conversion on our build with measured motion. Test repeated targets and cancellation across a vehicle swap before relying on the native command. |
| cycling_model.lua:1–5,56–81 and ride_session.lua:1058,1114,2983 | Compare fixed substeps and coast behavior. Distinguish current road grade from resistance lookahead. Retain our calibrated mass and flat-road goals. Delay hardware preview until actual response lag is measured. |
| power_source.lua:15,95–115 and bridge_link.lua:1–25,648–662 | Power can be simulated or file-fed. The bridge manages device roles and may pair power and resistance automatically. Keep QZ DirCon as our read adapter and require deliberate selection of the single resistance owner. A fresh bridge heartbeat cannot attest to bike freshness. |

**QZ feasibility.** First replay zero watts, repeated positive watts, a frozen source with a live bridge, and link loss into the simulated adapter. Log raw and normalized values with receive time, source, measured versus estimated power and explicit validity. Compare against QZ display and independent effort observations. Verify the exact QZ build can expose the required trainer transport and whether QZ retains bike ownership. Inspect bridge status and supported commands before assuming any S29 control. Never map simulation grade directly to a resistance level. Verify the real scale, safe unload and acknowledgement behavior under HARDWARE_INTEGRATION.md. No bridge or trainer control was run in this review.

**Exit criteria.** Compare repeat runs using the same reviewed trace at fixed synthetic watts, missing effort, coast and both bend directions. Report lane error, heading, stop distance, intervention count and stale release latency. Require three complete hands-free rides for milestone 1, then validate resistance separately. Keep FIT and optional Tudo export after the local ride is usable. Source locations refer to the user's local release only. No mod code or assets were copied.

1. Trace route loading, steering ownership, target-speed updates and cancellation through `ride_session.lua`, `follower.lua`, `engine_drive.lua` and the REDscript surface. Record exact symbols and version dependencies.
2. Map the trainer JSON schema and bridge process ownership. Check QZ iPhone BLE advertisement, pairing limits and device loss behavior with simulated and read-only observations first.
3. Inspect route JSON structure, grade handling, recorded coordinates and FIT output semantics. Determine whether optional turns and editing exist.
4. Review the full license and third-party notices and contact the author for explicit reuse rights if distribution of derived code, data or assets is desired.
5. Document findings before changing architecture. Keep existing CyberCycle files and local experiments intact.
